#!/usr/bin/env python3
"""Leitor AXML: imprime a arvore de elementos do AndroidManifest.xml binario."""
import struct
import sys

RES_XML_TYPE = 0x0003
RES_STRING_POOL_TYPE = 0x0001
RES_XML_RESOURCE_MAP_TYPE = 0x0180
START_ELEMENT = 0x0102
END_ELEMENT = 0x0103
CDATA = 0x0104

TYPES = {0x01: "@ref", 0x02: "attr", 0x03: "string", 0x04: "float",
         0x10: "int_dec", 0x11: "int_hex", 0x12: "bool", 0x1C: "int_color"}


class Axml:
    def __init__(self, data):
        self.d = data
        self.root_size = struct.unpack_from("<I", data, 4)[0]
        self._parse_string_pool()
        self._parse_resource_map()

    def _parse_string_pool(self):
        d = self.d
        self.sp_off = 8
        self.sp_hdr = struct.unpack_from("<H", d, self.sp_off + 2)[0]
        self.sp_size = struct.unpack_from("<I", d, self.sp_off + 4)[0]
        count = struct.unpack_from("<I", d, self.sp_off + 8)[0]
        flags = struct.unpack_from("<I", d, self.sp_off + 16)[0]
        strings_start = struct.unpack_from("<I", d, self.sp_off + 20)[0]
        self.utf8 = bool(flags & (1 << 8))
        offs = struct.unpack_from("<%dI" % count, d, self.sp_off + self.sp_hdr)
        base = self.sp_off + strings_start
        self.strings = []
        for o in offs:
            p = base + o
            if self.utf8:
                n = d[p]
                p += 2 if (n & 0x80) else 1
                ln = d[p]
                if ln & 0x80:
                    ln = ((ln & 0x7F) << 8) | d[p + 1]
                    p += 2
                else:
                    p += 1
                self.strings.append(d[p:p + ln].decode("utf-8", "replace"))
            else:
                ln = struct.unpack_from("<H", d, p)[0]
                p += 2
                self.strings.append(d[p:p + ln * 2].decode("utf-16-le", "replace"))

    def s(self, i):
        if i == 0xFFFFFFFF:
            return None
        if i >= len(self.strings):
            return "?%d" % i
        return self.strings[i]

    def _parse_resource_map(self):
        off = self.sp_off + self.sp_size
        self.resmap = []
        if off + 8 <= len(self.d) and struct.unpack_from("<H", self.d, off)[0] == RES_XML_RESOURCE_MAP_TYPE:
            hdr = struct.unpack_from("<H", self.d, off + 2)[0]
            size = struct.unpack_from("<I", self.d, off + 4)[0]
            n = (size - hdr) // 4
            if n > 0:
                self.resmap = list(struct.unpack_from("<%dI" % n, self.d, off + hdr))
            self.resmap_end = off + size
        else:
            self.resmap_end = off

    def stream(self):
        """Gera todos os chunks do stream XML."""
        d = self.d
        off = self.resmap_end
        while off < len(d):
            ctype = struct.unpack_from("<H", d, off)[0]
            size = struct.unpack_from("<I", d, off + 4)[0]
            yield off, ctype, size
            if size == 0:
                break
            off += size

    def element_attrs(self, off):
        d = self.d
        name = self.s(struct.unpack_from("<I", d, off + 20)[0])
        attr_start = struct.unpack_from("<H", d, off + 24)[0]
        attr_size = struct.unpack_from("<H", d, off + 26)[0]
        attr_count = struct.unpack_from("<H", d, off + 28)[0]
        base = off + 16 + attr_start
        attrs = []
        for i in range(attr_count):
            ao = base + i * attr_size
            attrs.append({
                "off": ao,
                "ns": self.s(struct.unpack_from("<I", d, ao)[0]),
                "name": self.s(struct.unpack_from("<I", d, ao + 4)[0]),
                "raw": self.s(struct.unpack_from("<I", d, ao + 8)[0]),
                "dtype": d[ao + 15],
                "data": struct.unpack_from("<I", d, ao + 16)[0],
                "data_off": ao + 16,
                "size": attr_size,
            })
        return name, attr_start, attr_size, attr_count, attrs


def main():
    path = sys.argv[1]
    data = open(path, "rb").read()
    ax = Axml(data)
    print(f"file={path} size={len(data)} root_size={ax.root_size} "
          f"strings={len(ax.strings)} resmap={len(ax.resmap)}")
    print("-" * 78)
    depth = 0
    for off, ctype, size in ax.stream():
        if ctype == START_ELEMENT:
            name, astart, asize, acount, attrs = ax.element_attrs(off)
            print(f"{'  ' * depth}<{name}>  off={off} size={size} attrs={acount} "
                  f"attrStart={astart} attrSize={asize}")
            for a in attrs:
                raw = a["raw"] if a["raw"] is not None else ""
                val = raw if raw else str(a["data"])
                t = TYPES.get(a["dtype"], "0x%02x" % a["dtype"])
                ns = (a["ns"] or "")[-12:]
                print(f"{'  ' * depth}    @{a['off']:<8} {ns}:{a['name']} = {val!r} ({t})")
            depth += 1
        elif ctype == END_ELEMENT:
            depth -= 1
        elif ctype == CDATA:
            pass


if __name__ == "__main__":
    main()
