import datetime as dt, protocol as p
r = p.build_report({"cpu_temp": 46.5, "cpu_power": 125.25, "cpu_clock": 4250, "fan_rpm": 1530},
                   now=dt.datetime(2026, 12, 30, 1, 2, 3))
d = r[4:]
assert len(r) == 65 and r[:4] == bytes([0, 0, 1, 2])
assert (d[0], d[1], d[4], d[5], d[31], d[6], d[7], d[18], d[19]) == (46, 50, 25, 25, 1, 42, 50, 15, 30)
assert list(d[22:30]) == [20, 26, 12, 30, 1, 2, 3, 3]
assert len(p.goodbye()) == 65
print("OK")
