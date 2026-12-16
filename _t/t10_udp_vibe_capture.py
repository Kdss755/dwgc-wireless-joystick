import socket,struct,time,csv,sys
out=sys.argv[1]; secs=float(sys.argv[2]) if len(sys.argv)>2 else 15
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.bind(('0.0.0.0',4210)); s.settimeout(0.2)
t0=time.perf_counter(); rows=[]; na5=na6=naa=0; other=0; last_a5=None
with open(out,'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['t_ms','magic','len','seq_or_byte','payload_hex','pitch','roll','omega','status','rsv'])
    while time.perf_counter()-t0 < secs:
        try: pkt,addr=s.recvfrom(2048)
        except socket.timeout: continue
        t=(time.perf_counter()-t0)*1000
        m=pkt[0] if pkt else -1
        if m==0xA7: continue
        if m==0xA6:
            na6+=1
            try: s.sendto(b'\xA7\x01',addr)
            except OSError: pass
            continue
        if m==0xA5:
            na5+=1
            seq=struct.unpack_from('<H',pkt,2)[0] if len(pkt)>=16 else None
            w.writerow([round(t,1),'A5',len(pkt),seq,pkt.hex()]); continue
        if m==0xAA:
            naa+=1
            if len(pkt)>=6:
                pf,rf,wq,st,rv=struct.unpack_from('<bbBBB',pkt,1)
                w.writerow([round(t,1),'AA',len(pkt),pkt[1],pkt.hex(),pf,rf,wq*4,st,rv]); continue
        other+=1
        w.writerow([round(t,1),hex(m),len(pkt),'',''])
print(f'secs={secs} A5={na5} A6={na6} AA={naa} other={other}')
