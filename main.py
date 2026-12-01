
import os
import sys
import json
import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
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

        self.build_ui()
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
    # USER INTERFACE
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
        self.video_frame.setAttribute(Qt.WA_NativeWindow, True)
        self.video_frame.setStyleSheet("background:black;")

        player_layout.addWidget(self.video_frame, 1)

        self.info_label = QLabel("ভিডিও নির্বাচন করুন")
        player_layout.addWidget(self.info_label)

        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setRange(0, 1000)
        self.position_slider.sliderMoved.connect(self.seek_video)

        player_layout.addWidget(self.position_slider)

        controls = QHBoxLayout()

        play_btn = QPushButton("▶ Play / Pause")
        play_btn.clicked.connect(self.toggle_play)

        prev_btn = QPushButton("⏮ Previous")
        prev_btn.clicked.connect(self.previous_video)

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
        self.volume_slider.valueChanged.connect(self.change_volume)

        volume_layout.addWidget(self.volume_slider)
        player_layout.addLayout(volume_layout)

        # VIDEO LIST

        list_widget = QWidget()
        list_layout = QVBoxLayout(list_widget)

        list_layout.addWidget(QLabel("ভিডিও তালিকা"))

        self.video_list = QListWidget()
        self.video_list.currentRowChanged.connect(self.list_selected)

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
    # VLC ENGINE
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

        # প্রথমে প্লেয়ার বন্ধ
        old_player = self.player
        old_media = self.media

        self.player = None
        self.media = None

        if old_player is not None:

            try:
                old_player.stop()
            except Exception:
                pass

            try:
                old_player.set_media(None)
            except Exception:
                pass

            try:
                old_player.release()
            except Exception:
                pass

        # প্লেয়ার রিলিজের পরে Media রিলিজ
        if old_media is not None:

            try:
                old_media.release()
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

        self.info_label.setText(Path(path).name)

    def toggle_play(self):

        if self.busy or not self.player:
            return

        if self.player.is_playing():
            self.player.pause()
        else:
            self.player.play()

    def change_volume(self, value):

        if self.player:
            self.player.audio_set_volume(value)

    def seek_video(self, value):

        if self.player:
            self.player.set_position(value / 1000)

    # ==================================================
    # FOLDER MANAGEMENT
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

        self.reviewed = set(
            data.get("reviewed", [])
        )

        self.files = sorted([
            p for p in self.folder.iterdir()
            if p.is_file()
            and p.suffix.lower() in VIDEO_EXTENSIONS
        ])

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
    # VIDEO NAVIGATION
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
    # KEEP
    # ==================================================

    def keep_video(self):

        if self.busy or not self.files:
            return

        source = self.files[self.current_index]

        keep_folder = self.folder / "KEEP"
        keep_folder.mkdir(exist_ok=True)

        destination = keep_folder / source.name

        if destination.exists():

            QMessageBox.warning(
                self,
                "সমস্যা",
                "KEEP ফোল্ডারে একই নামের ফাইল আছে।"
            )
            return

        self.busy = True
        self.status_label.setText("ভিডিও বন্ধ হচ্ছে...")

        self.release_video()

        QTimer.singleShot(
            500,
            lambda: self.move_retry(source, destination, 0)
        )

    def move_retry(self, source, destination, attempt):

        try:

            shutil.move(
                str(source),
                str(destination)
            )

            self.busy = False
            self.finish_list_action(source, "kept")

        except Exception as e:

            if attempt < 8:

                self.status_label.setText(
                    f"ফাইল সরানো হচ্ছে... {attempt + 1}/8"
                )

                QTimer.singleShot(
                    500,
                    lambda: self.move_retry(
                        source, destination, attempt + 1
                    )
                )

            else:

                self.busy = False

                QMessageBox.critical(
                    self,
                    "KEEP Error",
                    str(e)
                )

                self.play_current()

    # ==================================================
    # DELETE - SAFE RETRY
    # ==================================================

    def delete_video(self):

        if self.busy or not self.files:
            return

        source = self.files[self.current_index]

        answer = QMessageBox.question(
            self,
            "Delete Confirmation",
            f"ভিডিওটি স্থায়ীভাবে ডিলিট করবেন?\n\n{source.name}",
            QMessageBox.Yes | QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        self.busy = True

        self.status_label.setText(
            "ভিডিও বন্ধ হচ্ছে..."
        )

        # VLC থেকে ভিডিও সম্পূর্ণ আলাদা
        self.release_video()

        # Windows-কে ফাইল লক ছাড়ার সময় দেওয়া
        QTimer.singleShot(
            700,
            lambda: self.delete_retry(source, 0)
        )

    def delete_retry(self, source, attempt):

        try:

            if source.exists():
                source.unlink()

            self.busy = False

            self.finish_list_action(
                source,
                "deleted"
            )

        except PermissionError as e:

            if attempt < 10:

                self.status_label.setText(
                    f"ফাইল লক মুক্ত হচ্ছে... {attempt + 1}/10"
                )

                QTimer.singleShot(
                    500,
                    lambda: self.delete_retry(source, attempt + 1)
                )

            else:

                self.busy = False

                QMessageBox.critical(
                    self,
                    "Delete Error",
                    "ফাইলটি এখনও অন্য কোনো প্রোগ্রাম ব্যবহার করছে।\n\n"
                    f"{e}"
                )

                self.play_current()

        except Exception as e:

            self.busy = False

            QMessageBox.critical(
                self,
                "Delete Error",
                str(e)
            )

            self.play_current()

    # ==================================================
    # UPDATE VIDEO LIST
    # ==================================================

    def finish_list_action(self, source, action):

        data = self.folder_data()

        data[action] = data.get(action, 0) + 1

        data["reviewed"] = list(
            set(data.get("reviewed", [])) | {source.name}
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
            self.current_index = max(0, len(self.files) - 1)

        data["current"] = self.current_index

        self.save_session()

        if self.files:

            self.play_current()

        else:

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
    # CLOSE APPLICATION
    # ==================================================

    def closeEvent(self, event):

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
