import os
import sys
import json
import shutil
import threading
import time
import ctypes
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QListWidget,
    QFileDialog, QMessageBox, QSlider, QSplitter
)

# ==================================================
# PATH SETTINGS
# ==================================================

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

VLC_DIR = BASE_DIR / "VLC"
PLUGIN_DIR = VLC_DIR / "plugins"

if not (VLC_DIR / "libvlc.dll").exists():
    raise FileNotFoundError(
        f"libvlc.dll পাওয়া যায়নি: {VLC_DIR}"
    )

if not PLUGIN_DIR.exists():
    raise FileNotFoundError(
        f"VLC plugins পাওয়া যায়নি: {PLUGIN_DIR}"
    )

os.add_dll_directory(str(VLC_DIR))

os.environ["PATH"] = (
    str(VLC_DIR) + os.pathsep + os.environ.get("PATH", "")
)

os.environ["VLC_PLUGIN_PATH"] = str(PLUGIN_DIR)

import vlc

VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov",
    ".wmv", ".flv", ".webm", ".m4v", ".3gp"
}

SESSION_FILE = Path.home() / "VideoReviewPro_session.json"


def find_caption_companion(video_path):
    """
    Find only the exact companion filename:
    <video filename>.caption.txt

    A case-insensitive directory scan is used for Windows filename semantics.
    If more than one possible match is found, the caption is left untouched.
    Returns (caption_path_or_None, warning_or_None).
    """
    video_path = Path(video_path)
    expected_name = video_path.name + ".caption.txt"

    try:
        matches = [
            item for item in video_path.parent.iterdir()
            if item.is_file() and item.name.casefold() == expected_name.casefold()
        ]
    except OSError as exc:
        return None, f"ক্যাপশন ফাইল যাচাই করা যায়নি: {exc}"

    if len(matches) > 1:
        return None, (
            "একাধিক সম্ভাব্য caption TXT পাওয়া গেছে; "
            "নিরাপত্তার জন্য কোনো TXT মুছে ফেলা হয়নি।"
        )

    if not matches:
        return None, None

    return matches[0], None


def move_files_to_recycle_bin(paths):
    """Move files to the Windows Recycle Bin (never permanently delete)."""
    if os.name != "nt":
        raise RuntimeError("Recycle Bin অপারেশন শুধুমাত্র Windows-এ সমর্থিত।")

    existing_paths = []
    for item in paths:
        path = Path(item)
        if path.exists():
            existing_paths.append(str(path.resolve()))

    if not existing_paths:
        raise FileNotFoundError("মুছে ফেলার মতো কোনো ফাইল পাওয়া যায়নি।")

    # SHFileOperationW needs a double-NUL-terminated list. Keep the buffer
    # alive for the full native call; passing a temporary Python string can
    # produce invalid native pointers on some Windows/Python combinations.
    from_text = "\0".join(existing_paths) + "\0\0"
    from_buffer = ctypes.create_unicode_buffer(from_text)

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", wintypes.WORD),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", wintypes.LPVOID),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    operation = SHFILEOPSTRUCTW()
    operation.hwnd = None
    operation.wFunc = 3  # FO_DELETE
    operation.pFrom = ctypes.cast(from_buffer, wintypes.LPCWSTR)
    operation.pTo = None
    # Keep flags minimal: allow undo means Recycle Bin; suppress confirmation.
    # Avoid FOF_SILENT / FOF_NOERRORUI, which can mask shell-level failures.
    operation.fFlags = 0x0040 | 0x0010  # FOF_ALLOWUNDO | FOF_NOCONFIRMATION
    operation.fAnyOperationsAborted = False
    operation.hNameMappings = None
    operation.lpszProgressTitle = None

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.SHFileOperationW.argtypes = [ctypes.POINTER(SHFILEOPSTRUCTW)]
    shell32.SHFileOperationW.restype = ctypes.c_int
    result = shell32.SHFileOperationW(ctypes.byref(operation))

    if result != 0:
        raise OSError(
            result,
            f"Windows Recycle Bin operation failed (code {result}). "
            "ফাইলটি Recycle Bin-এ পাঠানো যায়নি।"
        )
    if operation.fAnyOperationsAborted:
        raise RuntimeError(
            "Windows অপারেশন বাতিল করেছে; ফাইল Recycle Bin-এ পাঠানো সম্পূর্ণ হয়নি।"
        )



# ==================================================
# THREAD SIGNALS
# ==================================================

class WorkerSignals(QObject):
    finished = Signal(object)


# ==================================================
# MAIN APPLICATION
# ==================================================

class VideoReviewPro(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Video Review Pro")
        self.resize(1250, 750)

        self.folder = None
        self.files = []
        self.current_index = 0
        self.reviewed = set()

        self.session_data = self.load_session()

        self.instance = None
        self.player = None
        self.media = None

        self.busy = False
        self.worker_thread = None
        self.worker_signals = None

        self.build_ui()

        # KEYBOARD SHORTCUTS
        self.delete_shortcut = QShortcut(QKeySequence(Qt.Key_Delete), self)
        self.delete_shortcut.setContext(Qt.ApplicationShortcut)
        self.delete_shortcut.activated.connect(self.delete_video)

        self.next_shortcut = QShortcut(QKeySequence(Qt.Key_Right), self)
        self.next_shortcut.setContext(Qt.ApplicationShortcut)
        self.next_shortcut.activated.connect(self.next_video)

        self.create_instance()
        self.create_player()

    # ==================================================
    # SESSION
    # ==================================================

    def load_session(self):
        try:
            if SESSION_FILE.exists():
                with open(SESSION_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)

                    if "folders" in data:
                        return data
        except Exception:
            pass

        return {"folders": {}}

    def save_session(self):
        try:
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    self.session_data,
                    f,
                    ensure_ascii=False,
                    indent=2
                )
        except Exception:
            pass

    def folder_data(self):
        if not self.folder:
            return {}

        key = str(self.folder.resolve())

        if key not in self.session_data["folders"]:
            self.session_data["folders"][key] = {
                "reviewed": [],
                "current": 0,
                "kept": 0,
                "deleted": 0
            }

        return self.session_data["folders"][key]

    # ==================================================
    # UI
    # ==================================================

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main = QVBoxLayout(central)

        top = QHBoxLayout()

        self.folder_label = QLabel(
            "কোনো ফোল্ডার নির্বাচন করা হয়নি"
        )
        self.folder_label.setStyleSheet(
            "font-size:16px;font-weight:bold;"
        )

        open_btn = QPushButton("📂 Open Folder")
        open_btn.clicked.connect(self.open_folder)

        top.addWidget(self.folder_label)
        top.addWidget(open_btn)

        main.addLayout(top)

        splitter = QSplitter(Qt.Horizontal)

        # VIDEO PLAYER

        player_widget = QWidget()
        player_layout = QVBoxLayout(player_widget)

        self.video_frame = QWidget()
        self.video_frame.setAttribute(
            Qt.WA_NativeWindow, True
        )
        self.video_frame.setStyleSheet("background:black;")

        player_layout.addWidget(self.video_frame, 1)

        self.info_label = QLabel("ভিডিও নির্বাচন করুন")
        player_layout.addWidget(self.info_label)

        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setRange(0, 1000)
        self.position_slider.sliderMoved.connect(
            self.seek_video
        )
        player_layout.addWidget(self.position_slider)

        controls = QHBoxLayout()

        prev_btn = QPushButton("⏮ Previous")
        prev_btn.clicked.connect(self.previous_video)

        play_btn = QPushButton("▶ Play / Pause")
        play_btn.clicked.connect(self.toggle_play)

        next_btn = QPushButton("Next ⏭")
        next_btn.clicked.connect(self.next_video)

        controls.addWidget(prev_btn)
        controls.addWidget(play_btn)
        controls.addWidget(next_btn)

        player_layout.addLayout(controls)

        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume"))

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.valueChanged.connect(
            self.change_volume
        )

        volume_layout.addWidget(self.volume_slider)
        player_layout.addLayout(volume_layout)

        # VIDEO LIST

        list_widget = QWidget()
        list_layout = QVBoxLayout(list_widget)

        list_layout.addWidget(QLabel("ভিডিও তালিকা"))

        self.video_list = QListWidget()
        self.video_list.currentRowChanged.connect(
            self.list_selected
        )

        list_layout.addWidget(self.video_list)

        splitter.addWidget(player_widget)
        splitter.addWidget(list_widget)
        splitter.setSizes([850, 350])

        main.addWidget(splitter, 1)

        # ACTION BUTTONS

        actions = QHBoxLayout()

        keep_btn = QPushButton("✅ KEEP")
        keep_btn.setStyleSheet(
            "background:#16803c;color:white;"
            "font-weight:bold;padding:12px;"
        )
        keep_btn.clicked.connect(self.keep_video)

        delete_btn = QPushButton("🗑 DELETE")
        delete_btn.setStyleSheet(
            "background:#bd2525;color:white;"
            "font-weight:bold;padding:12px;"
        )
        delete_btn.clicked.connect(self.delete_video)

        skip_btn = QPushButton("⏭ SKIP")
        skip_btn.clicked.connect(self.next_video)

        actions.addWidget(keep_btn)
        actions.addWidget(delete_btn)
        actions.addWidget(skip_btn)

        main.addLayout(actions)

        self.status_label = QLabel("Ready")
        main.addWidget(self.status_label)

    # ==================================================
    # VLC
    # ==================================================

    def create_instance(self):
        self.instance = vlc.Instance(
            "--no-video-title-show",
            f"--plugin-path={PLUGIN_DIR}"
        )

        if self.instance is None:
            raise RuntimeError("VLC চালু হয়নি।")

    def create_player(self):
        if self.player is not None:
            return

        self.player = self.instance.media_player_new()

        self.player.set_hwnd(
            int(self.video_frame.winId())
        )

        self.player.audio_set_volume(
            self.volume_slider.value()
        )

    def release_video(self):
        player = self.player
        media = self.media

        self.player = None
        self.media = None

        if player:
            try:
                player.stop()
            except Exception:
                pass

            try:
                player.set_media(None)
            except Exception:
                pass

            try:
                player.release()
            except Exception:
                pass

        if media:
            try:
                media.release()
            except Exception:
                pass

        self.position_slider.setValue(0)

    def play_file(self, path):
        self.release_video()
        self.create_player()

        self.media = self.instance.media_new(str(path))
        self.player.set_media(self.media)

        self.player.audio_set_volume(
            self.volume_slider.value()
        )

        self.player.play()
        self.info_label.setText(path.name)

    def toggle_play(self):
        if self.busy or not self.player:
            return

        try:
            if self.player.is_playing():
                self.player.pause()
            else:
                self.player.play()
        except Exception:
            pass

    def change_volume(self, value):
        if self.player:
            try:
                self.player.audio_set_volume(value)
            except Exception:
                pass

    def seek_video(self, value):
        if self.player:
            try:
                self.player.set_position(value / 1000)
            except Exception:
                pass
                    # ==================================================
    # FOLDER
    # ==================================================

    def open_folder(self):
        if self.busy:
            return

        folder = QFileDialog.getExistingDirectory(
            self,
            "ভিডিও ফোল্ডার নির্বাচন করুন"
        )

        if not folder:
            return

        self.release_video()

        self.folder = Path(folder)
        self.files = []
        self.reviewed = set()
        self.current_index = 0

        data = self.folder_data()
        self.reviewed = set(data.get("reviewed", []))

        self.files = sorted(
            [
                p for p in self.folder.iterdir()
                if p.is_file()
                and p.suffix.lower() in VIDEO_EXTENSIONS
            ],
            key=lambda p: p.name.lower()
        )

        self.video_list.blockSignals(True)
        self.video_list.clear()

        for path in self.files:
            self.video_list.addItem(path.name)

        self.video_list.blockSignals(False)

        self.folder_label.setText(str(self.folder))

        if not self.files:
            self.info_label.setText(
                "এই ফোল্ডারে কোনো ভিডিও পাওয়া যায়নি"
            )
            self.update_status()
            return

        self.current_index = min(
            data.get("current", 0),
            len(self.files) - 1
        )

        self.update_list_colors()
        self.play_current()

    # ==================================================
    # NAVIGATION
    # ==================================================

    def play_current(self):
        if not self.files or self.busy:
            return

        self.current_index = max(
            0,
            min(self.current_index, len(self.files) - 1)
        )

        path = self.files[self.current_index]

        self.video_list.blockSignals(True)
        self.video_list.setCurrentRow(self.current_index)
        self.video_list.blockSignals(False)

        self.play_file(path)

        data = self.folder_data()
        data["current"] = self.current_index

        self.save_session()
        self.update_list_colors()
        self.update_status()

    def next_video(self):
        if self.busy:
            return

        if self.current_index < len(self.files) - 1:
            self.current_index += 1
            self.play_current()

    def previous_video(self):
        if self.busy:
            return

        if self.current_index > 0:
            self.current_index -= 1
            self.play_current()

    def list_selected(self, row):
        if self.busy:
            return

        if row < 0 or row >= len(self.files):
            return

        self.current_index = row
        self.play_current()

    # ==================================================
    # BACKGROUND FILE WORKER
    # ==================================================

    def run_file_worker(self, source, destination, action):
        player = self.player
        media = self.media

        self.player = None
        self.media = None
        self.position_slider.setValue(0)

        signals = WorkerSignals()
        self.worker_signals = signals

        signals.finished.connect(self.worker_finished)

        def worker():
            error = None

            # VLC বন্ধ ও রিলিজ
            if player:
                try:
                    player.stop()
                except Exception:
                    pass

                try:
                    player.set_media(None)
                except Exception:
                    pass

                time.sleep(0.4)

                try:
                    player.release()
                except Exception:
                    pass

            if media:
                try:
                    media.release()
                except Exception:
                    pass

            # ফাইল অপারেশন
            try:
                if action == "delete":
                    warning = None
                    caption_path, caption_warning = find_caption_companion(source)
                    warning = caption_warning

                    # Only the exact companion TXT is eligible. Both files are
                    # submitted together to Windows so they go to the Recycle Bin.
                    files_to_recycle = [source]
                    if caption_path is not None:
                        files_to_recycle.append(caption_path)

                    for attempt in range(12):
                        try:
                            if not source.exists():
                                raise FileNotFoundError(
                                    f"ভিডিও ফাইল পাওয়া যায়নি: {source}"
                                )

                            move_files_to_recycle_bin(files_to_recycle)
                            error = None
                            break

                        except PermissionError:
                            error = (
                                "ফাইলটি এখনও Windows দ্বারা "
                                "ব্যবহৃত হচ্ছে।"
                            )
                            if attempt < 11:
                                time.sleep(0.5)

                        except Exception as e:
                            error = str(e)
                            break

                elif action == "keep":
                    for attempt in range(12):
                        try:
                            shutil.move(
                                str(source),
                                str(destination)
                            )

                            error = None
                            break

                        except PermissionError:
                            error = (
                                "ফাইলটি এখনও Windows দ্বারা "
                                "ব্যবহৃত হচ্ছে।"
                            )
                            time.sleep(0.5)

                        except Exception as e:
                            error = str(e)
                            break

            except Exception as e:
                error = str(e)

            signals.finished.emit({
                "source": source,
                "action": action,
                "error": error,
                "warning": warning if action == "delete" else None
            })

        self.worker_thread = threading.Thread(
            target=worker,
            daemon=True
        )
        self.worker_thread.start()

    # ==================================================
    # KEEP
    # ==================================================

    def keep_video(self):
        if self.busy or not self.files:
            return

        source = self.files[self.current_index]

        keep_folder = self.folder / "KEEP"

        try:
            keep_folder.mkdir(exist_ok=True)
        except Exception as e:
            QMessageBox.critical(
                self, "KEEP Error", str(e)
            )
            return

        destination = keep_folder / source.name

        if destination.exists():
            QMessageBox.warning(
                self,
                "সমস্যা",
                "KEEP ফোল্ডারে একই নামের ফাইল আছে।"
            )
            return

        self.busy = True
        self.status_label.setText(
            "KEEP হচ্ছে... অ্যাপ সচল থাকবে"
        )

        self.run_file_worker(
            source, destination, "keep"
        )

    # ==================================================
    # DELETE - NO CONFIRMATION
    # ==================================================

    def delete_video(self):
        if self.busy or not self.files:
            return

        source = self.files[self.current_index]

        self.busy = True
        self.status_label.setText(
            "DELETE হচ্ছে... অ্যাপ সচল থাকবে"
        )

        self.run_file_worker(
            source, None, "delete"
        )
            # ==================================================
    # WORKER RESULT
    # ==================================================

    def worker_finished(self, result):
        self.busy = False
        self.worker_thread = None

        source = result["source"]
        action = result["action"]
        error = result["error"]
        warning = result.get("warning")

        if error is not None:
            QMessageBox.critical(
                self, "File Error", str(error)
            )

            if self.files:
                self.play_current()

            return

        if action == "keep":
            self.finish_list_action(source, "kept")

        elif action == "delete":
            self.finish_list_action(source, "deleted")
            if warning:
                QMessageBox.warning(self, "Caption TXT সতর্কতা", warning)

    # ==================================================
    # LIST UPDATE
    # ==================================================

    def finish_list_action(self, source, action):
        data = self.folder_data()

        data[action] = data.get(action, 0) + 1

        data["reviewed"] = list(
            set(data.get("reviewed", []))
            | {source.name}
        )

        if source in self.files:
            index = self.files.index(source)
            self.files.pop(index)

            self.video_list.blockSignals(True)
            self.video_list.takeItem(index)
            self.video_list.blockSignals(False)

            if index < self.current_index:
                self.current_index -= 1

        if self.current_index >= len(self.files):
            self.current_index = max(
                0, len(self.files) - 1
            )

        data["current"] = self.current_index
        self.save_session()

        if self.files:
            self.play_current()
        else:
            self.release_video()
            self.info_label.setText("সব ভিডিও শেষ!")
            self.update_status()

    # ==================================================
    # COLORS
    # ==================================================

    def update_list_colors(self):
        for i in range(self.video_list.count()):
            item = self.video_list.item(i)

            if i == self.current_index:
                item.setBackground(QColor("#b8860b"))
                item.setForeground(QColor("white"))

            elif self.files[i].name in self.reviewed:
                item.setBackground(QColor("#173b66"))
                item.setForeground(QColor("white"))

            else:
                item.setBackground(QColor("#303030"))
                item.setForeground(QColor("white"))

    # ==================================================
    # STATUS
    # ==================================================

    def update_status(self):
        data = self.folder_data()

        self.status_label.setText(
            f"বাকি: {len(self.files)} | "
            f"দেখা হয়েছে: {len(data.get('reviewed', []))} | "
            f"KEEP: {data.get('kept', 0)} | "
            f"DELETE: {data.get('deleted', 0)}"
        )

    # ==================================================
    # CLOSE
    # ==================================================

    def closeEvent(self, event):
        if self.busy:
            QMessageBox.warning(
                self,
                "অপেক্ষা করুন",
                "ফাইল অপারেশন চলছে। কাজ শেষ হলে বন্ধ করুন।"
            )
            event.ignore()
            return

        self.save_session()
        self.release_video()

        try:
            if self.instance:
                self.instance.release()
                self.instance = None
        except Exception:
            pass

        event.accept()


# ==================================================
# START
# ==================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = VideoReviewPro()
    window.show()

    sys.exit(app.exec())
