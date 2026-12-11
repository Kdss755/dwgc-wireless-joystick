import csv
P=r"D:\DWGC\_t\udp_1m.csv"
first=last=None; n=0; nz=0; mx=0
with open(P,newline="") as f:
    r=csv.reader(f); next(r)
    for l in r:
        if len(l)<11: continue
        n+=1
        seq=int(l[1])
        if first is None: first=seq
        last=seq
        x,y,x2,y2,t=[int(v) for v in l[2:7]]
        if any([x,y,x2,y2,t]): nz+=1
        mx=max(mx,abs(x),abs(y),abs(x2),abs(y2))
sent=(last-first)%65536+1
print("seq 首=%d 末=%d  设备实际发出 %d 帧  主机收到 %d 帧" % (first,last,sent,n))
print("设备侧发送速率 %.2f 帧/s；主机到达 %.2f 帧/s" % (sent/69.79, n/69.79))
print("有输入动作的帧 %d (%.0f%%)，最大轴值 %d" % (nz, 100.0*nz/n, mx))
