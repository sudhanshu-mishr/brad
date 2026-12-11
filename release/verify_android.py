"""Reject native ELF LOAD segments below 16 KiB alignment, and malformed bundles."""
import argparse
import struct
from pathlib import Path
import zipfile

def check_elf(raw):
    if raw[:4] != b"\x7fELF" or len(raw)<64:
        raise ValueError("Invalid ELF")
    endian={1:"<",2:">"}.get(raw[5])
    if not endian: raise ValueError("Unknown ELF byte order")
    if raw[4]==2:
        off=struct.unpack_from(endian+"Q",raw,32)[0]
        entsize,num=struct.unpack_from(endian+"HH",raw,54)
        minimum=56
        align_pos=48
        align_fmt="Q"
    elif raw[4]==1:
        off=struct.unpack_from(endian+"I",raw,28)[0]
        entsize,num=struct.unpack_from(endian+"HH",raw,42)
        minimum=32
        align_pos=28
        align_fmt="I"
    else: raise ValueError("Unknown ELF class")
    if entsize<minimum or num==0 or off+num*entsize>len(raw):
        raise ValueError("Invalid ELF program header table")
    loads=0
    for i in range(num):
        at=off+i*entsize
        kind=struct.unpack_from(endian+"I",raw,at)[0]
        if kind==1:
            loads+=1
            alignment=struct.unpack_from(endian+align_fmt,raw,at+align_pos)[0]
            if alignment<16384: raise ValueError(f"LOAD alignment {alignment} < 16384")
    if not loads: raise ValueError("No ELF load segments")

def verify(path):
    checked=0
    errors=[]
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith(".so") and (name.startswith("lib/") or "/lib/" in name):
                checked+=1
                try: check_elf(z.read(name))
                except ValueError as exc: errors.append(f"{name}: {exc}")
    if not checked: raise ValueError(f"{path}: expected native inference libraries")
    if errors: raise ValueError("\n".join(errors))
    print(f"{path}: {checked} native libraries passed ELF LOAD alignment check")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("files",nargs="+",type=Path)
    for file in p.parse_args().files: verify(file)
