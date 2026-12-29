import json, os, subprocess, sys, threading, time
import hid, webview, pystray
from PIL import Image, ImageDraw
import protocol, sensors

CFG = os.path.join(os.environ.get("APPDATA", "."), "open-cooler-monitor.json")
DEFAULTS = {"lang": "fa", "fahrenheit": False, "cycle": 5, "cpu_temp": True, "gpu_temp": True,
            "cpu_percent": True, "gpu_percent": True}
KEYS = ("cpu_temp", "cpu_load", "gpu_temp", "gpu_load")
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))

all_, auto = {}, {}
cfg = dict(DEFAULTS, sensors={})
try:
    with open(CFG, encoding="utf-8") as f: cfg.update(json.load(f))
except (OSError, ValueError): pass
state = {"values": {}, "connected": False}
stop = threading.Event()

def save():
    with open(CFG, "w", encoding="utf-8") as f: json.dump(cfg, f)

class Api:
    def get(self):
        return {"cfg": cfg, "names": sorted(all_), **state}
    def update(self, patch):
        cfg.update({k: v for k, v in patch.items() if k in DEFAULTS or k == "sensors"}); save()
    def reset(self):
        cfg.update({k: v for k, v in DEFAULTS.items() if k != "lang"}); cfg["sensors"] = dict(auto); save()
    def hide(self):
        window.hide()
    def autostart(self, on):
        cmd = f'"{sys.executable}" --tray' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}" --tray'
        args = ["/Create", "/F", "/SC", "ONLOGON", "/RL", "HIGHEST", "/TR", cmd] if on else ["/Delete", "/F"]
        return subprocess.run(["schtasks", *args, "/TN", "OpenCoolerMonitor"], capture_output=True,
                              creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0

def reader():  # first call opens the hardware; the window does not wait for it
    a = sensors.read_all()
    pick = sensors.auto_pick(a)
    all_.update(a); auto.update({k: pick[k] for k in KEYS})
    cfg["sensors"] = {k: cfg["sensors"].get(k) or auto[k] for k in KEYS}
    while True:
        v = {k: a.get(n, 0) for k, n in list(cfg["sensors"].items())}
        v["ram"] = a.get(pick["ram"], 0)
        state["values"] = v; time.sleep(1)
        a = sensors.read_all()

def worker():
    dev, start = None, time.time()
    while not stop.wait(0.2):
        pages = [(m, g) for key, m, g in (("cpu_temp", 0, 0), ("gpu_temp", 0, 1),
                 ("cpu_percent", 1, 0), ("gpu_percent", 1, 1)) if cfg[key]] or [(0, 0)]
        mode, gpu = pages[int((time.time() - start) // max(1, cfg["cycle"])) % len(pages)]
        try:
            if dev is None:
                d = hid.device(); d.open(protocol.VID, protocol.PID); dev = d
            if dev.write(protocol.build_report(state["values"], cfg["fahrenheit"], state["values"].get("ram", 0), mode, cfg["cycle"], gpu)) < 0:
                raise OSError
            state["connected"] = True
        except (OSError, ValueError):
            dev = None; state["connected"] = False
    if dev: dev.write(protocol.goodbye())

quitting = False
def on_closing():
    if not quitting: window.hide(); return False

def quit_app(icon):
    global quitting
    quitting = True; stop.set(); thread.join(2); icon.stop(); window.destroy()

window = webview.create_window("Open Cooler Monitor", os.path.join(BASE, "ui", "dist", "index.html"),
                               js_api=Api(), width=520, height=760, hidden="--tray" in sys.argv,
                               background_color="#10142a")
window.events.closing += on_closing
img = Image.new("RGBA", (64, 64)); ImageDraw.Draw(img).ellipse((8, 8, 56, 56), outline="#5ac8fa", width=9)
tray = pystray.Icon("ocm", img, "Open Cooler Monitor", pystray.Menu(
    pystray.MenuItem("Open", lambda: window.show(), default=True), pystray.MenuItem("Exit", quit_app)))
thread = threading.Thread(target=worker, daemon=True); thread.start()
threading.Thread(target=reader, daemon=True).start()
tray.run_detached()
webview.start(http_server=True)
