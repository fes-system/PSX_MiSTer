"""mkdisc.py PADVIEW.BIN OUTDIR: PS-EXE and a one-track disc image around our program."""
import struct, sys
from pathlib import Path
LOAD=0x80010000
code=Path(sys.argv[1]).read_bytes(); out=Path(sys.argv[2]); out.mkdir(exist_ok=True)
code+=bytes(-len(code)%2048)
entry=int(sys.argv[3],16)
h=bytearray(2048); h[:8]=b"PS-X EXE"
struct.pack_into("<IIII",h,0x10,entry,0,LOAD,len(code)); struct.pack_into("<II",h,0x30,0x801FFF00,0)
exe=bytes(h)+code
cnf=b"BOOT = cdrom:\\SLUS_999.99;1\r\nTCB = 4\r\nEVENT = 10\r\nSTACK = 801FFF00\r\n"
both16=lambda v:struct.pack("<H",v)+struct.pack(">H",v); both32=lambda v:struct.pack("<I",v)+struct.pack(">I",v)
DATE=bytes([127,1,1,0,0,0,0])
def rec(name,lba,size,flags=0):
    n=len(name); b=bytes([0,0])+both32(lba)+both32(size)+DATE+bytes([flags,0,0])+both16(1)+bytes([n])+name
    if n%2==0:b+=b"\0"
    b+=(b"\0"*6+b"\x0d\x55XA"+b"\0"*6) # CD-XA attributes
    return bytes([len(b)])+b[1:]
ROOT,CNF,EXE=22,23,24
root=rec(b"\0",ROOT,2048,2)+rec(b"\1",ROOT,2048,2)+rec(b"SLUS_999.99;1",EXE,len(exe))+rec(b"SYSTEM.CNF;1",CNF,len(cnf))
total=EXE+len(exe)//2048+150
pvd=bytearray(2048); pvd[0:7]=b"\x01CD001\x01"; pvd[8:40]=b"PLAYSTATION".ljust(32); pvd[40:72]=b"PADVIEW".ljust(32)
pvd[80:88]=both32(total); pvd[120:124]=both16(1); pvd[124:128]=both16(1); pvd[128:132]=both16(2048); pvd[132:140]=both32(10)
struct.pack_into("<I",pvd,140,18); struct.pack_into(">I",pvd,148,20); pvd[156:190]=rec(b"\0",ROOT,2048,2)[:34]; pvd[156]=34
for a,b in((190,813),): pvd[a:b]=b" "*(b-a)
pvd[574:585]=b"PLAYSTATION"; pvd[881]=1; pvd[1024:1032]=b"CD-XA001"
s={4:b"          Licensed  by          Sony Computer Entertainment Amer  ica ",16:bytes(pvd),17:b"\xffCD001\x01",18:struct.pack("<BBIH",1,0,ROOT,1)+b"\0\0",20:struct.pack(">BBIH",1,0,ROOT,1)+b"\0\0",ROOT:root,CNF:cnf}
for i in range(0,len(exe),2048): s[EXE+i//2048]=exe[i:i+2048]
T=[]
for i in range(256):
    c=i
    for _ in range(8): c=c>>1^(0xD8018001 if c&1 else 0)
    T.append(c)
def edc(b):
    c=0
    for x in b: c=c>>8^T[(c^x)&255]
    return struct.pack("<I",c)
bcd=lambda v:v//10<<4|v%10
img=bytearray()
for n in range(total):
    m=n+150; body=bytes([0,0,8,0])*2+s.get(n,b"").ljust(2048,b"\0"); body+=edc(body)
    img+=b"\0"+b"\xff"*10+b"\0"+bytes([bcd(m//4500),bcd(m//75%60),bcd(m%75),2])+body+bytes(276)
assert len(img)==total*2352
(out/"FES Pad View (USA).bin").write_bytes(img)
(out/"FES Pad View (USA).cue").write_text('FILE "FES Pad View (USA).bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
(out/"padview.exe").write_bytes(exe)
