
import sys
import os
import json
import gc
import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QTimerdc 
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QListWidget,
    QListWidgetItem, QFileDialog, QMessageBox, QSlider
)

# =========================================
# VLC DLL SETUP
# =========================================

BASE_DIR = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).parent
)

VLC_DIR = None

candidates = [
    BASE_DIR / "VLC",
    BASE_DIR,
    Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "VideoLAN" / "VLC",
    Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
        / "VideoLAN" / "VLC"
]

for candidate in candidates:
    if (candidate / "libvlc.dll").exists():
        VLC_DIR = candidate
        break

if VLC_DIR is None:
    raise FileNotFoundError(
        "libvlc.dll পাওয়া যায়নি। VLC ফাইলগুলো অ্যাপের পাশে রাখুন।"
    )

VLC_DLL_HANDLE = None

if hasattr(os, "add_dll_directory"):
    VLC_DLL_HANDLE = os.add_dll_directory(str(VLC_DIR))

os.environ["PATH"] = (
    str(VLC_DIR) + os.pathsep + os.environ.get("PATH", "")
)

PLUGIN_DIR = VLC_DIR / "plugins"

if PLUGIN_DIR.exists():
    os.environ["VLC_PLUGIN_PATH"] = str(PLUGIN_DIR)

import vlc

# =========================================
# SETTINGS
# =========================================

EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".wmv",
    ".flv", ".webm", ".m4v", ".3gp",
    ".mpeg", ".mpg", ".ts", ".mts"
}

SESSION_FILE = Path.home() / "VideoReviewPro_session.json"


def setup_vlc():
    args = [
        "--no-video-title-show",
        "--quiet"
    ]

    if PLUGIN_DIR.exists():
        args.append("--plugin-path=" + str(PLUGIN_DIR))

    return vlc.Instance(*args)


# =========================================
# MAIN APP
# =========================================

class VideoReview(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Video Review Pro")
        self.resize(1350, 800)

        self.files = []
        self.current = -1
        self.folder = ""

        self.reviewed = set()
        self.deleted = 0
        self.kept = 0

        self.instance = None
        self.player = None
        self.media = None

        self.deleting = False
        self.pending_action = None
        self.pending_path = None
        self.pending_index = -1
        self.attempts = 0

        self.finished_current = False

        self.session_data = {
            "folder": "",
            "current": 0,
            "folders": {}
        }

        self.load_session_data()
        self.make_ui()
        self.create_player()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_player)
        self.timer.start(300)

        self.restore_session()

    # =====================================
    # UI
    # =====================================

    def make_ui(self):

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #17191f;
                color: white;
            }

            QListWidget {
                background: #222631;
                border: 1px solid #454b59;
                font-size: 14px;
                outline: none;
            }

            QListWidget::item {
                padding: 9px;
                border-bottom: 1px solid #343946;
            }

            QListWidget::item:selected {
                background: #39465c;
            }

            QPushButton {
                background: #354052;
                color: white;
                padding: 11px;
                border-radius: 5px;
                font-size: 13px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #50617b;
            }

            QLabel {
                font-size: 14px;
            }
        """)

        root = QWidget()
        main = QHBoxLayout(root)

        left = QVBoxLayout()
        left.addWidget(QLabel("VIDEO LIST"))

        self.list = QListWidget()
        self.list.setMinimumWidth(300)
        self.list.itemDoubleClicked.connect(self.play_selected)

        left.addWidget(self.list)
        main.addLayout(left, 1)

        right = QVBoxLayout()
        main.addLayout(right, 3)

        self.video = QWidget()
        self.video.setStyleSheet("background: black;")
        self.video.setAttribute(Qt.WA_NativeWindow, True)

        right.addWidget(self.video, 1)

        self.status = QLabel("ভিডিও ফোল্ডার নির্বাচন করুন")
        right.addWidget(self.status)

        buttons = QHBoxLayout()

        controls = [
            ("📁 OPEN FOLDER", self.open_folder),
            ("⏮ PREVIOUS", self.previous),
            ("▶ / ⏸ PLAY", self.toggle),
            ("NEXT ⏭", self.next),
            ("🟢 KEEP", self.keep_video),
            ("⏩ SKIP", self.skip_video),
            ("🔴 DELETE", self.delete_video),
            ("⛶ FULLSCREEN", self.fullscreen)
        ]

        for label, function in controls:
            button = QPushButton(label)
            button.clicked.connect(function)
            buttons.addWidget(button)

        right.addLayout(buttons)

        timeline = QHBoxLayout()

        self.elapsed = QLabel("00:00")
        timeline.addWidget(self.elapsed)

        self.seek = QSlider(Qt.Horizontal)
        self.seek.sliderReleased.connect(self.seek_video)
        timeline.addWidget(self.seek, 1)

        self.total_time = QLabel("00:00")
        timeline.addWidget(self.total_time)

        right.addLayout(timeline)

        volume_row = QHBoxLayout()
        volume_row.addWidget(QLabel("Volume"))

        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(80)
        self.volume.valueChanged.connect(self.change_volume)

        volume_row.addWidget(self.volume)
        right.addLayout(volume_row)

        self.stats = QLabel("")
        right.addWidget(self.stats)

        self.setCentralWidget(root)
        self.update_stats()

    # =====================================
    # PLAYER MANAGEMENT
    # =====================================

    def create_player(self):

        self.instance = setup_vlc()
        self.player = self.instance.media_player_new()

        self.player.set_hwnd(int(self.video.winId()))
        self.player.audio_set_volume(self.volume.value())

    def close_player(self):

        try:
            if self.player:
                self.player.stop()
                self.player.set_media(None)
                self.player.release()
        except Exception:
            pass

        self.player = None

        try:
            if self.media:
                self.media.release()
        except Exception:
            pass

        self.media = None

        try:
            if self.instance:
                self.instance.release()
        except Exception:
            pass

        self.instance = None
        gc.collect()

    # =====================================
    # SESSION DATA
    # =====================================

    def load_session_data(self):

        try:
            if SESSION_FILE.exists():
                data = json.loads(
                    SESSION_FILE.read_text(encoding="utf-8")
                )

                if isinstance(data, dict):
                    self.session_data.update(data)

        except Exception:
            pass

        if not isinstance(self.session_data.get("folders"), dict):
            self.session_data["folders"] = {}

    def save_session(self):

        try:
            self.session_data["folder"] = self.folder
            self.session_data["current"] = self.current

            if self.folder:
                key = str(Path(self.folder).resolve())

                self.session_data["folders"][key] = {
                    "reviewed": sorted(self.reviewed),
                    "deleted": self.deleted,
                    "kept": self.kept
                }

            SESSION_FILE.write_text(
                json.dumps(
                    self.session_data,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

        except Exception:
            pass

    def load_folder_progress(self):

        self.reviewed = set()
        self.deleted = 0
        self.kept = 0

        key = str(Path(self.folder).resolve())

        data = self.session_data["folders"].get(key, {})

        self.reviewed = set(data.get("reviewed", []))
        self.deleted = data.get("deleted", 0)
        self.kept = data.get("kept", 0)

    def restore_session(self):

        folder = self.session_data.get("folder", "")

        if folder and Path(folder).is_dir():
            self.load_folder(folder, restore=True)

    # =====================================
    # FOLDER MANAGEMENT
    # =====================================

    def open_folder(self):

        if self.deleting:
            return

        folder = QFileDialog.getExistingDirectory(
            self,
            "নতুন ভিডিও ফোল্ডার নির্বাচন করুন"
        )

        if folder:
            self.load_folder(folder)

    def load_folder(self, folder, restore=False):

        if self.deleting:
            return

        if not Path(folder).is_dir():
            return

        # পুরোনো Player বন্ধ

        self.close_player()

        # পুরোনো ফোল্ডারের তালিকা বাদ

        self.folder = str(Path(folder).resolve())
        self.files = []
        self.current = -1
        self.reviewed = set()
        self.deleted = 0
        self.kept = 0

        self.list.clear()

        self.seek.setValue(0)
        self.elapsed.setText("00:00")
        self.total_time.setText("00:00")

        # নতুন ফোল্ডারের Progress

        self.load_folder_progress()

        # নতুন Player চালু

        self.create_player()

        # নতুন ভিডিও লোড

        self.files = sorted(
            [
                str(p)
                for p in Path(self.folder).iterdir()
                if p.is_file()
                and p.suffix.lower() in EXTENSIONS
            ],
            key=lambda p: p.name.lower()
        )

        self.refresh()

        if self.files:

            if restore:
                index = self.session_data.get("current", 0)
                index = max(0, min(index, len(self.files) - 1))
                self.play(index)
            else:
                self.play(0)

        else:
            self.status.setText(
                "এই ফোল্ডারে কোনো ভিডিও পাওয়া যায়নি।"
            )

        self.save_session()

    # =====================================
    # VIDEO LIST AND COLORS
    # =====================================

    def refresh(self):

        self.list.clear()

        for path in self.files:

            name = Path(path).name
            item = QListWidgetItem(name)

            if name in self.reviewed:
                item.setText("✓  " + name)
                item.setBackground(QBrush(QColor("#123b63")))
                item.setForeground(QBrush(QColor("#d6eaff")))

            self.list.addItem(item)

        self.update_stats()

    def update_current_color(self):

        if not hasattr(self, "list"):
            return

        for i in range(self.list.count()):

            item = self.list.item(i)
            filename = Path(self.files[i]).name

            if i == self.current:
                item.setBackground(QBrush(QColor("#66501c")))
                item.setForeground(QBrush(QColor("#ffffff")))

            elif filename in self.reviewed:
                item.setBackground(QBrush(QColor("#123b63")))
                item.setForeground(QBrush(QColor("#d6eaff")))

            else:
                item.setBackground(QBrush(QColor("#222631")))
                item.setForeground(QBrush(QColor("#ffffff")))

    def update_stats(self):

        self.stats.setText(
            f"মোট: {len(self.files)}   |   "
            f"দেখা: {len(self.reviewed)}   |   "
            f"KEEP: {self.kept}   |   "
            f"DELETE: {self.deleted}"
        )

        self.update_current_color()

    # =====================================
    # PLAY VIDEO
    # =====================================

    def play(self, index):

        if self.deleting:
            return

        if not 0 <= index < len(self.files):
            return

        self.current = index
        self.finished_current = False

        path = self.files[index]

        try:

            if self.media:
                self.media.release()
                self.media = None

            self.media = self.instance.media_new_path(path)

            self.player.set_media(self.media)
            self.player.set_hwnd(int(self.video.winId()))
            self.player.audio_set_volume(self.volume.value())
            self.player.play()

            self.status.setText(
                f"চলছে: {Path(path).name} "
                f"({index + 1}/{len(self.files)})"
            )

            self.list.setCurrentRow(index)
            self.update_current_color()

            self.seek.setValue(0)
            self.elapsed.setText("00:00")
            self.total_time.setText("00:00")

            self.save_session()

        except Exception as e:

            QMessageBox.warning(
                self,
                "Playback Error",
                str(e)
            )

    def play_selected(self, item):
        self.play(self.list.row(item))

    def toggle(self):

        if self.deleting:
            return

        if self.current < 0:

            if self.files:
                self.play(0)

        elif self.player.is_playing():
            self.player.pause()

        else:
            self.player.play()

    def next(self):

        if not self.deleting and self.current + 1 < len(self.files):
            self.play(self.current + 1)

    def previous(self):

        if not self.deleting and self.current > 0:
            self.play(self.current - 1)

    # =====================================
    # REVIEW
    # =====================================

    def mark_reviewed(self):

        if self.current < 0:
            return

        filename = Path(self.files[self.current]).name

        self.reviewed.add(filename)
        self.update_stats()
        self.save_session()

    def skip_video(self):

        if self.current < 0 or self.deleting:
            return

        self.next()

    # =====================================
    # KEEP VIDEO
    # =====================================

    def keep_video(self):

        if self.current < 0 or self.deleting:
            return

        self.deleting = True

        self.pending_action = "keep"
        self.pending_path = self.files[self.current]
        self.pending_index = self.current
        self.attempts = 0

        self.status.setText("ভিডিও KEEP ফোল্ডারে সরানো হচ্ছে...")

        self.close_player()

        QTimer.singleShot(500, self.finish_action)

    # =====================================
    # DELETE VIDEO
    # =====================================

    def delete_video(self):

        if self.current < 0 or self.deleting:
            return

        answer = QMessageBox.question(
            self,
            "Confirm Delete",
            "আপনি কি এই ভিডিওটি স্থায়ীভাবে মুছে ফেলতে চান?\n\n"
            + Path(self.files[self.current]).name,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        self.deleting = True

        self.pending_action = "delete"
        self.pending_path = self.files[self.current]
        self.pending_index = self.current
        self.attempts = 0

        self.status.setText("ভিডিও DELETE হচ্ছে...")

        self.close_player()

        QTimer.singleShot(500, self.finish_action)

    # =====================================
    # FINISH KEEP / DELETE
    # =====================================

    def finish_action(self):

        try:

            path = self.pending_path
            old_index = self.pending_index
            action = self.pending_action

            if not path or not action:
                self.action_failed("কাজটি সম্পন্ন করা যায়নি।")
                return

            if action == "keep":

                keep_folder = Path(self.folder) / "KEEP"
                keep_folder.mkdir(exist_ok=True)

                source = Path(path)
                destination = keep_folder / source.name

                count = 1

                while destination.exists():
                    destination = keep_folder / (
                        source.stem + f"_{count}" + source.suffix
                    )
                    count += 1

                shutil.move(str(source), str(destination))
                self.kept += 1

            elif action == "delete":

                if os.path.exists(path):
                    os.remove(path)

                self.deleted += 1

            self.files.pop(old_index)

            self.pending_action = None
            self.pending_path = None
            self.pending_index = -1

            self.close_player()
            self.create_player()

            # পরের ভিডিও চালানোর আগে Lock খুলে দাও

            self.deleting = False
            self.current = -1

            self.refresh()

            if self.files:
                self.play(min(old_index, len(self.files) - 1))
            else:
                self.status.setText("সব ভিডিও শেষ!")

            self.save_session()

        except PermissionError:

            self.attempts += 1

            if self.attempts < 20:
                QTimer.singleShot(700, self.finish_action)
            else:
                self.action_failed(
                    "Windows ফাইলটি Lock করে রেখেছে। "
                    "অন্য কোনো প্রোগ্রাম ফাইলটি ব্যবহার করছে কি না দেখুন।"
                )

        except Exception as e:
            self.action_failed(str(e))

    def action_failed(self, message):

        old_index = self.pending_index

        self.pending_action = None
        self.pending_path = None
        self.pending_index = -1
        self.deleting = False

        self.close_player()
        self.create_player()

        QMessageBox.critical(
            self,
            "Action Error",
            message
        )

        if self.files and 0 <= old_index < len(self.files):
            self.play(old_index)

    # =====================================
    # PLAYER UPDATE
    # =====================================

    def update_player(self):

        if self.current < 0 or self.deleting or not self.player:
            return

        try:

            length = self.player.get_length()
            position = self.player.get_time()

            if length > 0:
                self.seek.setRange(0, length)
                self.total_time.setText(self.clock(length))

            if position >= 0:

                if not self.seek.isSliderDown():
                    self.seek.setValue(position)

                self.elapsed.setText(self.clock(position))

            if (
                self.player.get_state() == vlc.State.Ended
                and not self.finished_current
            ):

                self.finished_current = True
                self.mark_reviewed()
                self.next()

        except Exception:
            pass

    # =====================================
    # SEEK / VOLUME
    # =====================================

    def seek_video(self):

        if self.player:
            self.player.set_time(self.seek.value())

    def change_volume(self, value):

        if self.player:
            self.player.audio_set_volume(value)

    def clock(self, ms):

        seconds = max(0, ms // 1000)
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    # =====================================
    # FULLSCREEN
    # =====================================

    def fullscreen(self):

        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    # =====================================
    # EXIT
    # =====================================

    def closeEvent(self, event):

        self.save_session()

        if hasattr(self, "timer"):
            self.timer.stop()

        self.close_player()
        event.accept()


# =========================================
# START APP
# =========================================

app = QApplication(sys.argv)

try:

    window = VideoReview()
    window.show()

    sys.exit(app.exec())

except Exception as e:

    QMessageBox.critical(
        None,
        "Startup Error",
        str(e)
    )

    raise
