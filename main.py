import logging, os, sys
from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSettings
from PySide6.QtGui import QColor
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import *
from dp import core, ai

class Worker(QThread):
    status, done, failed = Signal(str), Signal(list), Signal(str)
    def __init__(self, video, token):
        super().__init__(); self.args = (video, token)
    def run(self):
        try: self.done.emit(ai.diarize(*self.args, self.status.emit))
        except Exception as e:
            logging.exception("diarize"); self.failed.emit(str(e))

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Dialogue Processor"); self.resize(1100, 750)
        self.video = self.srt = self.project = ""; self.cues = []; self.turns = []; self.male = ""; self.stop = None; self.worker = None
        root = QWidget(); self.setCentralWidget(root); box = QVBoxLayout(root)
        def bar(*items):
            h = QHBoxLayout()
            for it in items:
                if isinstance(it, tuple):
                    b = QPushButton(it[0]); b.clicked.connect(lambda _=False, f=it[1]: self.safe(f)); h.addWidget(b)
                else: h.addWidget(it)
            box.addLayout(h)
        bar(("Chọn video", self.pick_video), ("Chọn SRT", self.pick_srt), ("Mở dự án", self.open_project), ("Phân tích giọng nói", self.analyze), ("Xuất kết quả", self.export))
        self.info = QLabel("Chọn video và file SRT tiếng Trung."); box.addWidget(self.info)
        screen = QVideoWidget(); screen.setMinimumHeight(220); box.addWidget(screen)
        self.player = QMediaPlayer(); self.out = QAudioOutput(); self.player.setAudioOutput(self.out); self.player.setVideoOutput(screen)
        self.player.positionChanged.connect(self.tick); self.player.durationChanged.connect(lambda _: self.summary())
        self.offset = QSpinBox(); self.offset.setRange(-10000, 10000); self.offset.setSingleStep(100); self.offset.setPrefix("Lệch âm thanh (ms): ")
        self.offset.valueChanged.connect(lambda _: self.reassign())
        bar(("Nghe giọng 1", lambda: self.sample(0)), ("Nghe giọng 2", lambda: self.sample(1)), ("Giọng 1 là NAM", lambda: self.confirm(0)), ("Giọng 2 là NAM", lambda: self.confirm(1)), self.offset, ("Phát / dừng", self.toggle))
        self.search = QLineEdit(); self.search.setPlaceholderText("Tìm nội dung…"); self.filter = QComboBox(); self.filter.addItems(["Tất cả", "A", "B", "UNKNOWN"])
        self.search.textChanged.connect(self.apply_filter); self.filter.currentTextChanged.connect(self.apply_filter)
        bar(self.search, self.filter, ("Gán A (nam)", lambda: self.mark("A")), ("Gán B (nữ)", lambda: self.mark("B")), ("Gán UNKNOWN", lambda: self.mark("UNKNOWN")))
        self.table = QTableWidget(0, 5); self.table.setHorizontalHeaderLabels(["Bắt đầu", "Kết thúc", "Người nói", "Tin cậy", "Nội dung"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setEditTriggers(QAbstractItemView.EditKeyPressed)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.cellDoubleClicked.connect(lambda r, _: self.play(self.cues[r])); self.table.itemChanged.connect(self.edited)
        box.addWidget(self.table, 1); box.addWidget(QLabel("Nhấp đúp để nghe. Nhấn F2 để sửa thời gian hoặc nội dung. Ô vàng: cần kiểm tra."))
    def safe(self, f):
        try: f()
        except Exception as e:
            logging.exception("ui"); QMessageBox.warning(self, "Lỗi", str(e))
    def pick_video(self):
        p, _ = QFileDialog.getOpenFileName(self, "Video", "", "Video (*.mp4 *.mov *.mkv)")
        if p:
            self.video = p; self.turns = []; self.male = ""; self.player.setSource(QUrl.fromLocalFile(p)); self.summary()
    def pick_srt(self):
        p, _ = QFileDialog.getOpenFileName(self, "Phụ đề", "", "SRT (*.srt)")
        if p:
            cues = core.read_srt(p)
            q, _ = QFileDialog.getSaveFileName(self, "Lưu dự án tại", p[:-4] + "_PROJECT.json", "JSON (*.json)")
            if q:
                self.srt, self.cues, self.project = p, cues, q; self.reassign(); self.summary()
    def open_project(self):
        p, _ = QFileDialog.getOpenFileName(self, "Dự án", "", "JSON (*.json)")
        if not p: return
        d, cues = core.load(p)
        self.project, self.cues, self.video, self.srt, self.male = p, cues, d["video"], d["srt"], d["male"]
        self.turns = [tuple(t) for t in d["turns"]]
        self.offset.blockSignals(True); self.offset.setValue(d["offset"]); self.offset.blockSignals(False)
        self.player.setSource(QUrl.fromLocalFile(self.video)); self.refresh(); self.summary()
        if not os.path.exists(self.video): raise FileNotFoundError("Không tìm thấy video, hãy chọn lại video.")
    def autosave(self):
        if self.project:
            core.save(self.project, dict(video=self.video, srt=self.srt, male=self.male, turns=self.turns, offset=self.offset.value()), self.cues)
    def summary(self):
        self.info.setText(f"Video: {os.path.basename(self.video) or '(chưa có)'} ({core.stamp(max(self.player.duration(), 0))}) | SRT: {os.path.basename(self.srt) or '(chưa có)'} | {len(self.cues)} câu")
    def analyze(self):
        if not (self.video and self.cues): raise ValueError("Hãy chọn video và SRT trước.")
        if self.worker and self.worker.isRunning(): raise ValueError("Đang phân tích, vui lòng đợi.")
        st = QSettings("DialogueProcessor", "App"); token = st.value("token", "")
        if not token:
            token, ok = QInputDialog.getText(self, "Token Hugging Face", "Dán token (chỉ hỏi lần đầu):", QLineEdit.Password)
            if not ok or not token: return
        self.worker = w = Worker(self.video, token.strip()); source = self.video
        wait = QProgressDialog("Đang chuẩn bị…", None, 0, 0, self); wait.setWindowModality(Qt.WindowModal); wait.show()
        def done(turns):
            wait.close(); st.setValue("token", token.strip())
            if source != self.video: return
            self.turns, self.male = turns, ""; self.autosave()
            QMessageBox.information(self, "Xong", "Hãy nghe hai giọng rồi chọn giọng nào là NAM.")
        def failed(msg):
            wait.close(); st.remove("token"); QMessageBox.warning(self, "Lỗi phân tích", msg)
        w.status.connect(wait.setLabelText); w.done.connect(done); w.failed.connect(failed); w.start()
    def labels(self):
        found = sorted({t[2] for t in self.turns})
        if len(found) < 2: raise ValueError("Chưa nhận được đủ hai giọng. Hãy phân tích trước.")
        return found
    def sample(self, i):
        who = self.labels()[i]
        s, e, _ = max((t for t in self.turns if t[2] == who), key=lambda t: t[1] - t[0])
        self.segment(s, min(e, s + 6000))
    def confirm(self, i):
        self.male = self.labels()[i]; self.reassign()
    def reassign(self):
        if self.male: core.assign(self.cues, self.turns, self.male, self.offset.value())
        self.refresh(); self.autosave()
    def refresh(self):
        t = self.table; t.blockSignals(True); t.setRowCount(len(self.cues))
        for r, c in enumerate(self.cues):
            low = not c.manual and (c.speaker == "UNKNOWN" or c.conf < 0.6)
            tint = QColor("#ffe58a" if low else {"A": "#cfe4ff", "B": "#ffd6e8"}.get(c.speaker, "#ffffff"))
            for k, v in enumerate([core.stamp(c.start), core.stamp(c.end), c.speaker, "sửa tay" if c.manual else str(c.conf), c.text]):
                it = QTableWidgetItem(v); it.setBackground(tint); it.setForeground(QColor("black"))
                if k in (2, 3): it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                t.setItem(r, k, it)
        t.blockSignals(False); self.apply_filter()
    def apply_filter(self, *_):
        q, f = self.search.text(), self.filter.currentText()
        for r, c in enumerate(self.cues):
            self.table.setRowHidden(r, q not in c.text or f not in ("Tất cả", c.speaker))
    def mark(self, who):
        for i in self.table.selectionModel().selectedRows():
            if not self.table.isRowHidden(i.row()):
                c = self.cues[i.row()]; c.speaker, c.manual = who, True
        self.refresh(); self.autosave()
    def edited(self, it):
        c = self.cues[it.row()]
        try:
            if it.column() == 4: c.text = it.text()
            else: setattr(c, "start" if it.column() == 0 else "end", core.to_ms(it.text()))
            self.autosave()
        except ValueError as e: QMessageBox.warning(self, "Lỗi", str(e))
        self.cues.sort(key=lambda x: x.start); self.refresh()
    def segment(self, a, b):
        self.stop = b; self.player.setPosition(max(a, 0)); self.player.play()
    def play(self, c):
        self.segment(c.start + self.offset.value() - 500, c.end + self.offset.value() + 500)
    def tick(self, pos):
        if self.stop and pos >= self.stop: self.stop = None; self.player.pause()
    def toggle(self):
        self.stop = None
        self.player.pause() if self.player.playbackState() == QMediaPlayer.PlayingState else self.player.play()
    def export(self):
        if not self.cues: raise ValueError("Chưa có phụ đề.")
        bad = core.problems(self.cues)
        if bad and QMessageBox.question(self, "Dữ liệu chưa hợp lệ", "\n".join(bad[:10]) + f"\n\nTổng {len(bad)} vấn đề. Vẫn xuất?") != QMessageBox.Yes: return
        d = QFileDialog.getExistingDirectory(self, "Thư mục xuất")
        if d:
            core.export(self.cues, d)
            core.save(os.path.join(d, "03_PROJECT.json"), dict(video=self.video, srt=self.srt, male=self.male, turns=self.turns, offset=self.offset.value()), self.cues)
            QMessageBox.information(self, "Xong", "Đã xuất 3 file.")

if __name__ == "__main__":
    folder = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "DialogueProcessor")
    os.makedirs(folder, exist_ok=True)
    logging.basicConfig(filename=os.path.join(folder, "app.log"), level=logging.INFO, encoding="utf-8")
    if sys.stderr is None: sys.stdout = sys.stderr = open(os.path.join(folder, "console.log"), "w", encoding="utf-8")
    app = QApplication(sys.argv); w = Main(); w.show(); sys.exit(app.exec())
