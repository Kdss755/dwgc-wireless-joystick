import serial, time
p=serial.Serial('COM16',115200,timeout=0.2)
p.dtr=True; p.rts=True; time.sleep(0.3); p.reset_input_buffer()
for ch in ['i','v']:
    p.write(ch.encode()); time.sleep(0.5)
    data=p.read(4000)
    print('---',ch,'---')
    print(data.decode('utf-8','replace'))
p.close()
