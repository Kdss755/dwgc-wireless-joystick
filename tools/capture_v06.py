import sys, time
import serial

port = sys.argv[1] if len(sys.argv) > 1 else "COM13"
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
out = r"D:\DWGC\tools\v06_capture_20261202.csv"

ser = serial.Serial(port, 115200, timeout=0.2)
time.sleep(1.2)

stats, rows = [], []
t0 = time.time()
while time.time() - t0 < secs:
    line = ser.readline().decode("utf-8", "ignore").strip()
    if not line:
        continue
    if line.startswith("#"):
        stats.append(line)
    else:
        parts = line.split(",")
        if len(parts) == 9:
            rows.append([int(p) for p in parts])
ser.close()

with open(out, "w", encoding="utf-8") as f:
    f.write("t_us,x,y,x2,y2,trig,btn,vbat,seq\n")
    for r in rows:
        f.write(",".join(str(v) for v in r) + "\n")

print(f"[port] {port} rows={len(rows)} -> {out}")
print("=== 每秒统计 ===")
for s in stats:
    print(s)

if rows:
    n = len(rows)
    dur_us = rows[-1][0] - rows[0][0]
    rate = (n - 1) / (dur_us / 1e6) if dur_us else 0
    dts = [rows[i][0] - rows[i - 1][0] for i in range(1, n)]
    dts.sort()
    print(f"\n=== 上报链路 ===")
    print(f"行数={n} 时长={dur_us/1e6:.2f}s 实际帧率={rate:.1f} 帧/s")
    print(f"帧间隔 min={dts[0]}us P50={dts[len(dts)//2]}us P95={dts[int(len(dts)*0.95)]}us max={dts[-1]}us")
    names = ["x", "y", "x2", "y2", "trig", "btn", "vbat"]
    print("\n=== 各列 (min / mean / max) ===")
    for i, nm in enumerate(names, start=1):
        vals = [r[i] for r in rows]
        print(f"{nm:>5}: {min(vals):>6} / {sum(vals)/len(vals):>9.2f} / {max(vals):>6}")
    print(f"\n首 seq={rows[0][8]} 末 seq={rows[-1][8]} 丢包(按 seq 差)={rows[-1][8]-rows[0][8]-(n-1)}")
