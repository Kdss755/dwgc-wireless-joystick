import re
lines=[l for l in open(r"D:\DWGC\_t\serial_1m.log",encoding="utf-8",errors="ignore").read().splitlines() if l.startswith("# hz=")]
ack=[];link=[]
for l in lines:
    m=re.search(r"link=(\d) ack=(\d+)",l); ack.append(int(m.group(2))); link.append(int(m.group(1)))
d=[ack[i]-ack[i-1] for i in range(1,len(ack))]
print("每秒 ack 增量：最小 %d 最大 %d 中位 %d 平均 %.1f" % (min(d),max(d),sorted(d)[len(d)//2],sum(d)/len(d)))
print("增量为 0 的秒数 %d / %d" % (sum(1 for x in d if x==0), len(d)))
print("\n增量分布：")
for lo,hi,lab in [(0,0,"0"),(1,5,"1-5"),(6,9,"6-9"),(10,12,"10-12"),(13,20,"13-20"),(21,999,">20")]:
    print("  %-6s : %3d 秒" % (lab, sum(1 for x in d if lo<=x<=hi)))
print("\nlink=0 的那些秒，ack 增量是多少：")
z=[d[i] for i in range(len(d)) if link[i+1]==0]
print("  样本 %d，其中增量为 0 的 %d (%.0f%%)，增量中位 %d" % (len(z), sum(1 for x in z if x==0), 100.0*sum(1 for x in z if x==0)/max(len(z),1), sorted(z)[len(z)//2] if z else 0))
o=[d[i] for i in range(len(d)) if link[i+1]==1]
print("link=1 的秒：样本 %d，增量中位 %d" % (len(o), sorted(o)[len(o)//2] if o else 0))
print("\n前 20 秒逐秒：ack增量 / link")
print("  " + " ".join("%d/%d"%(d[i],link[i+1]) for i in range(20)))
