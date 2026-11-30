
import sys
import os
import json
from pathlib import Path
import vlc

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import *

EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".wmv",
    ".flv", ".webm", ".m4v", ".3gp", ".mpeg", ".mpg"
}


def setup_vlc():
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    vlc_dir = base / "VLC"

    if vlc_dir.exists():
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(str(vlc_dir))
        os.environ["PATH"] = str(vlc_dir) + os.pathsep + os.environ.get("PATH", "")
        os.environ["VLC_PLUGIN_PATH"] = str(vlc_dir / "plugins")

    return vlc.Instance("--no-video-title-show", "--quiet")


class VideoReview(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Video Review Pro")
        self.resize(1250, 750)

        self.files = []
        self.current = -1
        self.folder = ""
        self.deleted = 0
        self.reviewed = set()
        self.finished_current = False
        self.deleting = False
        self.delete_attempts = 0
        self.delete_path = ""
        self.delete_index = -1

        self.instance = setup_vlc()
        self.player = self.instance.media_player_new()

        self.make_ui()
        self.player.set_hwnd(int(self.video.winId()))

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_player)
        self.timer.start(300)

        self.load_session()

    def make_ui(self):
        self.setStyleSheet("""
            QMainWindow,QWidget {background:#17191f;color:white;}
            QListWidget {background:#252933;border:1px solid #444;font-size:14px;}
            QPushButton {background:#354052;color:white;padding:10px;border-radius:5px;}
            QPushButton:hover {background:#50617b;}
            QLabel {font-size:14px;}
        """)

        root = QWidget()
        main = QHBoxLayout(root)

        self.list = QListWidget()
        self.list.setMinimumWidth(280)
        self.list.itemDoubleClicked.connect(self.play_selected)
        main.addWidget(self.list, 1)

        right = QVBoxLayout()
        main.addLayout(right, 3)

        self.video = QWidget()
        self.video.setStyleSheet("background:black;")
        self.video.setAttribute(Qt.WA_NativeWindow, True)
        right.addWidget(self.video, 1)

        self.status = QLabel("ভিডিও ফোল্ডার নির্বাচন করুন")
        right.addWidget(self.status)

        buttons = QHBoxLayout()

        for label, fn in [
            ("📁 ফোল্ডার খুলুন", self.open_folder),
            ("⏮ আগের", self.previous),
            ("▶ / ⏸ Play", self.toggle),
            ("পরের ⏭", self.next),
            ("🗑 DELETE", self.delete_video),
            ("⛶ Fullscreen", self.fullscreen)
        ]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            buttons.addWidget(b)

        right.addLayout(buttons)

        timeline = QHBoxLayout()

        self.elapsed = QLabel("00:00")
        timeline.addWidget(self.elapsed)

        self.seek = QSlider(Qt.Horizontal)
        self.seek.sliderReleased.connect(
            lambda: self.player.set_time(self.seek.value())
        )
        timeline.addWidget(self.seek, 1)

        self.total_time = QLabel("00:00")
        timeline.addWidget(self.total_time)
        right.addLayout(timeline)

        volrow = QHBoxLayout()
        volrow.addWidget(QLabel("Volume"))

        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(80)
        self.volume.valueChanged.connect(self.player.audio_set_volume)
        volrow.addWidget(self.volume)
        right.addLayout(volrow)

        self.stats = QLabel("মোট: 0 | দেখা: 0 | ডিলিট: 0")
        right.addWidget(self.stats)

        self.setCentralWidget(root)

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "ভিডিও ফোল্ডার নির্বাচন")

        if not folder:
            return

        self.stop_and_release_media()

        self.folder = folder
        self.files = sorted(
            [
                str(p) for p in Path(folder).iterdir()
                if p.is_file() and p.suffix.lower() in EXTENSIONS
            ],
            key=lambda p: Path(p).name.lower()
        )

        self.current = -1
        self.deleted = 0
        self.reviewed.clear()
        self.refresh()

        if self.files:
            self.play(0)
        else:
            self.status.setText("এই ফোল্ডারে ভিডিও পাওয়া যায়নি।")

        self.save_session()

    def refresh(self):
        self.list.clear()

        for path in self.files:
            self.list.addItem(Path(path).name)

        self.update_stats()

    def update_stats(self):
        self.stats.setText(
            f"মোট: {len(self.files)} | দেখা: {len(self.reviewed)} | ডিলিট: {self.deleted}"
        )

    def stop_and_release_media(self):
        self.player.stop()

        old_media = self.player.get_media()

        self.player.set_media(None)

        if old_media:
            old_media.release()

    def play(self, index):
        if self.deleting:
            return

        if not 0 <= index < len(self.files):
            return

        self.current = index
        self.finished_current = False
        self.list.setCurrentRow(index)

        old_media = self.player.get_media()

        media = self.instance.media_new_path(self.files[index])
        self.player.set_media(media)

        if old_media:
            old_media.release()

        self.player.set_hwnd(int(self.video.winId()))
        self.player.audio_set_volume(self.volume.value())
        self.player.play()

        self.status.setText(
            f"চলছে: {Path(self.files[index]).name} ({index+1}/{len(self.files)})"
        )

        self.save_session()

    def play_selected(self, item):
        self.play(self.list.row(item))

    def toggle(self):
        if self.deleting:
            return

        if self.current == -1:
            if self.files:
                self.play(0)
        elif self.player.is_playing():
            self.player.pause()
        else:
            self.player.play()

    def next(self):
        if self.deleting:
            return

        if self.current + 1 < len(self.files):
            self.play(self.current + 1)

    def previous(self):
        if self.deleting:
            return

        if self.current > 0:
            self.play(self.current - 1)

    # স্থায়ীভাবে ভিডিও ডিলিট
    def delete_video(self):
        if self.deleting or self.current < 0:
            return

        self.delete_path = self.files[self.current]
        self.delete_index = self.current
        self.delete_attempts = 0
        self.deleting = True

        self.status.setText("ভিডিও ডিলিট হচ্ছে...")

        # VLC থেকে ভিডিওর সংযোগ সম্পূর্ণ বিচ্ছিন্ন
        self.stop_and_release_media()

        self.current = -1

        # Windows ফাইল Lock ছাড়ার জন্য একটু সময়
        QTimer.singleShot(400, self.try_delete)

    def try_delete(self):
        if not self.deleting:
            return

        try:
            # স্থায়ীভাবে ডিলিট
            os.remove(self.delete_path)

            old = self.delete_index

            self.files.pop(old)
            self.deleted += 1

            self.deleting = False
            self.current = -1

            self.refresh()

            if self.files:
                self.play(min(old, len(self.files) - 1))
            else:
                self.status.setText("সব ভিডিও শেষ!")
                self.current = -1

            self.save_session()

        except PermissionError:
            self.delete_attempts += 1

            if self.delete_attempts < 20:
                QTimer.singleShot(300, self.try_delete)
            else:
                self.deleting = False
                self.status.setText("ডিলিট করা যায়নি!")

                QMessageBox.critical(
                    self,
                    "Delete Error",
                    "Windows ফাইলটি Lock করে রেখেছে।\n"
                    "অন্য কোনো প্রোগ্রাম ফাইলটি ব্যবহার করছে কি না দেখুন।"
                )

                if self.files and 0 <= self.delete_index < len(self.files):
                    self.play(self.delete_index)

        except Exception as e:
            self.deleting = False

            QMessageBox.critical(
                self, "Delete Error", str(e)
            )

            if self.files and 0 <= self.delete_index < len(self.files):
                self.play(self.delete_index)

    def update_player(self):
        if self.current < 0 or self.deleting:
            return

        length = self.player.get_length()
        position = self.player.get_time()

        if length > 0:
            self.seek.setRange(0, length)
            self.total_time.setText(self.clock(length))

        if position >= 0:
            if not self.seek.isSliderDown():
                self.seek.setValue(position)

            self.elapsed.setText(self.clock(position))

        if self.player.get_state() == vlc.State.Ended and not self.finished_current:
            self.finished_current = True
            self.reviewed.add(self.current)
            self.update_stats()
            self.next()

    def clock(self, ms):
        seconds = max(0, ms // 1000)
        return f"{seconds//60:02d}:{seconds%60:02d}"

    def fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def save_session(self):
        try:
            data = {
                "folder": self.folder,
                "current": self.current,
                "deleted": self.deleted
            }

            (Path.home() / "VideoReviewPro_session.json").write_text(
                json.dumps(data), encoding="utf-8"
            )

        except Exception:
            pass

    def load_session(self):
        try:
            f = Path.home() / "VideoReviewPro_session.json"

            if f.exists():
                data = json.loads(f.read_text(encoding="utf-8"))
                folder = data.get("folder", "")

                if Path(folder).is_dir():
                    self.folder = folder

                    self.files = sorted(
                        [
                            str(p) for p in Path(folder).iterdir()
                            if p.is_file() and p.suffix.lower() in EXTENSIONS
                        ],
                        key=lambda p: Path(p).name.lower()
                    )

                    self.deleted = data.get("deleted", 0)
                    self.refresh()

                    if self.files:
                        self.play(
                            min(max(data.get("current", 0), 0), len(self.files) - 1)
                        )

        except Exception:
            pass

    def closeEvent(self, event):
        self.save_session()
        self.timer.stop()
        self.stop_and_release_media()
        self.player.release()
        self.instance.release()
        event.accept()


app = QApplication(sys.argv)

try:
    window = VideoReview()
    window.show()
    sys.exit(app.exec())

except Exception as e:
    QMessageBox.critical(None, "Startup Error", str(e))
    raise
