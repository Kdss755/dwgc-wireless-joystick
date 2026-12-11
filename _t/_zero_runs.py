import csv, statistics
P=r"D:\DWGC\_t\udp_1m.csv"
rows=[]
with open(P,newline="") as f:
    r=csv.reader(f); next(r)
    for l in r:
        if len(l)<11: continue
        rows.append((float(l[0]),int(l[1]),int(l[2]),int(l[3]),int(l[4]),int(l[5]),int(l[6]),float(l[9]),float(l[10])))
n=len(rows); m0=rows[0][8]
def zero(i):
    return rows[i][2]==0 and rows[i][3]==0 and rows[i][4]==0 and rows[i][5]==0 and rows[i][6]==0
# 零值连续段
runs=[]; i=0
while i<n:
    if zero(i):
        j=i
        while j<n and zero(j): j+=1
        runs.append(((rows[j-1][8]-rows[i][8])/1000.0, j-i, (rows[i][8]-m0)/1000.0))
        i=j
    else: i+=1
print("全零段数 %d，总时长 %.1f s" % (len(runs), sum(r[0] for r in runs)))
qs=sorted(r[0]*1000 for r in runs)
print("零段时长：中位 %.0f ms  p90 %.0f ms  最长 %.0f ms" % (statistics.median(qs), qs[int(.9*(len(qs)-1))], qs[-1]))
print("零段 >300ms 的段数 %d（占零段 %.0f%%）" % (sum(1 for q in qs if q>300), 100.0*sum(1 for q in qs if q>300)/len(qs)))
print("零段时长分布：")
for lo,hi in [(0,50),(50,150),(150,300),(300,600),(600,1200),(1200,1e9)]:
    c=sum(1 for q in qs if lo<=q<hi); print("  %5d-%5d ms : %4d" % (lo, hi if hi<1e9 else 99999, c))
print("\n最长的 5 个零段：")
for d,cnt,t in sorted(runs, key=lambda x:-x[0])[:5]:
    print("  t+%6.2f s 起，持续 %6.0f ms，%4d 帧" % (t, d*1000, cnt))
# 零段开始前的那一帧 gap
gaps=[]
for d,cnt,t in runs:
    pass
idx=[i for i in range(n) if zero(i)]
# 统计“零段第一帧”之前的间隔
firsts=[]
prev=None
for i in range(n):
    if zero(i) and (i==0 or not zero(i-1)):
        firsts.append((rows[i][8]-rows[i-1][8])*1000 if i>0 else 0)
print("\n零段起始帧之前的到达间隔：中位 %.0f ms  p90 %.0f ms" % (statistics.median(firsts), sorted(firsts)[int(.9*(len(firsts)-1))]))
