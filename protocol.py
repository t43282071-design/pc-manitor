"""USB HID protocol (VID 0x5131, PID 0x2007), reverse engineered for interoperability."""
import datetime as dt
VID, PID = 0x5131, 0x2007

def _split(v):   # integer part, hundredths
    v = max(0.0, float(v)); n = int(v); return n & 255, int(round((v - n) * 100)) % 100

def build_report(s, fahrenheit=False, ram=0, show_mode=0, cycle=5, select=0, now=None, report_id=0):
    now = now or dt.datetime.now()
    d = [0] * 36
    temp = lambda c: _split(c * 9 / 5 + 32 if fahrenheit else c)
    for base, p, hi in ((0, "cpu", 31), (10, "gpu", 32)):
        d[base:base+2] = temp(s.get(p + "_temp", 0))
        d[base+2] = int(fahrenheit)
        d[base+3] = int(s.get(p + "_load", 0)) & 255
        w = s.get(p + "_power", 0); n, frac = int(w), _split(w)[1]
        d[base+4], d[base+5], d[hi] = n % 100, frac, (n // 100) & 255
        f = int(s.get(p + "_clock", 0))
        d[base+6], d[base+7] = (f // 100) & 255, f % 100
    d[8:10] = _split(s.get("cpu_volt", 0))
    rpm = int(s.get("fan_rpm", 0)); d[18], d[19] = (rpm // 100) & 255, rpm % 100
    d[20:22] = _split(s.get("aux", 0))
    d[22:30] = [now.year // 100, now.year % 100, now.month, now.day, now.hour,
                now.minute, now.second, now.isoweekday() % 7]
    d[30], d[33], d[34], d[35] = int(ram) & 255, show_mode, cycle & 255, select
    data = [0, 1, 2] + d
    return bytes([report_id] + data + [0] * (64 - len(data)))

def goodbye(report_id=0):
    return bytes([report_id, 0, 15] + [0] * 62)
