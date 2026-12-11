import csv
z=0; n=0
mx=0
with open(r"D:\DWGC\_t\udp_1m.csv", newline="") as f:
    r=csv.reader(f); next(r)
    for line in r:
        if len(line)<11: continue
        n+=1
        x,y,x2,y2,t=[int(v) for v in line[2:7]]
        if x==0 and y==0 and x2==0 and y2==0 and t==0: z+=1
        mx=max(mx, abs(x),abs(y),abs(x2),abs(y2),abs(t))
print("帧数 %d, 五轴全 0 的帧 %d (%.1f%%), 最大绝对值 %d" % (n, z, 100.0*z/max(n,1), mx))
