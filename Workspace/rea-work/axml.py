import struct
class Axml:
    def __init__(self, d):
        self.d = d
        self.u16 = lambda o: struct.unpack_from('<H', d, o)[0]
        self.u32 = lambda o: struct.unpack_from('<I', d, o)[0]
        sp_off = 8
        self.sp_hs = self.u16(sp_off+2); self.sp_end = sp_off + self.u32(sp_off+4)
        self.sc = self.u32(sp_off+8); self.flags = self.u32(sp_off+16); self.ss = self.u32(sp_off+20)
        self.utf8 = bool(self.flags & 0x100)
        offs = struct.unpack_from('<%dI' % self.sc, d, sp_off+self.sp_hs)
        base = sp_off + self.ss
        self.strings = []
        for o in offs:
            p = base + o
            if self.utf8:
                n1 = d[p]; p += 2 if (n1 & 0x80) else 1
                ln = d[p]
                if ln & 0x80:
                    ln = ((ln & 0x7f) << 8) | d[p+1]; p += 2
                else: p += 1
                self.strings.append(d[p:p+ln].decode('utf-8','replace'))
            else:
                ln = self.u16(p); p += 2
                self.strings.append(d[p:p+ln*2].decode('utf-16-le','replace'))
        self.resmap = []
        self.resmap = []
        rm = self.sp_end
        if rm + 8 <= len(d) and self.u16(rm) == 0x0180:
            n = (self.u32(rm+4) - self.u32(rm+2)) // 4
            if n > 0:
                self.resmap = list(struct.unpack_from('<%dI' % n, d, rm + self.u16(rm+2)))
    def s(self, i):
        return None if i == 0xFFFFFFFF else self.strings[i]
    def nodes(self):
        d=self.d; out=[]
        # achar inicio dos nos XML: depois do string pool e do resource map
        off = 8 + self.u32(8+4)
        if off + 8 <= len(d) and self.u16(off) == 0x0180:
            off += self.u32(off+4)
        off = off
        while off < len(d):
            t=self.u16(off); sz=self.u32(off+4)
            if t==0x0102:
                name=self.s(self.u32(off+20))
                aStart=self.u16(off+24); aSize=self.u16(off+26); aCount=self.u16(off+28)
                attrs=[]
                for i in range(aCount):
                    ao=off+aStart+i*aSize
                    an=self.s(self.u32(ao+4)); typ=d[ao+15]; data=self.u32(ao+16)
                    v=self.s(data) if typ==0x03 else (('0x%08X'%data) if typ==0x10 else data)
                    attrs.append({'ns':self.s(self.u32(ao)),'name':an,'raw':self.s(self.u32(ao+8)),'type':typ,'data':data,'value':v})
                out.append(('start', name, attrs))
            elif t==0x0103:
                out.append(('end', self.s(self.u32(off+20)), []))
            off += sz
        return out
