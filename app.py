import json, os, subprocess, sys, threading, time
import hid
from PySide6.QtCore import Qt, QTimer, QLockFile, QDir
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import *
import protocol, sensors

CFG = os.path.join(os.environ.get("APPDATA", "."), "open-cooler-monitor.json")
SEND_MS = 200  # same rate as the original software
DEFAULTS = {"fahrenheit": False, "cycle": 5, "cpu_temp": True, "gpu_temp": True,
            "cpu_percent": True, "gpu_percent": True}
SENSORS = {"cpu_temp": "دمای CPU", "cpu_load": "درصد CPU", "gpu_temp": "دمای GPU", "gpu_load": "درصد GPU"}
PAGES = {"cpu_temp": "دمای CPU", "gpu_temp": "دمای GPU", "cpu_percent": "درصد CPU", "gpu_percent": "درصد GPU"}
def preset(*on, cycle=5):
    return {**{k: k in on for k in PAGES}, "cycle": cycle}
PRESETS = {"همه": preset(*PAGES), "فقط دما": preset("cpu_temp", "gpu_temp"),
           "فقط درصد": preset("cpu_percent", "gpu_percent"), "فقط CPU": preset("cpu_temp", "cpu_percent"),
           "فقط GPU": preset("gpu_temp", "gpu_percent"), "گیمینگ": preset("cpu_temp", "gpu_temp", cycle=3)}
ACCENT = "#5ac8fa"
cfg = dict(DEFAULTS, sensors={})
try:
    with open(CFG, encoding="utf-8") as f: cfg.update(json.load(f))
except (OSError, ValueError): pass

def save():
    with open(CFG, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=2)

def put(key, value, where=cfg):
    where[key] = value; save()

def reader(ram_key, publish):  # slow sensor reads never delay the display
    while True:
        a = sensors.read_all()
        v = {k: a.get(n, 0) for k, n in list(cfg["sensors"].items())}
        v["ram"] = a.get(ram_key, 0)
        publish(v); time.sleep(1)

def style():
    return f"""* {{ color: white; font: 10pt 'Segoe UI Variable','Segoe UI'; }}
QFrame#glass {{ background: rgba(255,255,255,22); border: 1px solid rgba(255,255,255,60); border-radius: 22px; }}
QLabel#big {{ font-size: 34pt; font-weight: 300; }}
QComboBox, QSpinBox, QPushButton {{ background: rgba(255,255,255,28); border: 1px solid rgba(255,255,255,55);
  border-radius: 11px; padding: 6px 10px; }}
QComboBox:focus, QSpinBox:focus, QPushButton:hover, QPushButton:focus {{ border-color: {ACCENT}; }}
QComboBox QAbstractItemView, QMenu {{ background: #1d2a44; selection-background-color: {ACCENT}; }}
QCheckBox::indicator {{ width: 34px; height: 18px; border-radius: 9px; background: rgba(255,255,255,50); }}
QCheckBox::indicator:checked {{ background: {ACCENT}; }}"""

def glass():
    f = QFrame(); f.setObjectName("glass"); return f

class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Open Cooler Monitor"); self.resize(560, 720)
        self.setWindowFlags(Qt.FramelessWindowHint); self.setAttribute(Qt.WA_TranslucentBackground)
        self.dev, self.start, self.values = None, time.time(), {}
        all_ = sensors.read_all()
        self.auto = {k: v for k, v in sensors.auto_pick(all_).items() if k in SENSORS}
        cfg["sensors"] = {k: cfg["sensors"].get(k) or self.auto[k] for k in SENSORS}
        root = QVBoxLayout(self); root.setContentsMargins(20, 14, 20, 20); root.setSpacing(12)
        top = QHBoxLayout(); top.addWidget(QLabel("Open Cooler Monitor")); top.addStretch()
        hide = QPushButton("✕"); hide.clicked.connect(self.hide); top.addWidget(hide); root.addLayout(top)
        cards = QHBoxLayout(); self.big = {}
        for k in ("CPU", "GPU"):
            c = glass(); l = QVBoxLayout(c); l.addWidget(QLabel(k))
            self.big[k] = QLabel("--°"); self.big[k].setObjectName("big"); l.addWidget(self.big[k]); cards.addWidget(c)
        root.addLayout(cards)
        pre = QGridLayout()
        for i, name in enumerate(PRESETS):
            b = QPushButton(name); b.clicked.connect(lambda _, n=name: self.apply(PRESETS[n])); pre.addWidget(b, i // 3, i % 3)
        root.addLayout(pre)
        panel = glass(); form = QFormLayout(panel); form.setContentsMargins(16, 16, 16, 16)
        self.checks, self.combos = {}, {}
        for key, label in {**PAGES, "fahrenheit": "فارنهایت"}.items():
            c = QCheckBox(); c.setChecked(cfg[key]); c.toggled.connect(lambda v, k=key: put(k, v))
            self.checks[key] = c; form.addRow(label, c)
        self.cycle = QSpinBox(); self.cycle.setRange(1, 60); self.cycle.setValue(cfg["cycle"])
        self.cycle.valueChanged.connect(lambda v: put("cycle", v)); form.addRow("زمان هر صفحه (ثانیه)", self.cycle)
        for key, label in SENSORS.items():
            b = QComboBox(); b.addItems([""] + sorted(all_)); b.setCurrentText(cfg["sensors"][key])
            b.setMinimumContentsLength(24); b.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            b.currentTextChanged.connect(lambda v, k=key: put(k, v, cfg["sensors"]))
            self.combos[key] = b; form.addRow("سنسور " + label, b)
        root.addWidget(panel)
        row = QHBoxLayout()
        for text, fn in (("بازنشانی", self.reset), ("اجرا با ویندوز", lambda: self.autostart(True)),
                         ("لغو اجرای خودکار", lambda: self.autostart(False))):
            b = QPushButton(text); b.clicked.connect(fn); row.addWidget(b)
        root.addLayout(row); self.status = QLabel(); root.addWidget(self.status)

        ram = sensors.auto_pick(all_)["ram"]
        threading.Thread(target=reader, args=(ram, lambda v: setattr(self, "values", v)), daemon=True).start()
        pm = QPixmap(64, 64); pm.fill(Qt.transparent); p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(ACCENT), 9)); p.drawEllipse(9, 9, 46, 46); p.end()
        self.tray = QSystemTrayIcon(QIcon(pm), self); menu = QMenu()
        menu.addAction("Open", self.open_window); menu.addAction("Exit", self.quit)
        self.tray.setContextMenu(menu); self.menu = menu
        self.tray.activated.connect(lambda r: r == QSystemTrayIcon.Trigger and self.open_window())
        self.tray.show()
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(SEND_MS)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(0.5, 0.5, self.width() - 1, self.height() - 1, 30, 30)
        g = QLinearGradient(0, 0, self.width(), self.height())
        for pos, col in ((0, "#243b6b"), (0.55, "#1b1f3a"), (1, ACCENT)):
            c = QColor(col); c.setAlpha(200); g.setColorAt(pos, c)
        p.fillPath(path, g); p.setPen(QPen(QColor(255, 255, 255, 90), 1)); p.drawPath(path)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.windowHandle().startSystemMove()

    def open_window(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def apply(self, values):
        for k, v in values.items():
            (self.cycle.setValue(v) if k == "cycle" else self.checks[k].setChecked(v))

    def reset(self):
        self.apply(DEFAULTS)
        for k, b in self.combos.items(): b.setCurrentText(self.auto[k])

    def autostart(self, on):
        if getattr(sys, "frozen", False): cmd = f'"{sys.executable}" --tray'
        else: cmd = f'"{sys.executable.replace("python.exe", "pythonw.exe")}" "{os.path.abspath(__file__)}" --tray'
        args = ["/Create", "/F", "/SC", "ONLOGON", "/RL", "HIGHEST", "/TR", cmd] if on else ["/Delete", "/F"]
        r = subprocess.run(["schtasks", *args, "/TN", "OpenCoolerMonitor"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        self.status.setText("Done" if r.returncode == 0 else "Failed: run as administrator")

    def tick(self):
        s = self.values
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
