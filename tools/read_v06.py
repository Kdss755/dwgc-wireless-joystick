import sys, time
import serial

port = sys.argv[1] if len(sys.argv) > 1 else "COM13"
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0

ser = serial.Serial(port, 115200, timeout=0.2)
time.sleep(1.0)

t0 = time.time()
n = 0
stat_lines = []
csv_lines = []
while time.time() - t0 < secs:
    line = ser.readline().decode("utf-8", "ignore").strip()
    if not line:
        continue
    n += 1
    if line.startswith("#"):
        stat_lines.append(line)
    else:
        csv_lines.append(line)
ser.close()

print(f"[port] {port}  lines={n}")
print("=== 状态行 (每秒统计) ===")
for s in stat_lines:
    print(s)
print(f"=== CSV 行数 = {len(csv_lines)}，首 3 行 / 末 3 行 ===")
for s in csv_lines[:3]:
    print(s)
print("...")
for s in csv_lines[-3:]:
    print(s)
