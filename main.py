
import sys, os
from pathlib import Path
from send2trash import send2trash
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import *
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".wmv",
              ".flv", ".webm", ".m4v", ".3gp", ".mpeg", ".mpg"}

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

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(0.8)

        self.make_ui()
        self.player.mediaStatusChanged.connect(self.media_status)
        self.player.positionChanged.connect(self.position_changed)
        self.player.durationChanged.connect(self.duration_changed)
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

        self.video = QVideoWidget()
        self.video.setStyleSheet("background:black;")
        right.addWidget(self.video, 1)
        self.player.setVideoOutput(self.video)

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
            lambda: self.player.setPosition(self.seek.value()))
        timeline.addWidget(self.seek, 1)
        self.total_time = QLabel("00:00")
        timeline.addWidget(self.total_time)
        right.addLayout(timeline)

        volrow = QHBoxLayout()
        volrow.addWidget(QLabel("Volume"))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(80)
        self.volume.valueChanged.connect(
            lambda v: self.audio.setVolume(v / 100))
        volrow.addWidget(self.volume)
        right.addLayout(volrow)

        self.stats = QLabel("মোট: 0 | দেখা: 0 | ডিলিট: 0")
        right.addWidget(self.stats)
        self.setCentralWidget(root)

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "ভিডিও ফোল্ডার নির্বাচন")
        if not folder:
            return
        self.folder = folder
        self.files = sorted(
            [str(p) for p in Path(folder).iterdir()
             if p.is_file() and p.suffix.lower() in EXTENSIONS],
            key=lambda p: Path(p).name.lower())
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
            f"মোট: {len(self.files)} | দেখা: {len(self.reviewed)} | ডিলিট: {self.deleted}")

    def play(self, index):
        if not 0 <= index < len(self.files):
            return
        self.current = index
        self.list.setCurrentRow(index)
        self.player.setSource(Path(self.files[index]).as_uri())
        self.player.play()
        self.status.setText(
            f"চলছে: {Path(self.files[index]).name} ({index+1}/{len(self.files)})")
        self.save_session()

    def play_selected(self, item):
        self.play(self.list.row(item))

    def toggle(self):
        if self.current == -1:
            if self.files:
                self.play(0)
        elif self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def next(self):
        if self.current + 1 < len(self.files):
            self.play(self.current + 1)

    def previous(self):
        if self.current > 0:
            self.play(self.current - 1)

    def delete_video(self):
        if self.current < 0:
            return
        path = self.files[self.current]
        answer = QMessageBox.question(
            self, "নিশ্চিত করুন",
            f"এই ভিডিওটি Recycle Bin-এ পাঠাবেন?\n{Path(path).name}",
            QMessageBox.Yes | QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        old = self.current
        self.player.stop()
        try:
            send2trash(path)
            self.files.pop(old)
            self.deleted += 1
            self.refresh()
            if self.files:
                self.play(min(old, len(self.files)-1))
            else:
                self.current = -1
                self.status.setText("সব ভিডিও শেষ!")
            self.save_session()
        except Exception as e:
            QMessageBox.critical(self, "Delete Error", str(e))

    def media_status(self, status):
        if status == QMediaPlayer.EndOfMedia:
            if self.current >= 0:
                self.reviewed.add(self.current)
                self.update_stats()
            self.next()

    def position_changed(self, position):
        if not self.seek.isSliderDown():
            self.seek.setValue(position)
        self.elapsed.setText(self.clock(position))

    def duration_changed(self, duration):
        self.seek.setRange(0, duration)
        self.total_time.setText(self.clock(duration))

    def clock(self, ms):
        seconds = max(0, ms // 1000)
        return f"{seconds//60:02d}:{seconds%60:02d}"

    def fullscreen(self):
        self.video.setFullScreen(not self.video.isFullScreen())

    def save_session(self):
        try:
            import json
            data = {"folder": self.folder, "current": self.current,
                    "deleted": self.deleted}
            (Path.home() / "VideoReviewPro_session.json").write_text(
                json.dumps(data), encoding="utf-8")
        except Exception:
            pass

    def load_session(self):
        try:
            import json
            f = Path.home() / "VideoReviewPro_session.json"
            if f.exists():
                data = json.loads(f.read_text(encoding="utf-8"))
                folder = data.get("folder", "")
                if Path(folder).is_dir():
                    self.folder = folder
                    self.files = sorted(
                        [str(p) for p in Path(folder).iterdir()
                         if p.is_file() and p.suffix.lower() in EXTENSIONS],
                        key=lambda p: Path(p).name.lower())
                    self.deleted = data.get("deleted", 0)
                    self.refresh()
                    if self.files:
                        self.play(min(max(data.get("current", 0), 0),
                                      len(self.files)-1))
        except Exception:
            pass

    def closeEvent(self, event):
        self.save_session()
        self.player.stop()
        event.accept()

app = QApplication(sys.argv)
window = VideoReview()
window.show()
sys.exit(app.exec())
