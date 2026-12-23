import struct
for f in ('new_fig1.png','new_fig2.png','new_fig3.png'):
    b=open(r'D:\DWGC\_t\figcheck\\'+f,'rb').read(32)
    w,h=struct.unpack('>II', b[16:24])
    print(f,w,h, round(w/h,4))
