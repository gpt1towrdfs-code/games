#!/usr/bin/env python3
"""Disassembler pontual de funcoes do libmachine.so (ARM32, Thumb)."""
import sys, struct
from capstone import *
from capstone.arm import *

SO = "/home/user/rea-work/libs/lib/armeabi-v7a/libmachine.so"


def load_elf(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'\x7fELF'
    e_shoff, = struct.unpack_from('<I', d, 0x20)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', d, 0x2e)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size = struct.unpack_from('<IIIIII', d, off)
        link, info, align, entsize = struct.unpack_from('<IIII', d, off + 24)
        secs.append(dict(name=name, type=typ, flags=flags, addr=addr,
                         offset=offset, size=size, link=link, entsize=entsize))
    # shstrtab
    sh = secs[e_shstrndx]
    def nm(n):
        s = d[sh['offset'] + n:]
        return s[:s.index(b'\0')].decode()
    for s in secs:
        s['sname'] = nm(s['name'])
    return d, secs


def vaddr_to_off(secs, va):
    for s in secs:
        if s['type'] == 8:  # NOBITS
            continue
        if s['addr'] <= va < s['addr'] + s['size']:
            return s['offset'] + (va - s['addr'])
    return None


def dynsyms(d, secs):
    out = {}
    for s in secs:
        if s['sname'] == '.dynsym':
            symtab = s
            strtab = secs[s['link']]
            break
    else:
        return out
    n = symtab['size'] // 24
    for i in range(n):
        off = symtab['offset'] + i * 24
        st_name, st_value, st_size, st_info, st_other, st_shndx = struct.unpack_from('<IIIBBH', d, off)
        s = d[strtab['offset'] + st_name:]
        name = s[:s.index(b'\0')].decode('utf-8', 'replace')
        if st_value:
            out.setdefault(st_value, []).append((name, st_size, st_info))
    return out


def demangle(n):
    # minimal itanium demangle for our targets
    import re
    return n


def disasm(name, va, size):
    d, secs = load_elf(SO)
    off = vaddr_to_off(secs, va)
    if off is None:
        print("no section for", hex(va)); return
    code = d[off:off + size]
    thumb = True  # ARMv7 lib; check via symbol info
    for mode, label in ((CS_MODE_THUMB, 'THUMB'), (CS_MODE_ARM, 'ARM')):
        md = Cs(CS_ARCH_ARM, mode)
        md.detail = True
        print("=" * 80)
        print("### %s @ %s (%d bytes) [%s]" % (name, hex(va), size, label))
        print("=" * 80)
        for i in md.disasm(code, va):
            ops = i.op_str
            print("  %08x  %-10s %s %s" % (i.address, i.mnemonic, ops, i.bytes.hex()))
        print()


if __name__ == '__main__':
    targets = [
        ("Platform::GetFastHashFromBuffer", 0x1b3069, 52),
        ("Platform::GetFastHashFromString", 0x1b309d, 72),
        ("hashwrapper::getHashFromString", 0x1e7d99, 64),
        ("hashwrapper::getHashFromFile", 0x1e7dd9, 324),
    ]
    for t in targets:
        disasm(*t)
