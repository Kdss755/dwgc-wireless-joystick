import csv, statistics
P=r"D:\DWGC\_t\udp_1m.csv"
rest=[];move=[]
with open(P,newline="") as f:
    r=csv.reader(f); next(r)
    for l in r:
        if len(l)<11: continue
        x,y,x2,y2,t=[int(v) for v in l[2:7]]
        v=float(l[8])
        (move if any([x,y,x2,y2,t]) else rest).append(v)
print("静止帧 %d 帧，vbat 中位 %.2f V，范围 %.2f..%.2f" % (len(rest), statistics.median(rest), min(rest), max(rest)))
print("有动作帧 %d 帧，vbat 中位 %.2f V，范围 %.2f..%.2f" % (len(move), statistics.median(move), min(move), max(move)))
print("差值 %.2f V" % (statistics.median(move)-statistics.median(rest)))
