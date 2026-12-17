import math
p=r"D:\DWGC\_t\w0_m8_step_v0949.csv"
rows=[]
with open(p) as f:
    next(f)
    for l in f:
        a,b,c=l.strip().split(','); rows.append((float(a)/1000.0,float(b),float(c)))
lo=min(x[1] for x in rows); hi=max(x[1] for x in rows); amp=hi-lo; mid=(lo+hi)/2
i0=next(i for i,x in enumerate(rows) if x[1]>mid)
# 上升阶跃面积法：Gd = Ts * sum(1 - y_n), 从首拍到稳态
ys=[(x[2]-lo)/amp for x in rows[i0:]]
s=0.0; n=0
for y in ys:
    if y>0.9995: break
    s+=1-y; n+=1
ts=(rows[1][0]-rows[0][0])
print("area_method: n=%d Ts=%.3f ms Gd=%.2f ms"%(n,ts,s*ts))
# 下降阶跃
i1=next(i for i,x in enumerate(rows) if x[1]<mid and i>i0+10)
yd=[1-(x[2]-lo)/amp for x in rows[i1:]]
s=0.0; n=0
for y in yd:
    if y>0.9995: break
    s+=1-y; n+=1
print("fall_area_method: n=%d Gd=%.2f ms"%(n,s*ts))
