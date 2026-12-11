import csv, statistics
P=r"D:\DWGC\_t\udp_1m.csv"
T=[];X=[]
with open(P,newline="") as f:
    r=csv.reader(f); next(r)
    for l in r:
        if len(l)<11: continue
        T.append(int(l[6])); X.append(int(l[2]))
def stat(name,a):
    pos=sum(1 for v in a if v>0); neg=sum(1 for v in a if v<0); zero=sum(1 for v in a if v==0)
    print("%s: >0 %d  <0 %d  ==0 %d  min %d  max %d" % (name,pos,neg,zero,min(a),max(a)))
stat("trig(v0.9.8, invert=0)",T)
stat("x   (v0.9.8, 未翻)",X)
