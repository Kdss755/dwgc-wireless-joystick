"""M8 step-response capture: send 'x', read STEP lines at 200 Hz, save raw."""
import sys, time, datetime
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM14"
OUT = sys.argv[2] if len(sys.argv) > 2 else r"D:\DWGC\_t\w0_m8_step.csv"

ser = serial.Serial(PORT, 115200, timeout=0.3)
time.sleep(2.5)                       # 等板子重启后的横幅打完
ser.reset_input_buffer()

ser.write(b"x")
t_start = time.time()
lines = []
banner = []
while time.time() - t_start < 16.0:
    try:
        ln = ser.readline().decode("utf-8", "ignore").strip()
    except serial.SerialException:
        break
    if not ln:
        continue
    if ln.startswith("STEP,"):
        lines.append(ln)
    else:
        banner.append(ln)
    if ln.startswith("# step test end"):
        break
ser.close()

with open(OUT, "w", encoding="utf-8") as f:
    f.write("el_us,raw_mv,filt_mv\n")
    for ln in lines:
        p = ln.split(",")
        if len(p) == 4:
            f.write("%s,%s,%s\n" % (p[1], p[2], p[3]))

print("STEP 行数 =", len(lines))
print("其他行:")
for b in banner[:8]:
    print("  ", b)
print("输出:", OUT)
