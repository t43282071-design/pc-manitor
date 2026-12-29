import json, os, subprocess, sys, time
import hid
from PySide6.QtCore import Qt, QTimer, QLockFile, QDir
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import *
import protocol, sensors

CFG = os.path.join(os.environ.get("APPDATA", "."), "open-cooler-monitor.json")
cfg = {"fahrenheit": False, "cycle": 5, "cpu_temp": True, "gpu_temp": True, "cpu_percent": True, "gpu_percent": True,
       "refresh_ms": 1000, "accent": "#5ac8fa", "opacity": 190, "sensors": {}}
try:
    with open(CFG, encoding="utf-8") as f: cfg.update(json.load(f))
except (OSError, ValueError): pass

def save():
    with open(CFG, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=2)

def put(key, value, where=cfg):
    where[key] = value; save()

def style():
    return f"""* {{ color: white; font: 10pt 'Segoe UI Variable','Segoe UI'; }}
QFrame#glass {{ background: rgba(255,255,255,22); border: 1px solid rgba(255,255,255,60); border-radius: 22px; }}
QLabel#big {{ font-size: 34pt; font-weight: 300; }}
QComboBox, QSpinBox, QPushButton {{ background: rgba(255,255,255,28); border: 1px solid rgba(255,255,255,55);
  border-radius: 11px; padding: 6px 10px; }}
QComboBox:focus, QSpinBox:focus, QPushButton:hover, QPushButton:focus {{ border-color: {cfg['accent']}; }}
QComboBox QAbstractItemView, QMenu {{ background: #1d2a44; selection-background-color: {cfg['accent']}; }}
QCheckBox::indicator {{ width: 34px; height: 18px; border-radius: 9px; background: rgba(255,255,255,50); }}
QCheckBox::indicator:checked {{ background: {cfg['accent']}; }}"""

def glass():
    f = QFrame(); f.setObjectName("glass"); return f

class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Open Cooler Monitor"); self.resize(560, 640)
        self.setWindowFlags(Qt.FramelessWindowHint); self.setAttribute(Qt.WA_TranslucentBackground)
        self.dev, self.start, self.drag = None, time.time(), None
        all_ = sensors.read_all()
        for k, v in sensors.auto_pick(all_).items(): cfg["sensors"].setdefault(k, v)
        root = QVBoxLayout(self); root.setContentsMargins(20, 14, 20, 20); root.setSpacing(12)
        top = QHBoxLayout(); top.addWidget(QLabel("Open Cooler Monitor")); top.addStretch()
        hide = QPushButton("✕"); hide.clicked.connect(self.hide); top.addWidget(hide); root.addLayout(top)
        cards = QHBoxLayout(); self.big = {}
        for k in ("CPU", "GPU"):
            c = glass(); l = QVBoxLayout(c); l.addWidget(QLabel(k))
            self.big[k] = QLabel("--°"); self.big[k].setObjectName("big"); l.addWidget(self.big[k]); cards.addWidget(c)
        root.addLayout(cards)
        tabs = glass(); form = QFormLayout(tabs); form.setContentsMargins(16, 16, 16, 16)
        for key, cur in cfg["sensors"].items():
            b = QComboBox(); b.addItems([""] + sorted(all_)); b.setCurrentText(cur); b.setMinimumContentsLength(24)
            b.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            b.currentTextChanged.connect(lambda v, k=key: put(k, v, cfg["sensors"])); form.addRow(key, b)
        for key, lo, hi in (("cycle", 1, 60), ("refresh_ms", 200, 5000), ("opacity", 80, 255)):
            s = QSpinBox(); s.setRange(lo, hi); s.setValue(cfg[key])
            s.valueChanged.connect(lambda v, k=key: (put(k, v), self.update())); form.addRow(key, s)
        for key in ("fahrenheit", "cpu_temp", "gpu_temp", "cpu_percent", "gpu_percent"):
            c = QCheckBox(); c.setChecked(cfg[key]); c.toggled.connect(lambda v, k=key: put(k, v)); form.addRow(key, c)
        root.addWidget(tabs)
        row = QHBoxLayout()
        for text, fn in (("Accent color", self.color), ("Enable autostart", lambda: self.autostart(True)),
                         ("Disable autostart", lambda: self.autostart(False))):
            b = QPushButton(text); b.clicked.connect(fn); row.addWidget(b)
        root.addLayout(row); self.status = QLabel(); root.addWidget(self.status)

        pm = QPixmap(64, 64); pm.fill(Qt.transparent); p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(cfg["accent"]), 9)); p.drawEllipse(9, 9, 46, 46); p.end()
        self.tray = QSystemTrayIcon(QIcon(pm), self); menu = QMenu()
        menu.addAction("Open", self.open_window); menu.addAction("Exit", self.quit)
        self.tray.setContextMenu(menu); self.menu = menu
        self.tray.activated.connect(lambda r: r == QSystemTrayIcon.Trigger and self.open_window())
        self.tray.show()
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(cfg["refresh_ms"])

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(0.5, 0.5, self.width() - 1, self.height() - 1, 30, 30)
        g = QLinearGradient(0, 0, self.width(), self.height())
        for pos, col in ((0, "#243b6b"), (0.55, "#1b1f3a"), (1, cfg["accent"])):
            c = QColor(col); c.setAlpha(cfg["opacity"]); g.setColorAt(pos, c)
        p.fillPath(path, g); p.setPen(QPen(QColor(255, 255, 255, 90), 1)); p.drawPath(path)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.windowHandle().startSystemMove()

    def open_window(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def color(self):
        c = QColorDialog.getColor(QColor(cfg["accent"]))
        if c.isValid(): put("accent", c.name()); QApplication.instance().setStyleSheet(style()); self.update()

    def autostart(self, on):
        if getattr(sys, "frozen", False): cmd = f'"{sys.executable}" --tray'
        else: cmd = f'"{sys.executable.replace("python.exe", "pythonw.exe")}" "{os.path.abspath(__file__)}" --tray'
        args = ["/Create", "/F", "/SC", "ONLOGON", "/RL", "HIGHEST", "/TR", cmd] if on else ["/Delete", "/F"]
        r = subprocess.run(["schtasks", *args, "/TN", "OpenCoolerMonitor"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        self.status.setText("Done" if r.returncode == 0 else "Failed: run as administrator")

    def tick(self):
        self.timer.setInterval(cfg["refresh_ms"])
        a = sensors.read_all()
        s = {k: a.get(n, 0) for k, n in cfg["sensors"].items()}
        for k in ("CPU", "GPU"):
            t = s.get(k.lower() + "_temp", 0)
            self.big[k].setText(f"{t * 9 / 5 + 32:.0f}°F" if cfg["fahrenheit"] else f"{t:.0f}°C")
        try:
            if self.dev is None:
                d = hid.device(); d.open(protocol.VID, protocol.PID); self.dev = d
            # (config key, show_mode: 0 temperature / 1 utilization, device: 0 CPU / 1 GPU)
            pages = [(m, g) for key, m, g in (("cpu_temp", 0, 0), ("gpu_temp", 0, 1),
                     ("cpu_percent", 1, 0), ("gpu_percent", 1, 1)) if cfg[key]] or [(0, 0)]
            mode, gpu = pages[int((time.time() - self.start) // cfg["cycle"]) % len(pages)]
            if self.dev.write(protocol.build_report(s, cfg["fahrenheit"], s.get("ram", 0), mode, cfg["cycle"], gpu)) < 0:
                raise OSError("write failed")
            self.status.setText("Display connected")
        except (OSError, ValueError):
            self.dev = None; self.status.setText("Display not found. Check the USB cable.")

    def quit(self):
        try:
            if self.dev: self.dev.write(protocol.goodbye())
        except (OSError, ValueError): pass
        self.tray.hide(); QApplication.quit()

app = QApplication(sys.argv); app.setQuitOnLastWindowClosed(False)
lock = QLockFile(QDir.temp().filePath("open-cooler-monitor.lock"))
if not lock.tryLock(100): sys.exit(0)
app.setStyleSheet(style()); w = Main()
if "--tray" not in sys.argv: w.show()
sys.exit(app.exec())
