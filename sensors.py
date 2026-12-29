"""Reads sensors with LibreHardwareMonitorLib.dll (place it next to this file)."""
import os, sys, clr
sys.path.append(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))))
clr.AddReference("LibreHardwareMonitorLib")
from LibreHardwareMonitor.Hardware import Computer

pc = Computer(); pc.IsCpuEnabled = pc.IsGpuEnabled = pc.IsMotherboardEnabled = pc.IsMemoryEnabled = True
opened = False

def read_all():
    global opened
    if not opened: pc.Open(); opened = True  # slow, so done in the reader thread
    out = {}
    def walk(h):
        h.Update()
        for x in h.Sensors:
            if x.Value is not None:
                out[f"{h.HardwareType}|{h.Name}|{x.SensorType}|{x.Name}"] = float(x.Value)
        for sub in h.SubHardware: walk(sub)
    for h in pc.Hardware: walk(h)
    return out

def auto_pick(all_):
    rules = {"cpu_temp": ("Cpu", "Temperature"), "cpu_load": ("Cpu", "Load"), "cpu_power": ("Cpu", "Power"),
             "cpu_clock": ("Cpu", "Clock"), "cpu_volt": ("Cpu", "Voltage"), "gpu_temp": ("Gpu", "Temperature"),
             "gpu_load": ("Gpu", "Load"), "gpu_power": ("Gpu", "Power"), "gpu_clock": ("Gpu", "Clock"),
             "fan_rpm": ("", "Fan"), "aux": ("Cpu", "Clock"), "ram": ("Memory", "Load")}
    pick = {}
    for key, (hw, kind) in rules.items():
        found = [k for k in all_ if hw in k.split("|")[0] and k.split("|")[2] == kind]
        found.sort(key=lambda k: not any(n in k for n in ("Package", "Total", "GPU Core")))
        pick[key] = found[0] if found else ""
    return pick
