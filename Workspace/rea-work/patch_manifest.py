#!/usr/bin/env python3
"""
Patch binario e quirurgico do AndroidManifest.xml (AXML) do Magic Rampage.

PROBLEMA
--------
O APK 8.2.7 da Play Store veio de um App Bundle. O <manifest> do modulo base
declara:

    android:requiredSplitTypes="base__abi,base__density"
    android:splitTypes=""

No AOSP (core/java/android/content/pm/parsing/ApkLite.java):

    mSplitRequired = isSplitRequired || hasAnyRequiredSplitTypes();

e em services/core/java/com/android/server/pm/PackageInstallerSession.java:

    if (baseApk.isSplitRequired() && (stagedSplits.size() <= 1
            || !stagedSplitTypes.containsAll(requiredSplitTypes))) {
        throw new PackageManagerException(INSTALL_FAILED_MISSING_SPLIT, ...);
    }

Como este APK e um unico arquivo (as libs armeabi-v7a do split de ABI foram
mescladas dentro do base), nao existe split para instalar junto -> o
instalador recusa com INSTALL_FAILED_MISSING_SPLIT.

O atributo android:isSplitRequired="false" NAO resolve: em
tools/aapt2/link/ManifestFixer.cpp o requiredSplitTypes implica
isSplitRequired=true, e o valor false e tratado como conflito. O atributo
precisa ser REMOVIDO.

O QUE ESTE SCRIPT FAZ (tudo dentro do AndroidManifest.xml binario):
  1. remove do <manifest> os atributos android:requiredSplitTypes e
     android:splitTypes;
  2. remove os <meta-data> obsoletos da Play Store:
       com.android.vending.splits.required  (android:value=true)
       com.android.vending.splits           (android:resource=@0x7f130006)
  3. remove os <meta-data> de source stamp:
       com.android.stamp.source
       com.android.stamp.type
     e o arquivo stamp-cert-sha256 (tratado a parte, no empacotamento).
     O source stamp (prova) vive no APK Signing Block e e invalido apos
     re-assinar; nao e possivel refaze-lo sem a chave de stamp da Google.
     Nenhum caminho de producao do AOSP verifica o source stamp
     (SourceStampVerifier.verify so aparece no teste), mas manter a
     declaracao sem a prova seria inconsistente.

NADANDO MAIS E ALTERADO: o pool de strings, o resource map, a arvore de
elementos e os valores dos demais atributos permanecem byte a byte iguais.
"""
import struct
import sys

RES_XML_TYPE = 0x0003
RES_XML_RESOURCE_MAP_TYPE = 0x0180
START_ELEMENT = 0x0102
END_ELEMENT = 0x0103

ATTR_SIZE = 20
NODE_SIZE = 16          # ResChunk_header(8) + lineNumber(4) + comment(4)
ATTR_EXT_SIZE = 20      # ResXMLTree_attrExt
END_EXT_SIZE = 8        # ResXMLTree_endElementExt (ns + name)

# metadados a remover
META_TO_REMOVE = (
    "com.android.vending.splits.required",
    "com.android.vending.splits",
    "com.android.stamp.source",
    "com.android.stamp.type",
)
# atributos a remover do <manifest>
MANIFEST_ATTRS_TO_REMOVE = ("requiredSplitTypes", "splitTypes")


class Axml:
    """Parser AXML minimo: pool de strings, resource map e stream de chunks."""

    def __init__(self, data):
        self.d = data
        if struct.unpack_from("<H", data, 0)[0] != RES_XML_TYPE:
            raise ValueError("nao e AXML")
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
            raise IndexError("indice de string fora do pool: %d" % i)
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
        """Gera (offset, tipo, tamanho) de cada chunk do stream XML."""
        d = self.d
        off = self.resmap_end
        while off < len(d):
            ctype = struct.unpack_from("<H", d, off)[0]
            size = struct.unpack_from("<I", d, off + 4)[0]
            if size <= 0:
                break
            yield off, ctype, size
            off += size

    def element_attrs(self, off):
        """Retorna (nome, attr_start, attr_size, attr_count, lista_de_attrs)."""
        d = self.d
        name = self.s(struct.unpack_from("<I", d, off + 20)[0])
        attr_start = struct.unpack_from("<H", d, off + 24)[0]
        attr_size = struct.unpack_from("<H", d, off + 26)[0]
        attr_count = struct.unpack_from("<H", d, off + 28)[0]
        base = off + NODE_SIZE + attr_start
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
            })
        return name, attr_start, attr_size, attr_count, attrs


def _element_spans(ax):
    """Devolve [(start_off, end_off_exclusive, name, attrs)] de cada elemento."""
    spans = []
    stack = []
    for off, ctype, size in ax.stream():
        if ctype == START_ELEMENT:
            name, astart, asize, acount, attrs = ax.element_attrs(off)
            stack.append([off, name, attrs])
        elif ctype == END_ELEMENT:
            if stack:
                start_off, name, attrs = stack.pop()
                spans.append((start_off, off + size, name, attrs))
    return spans


def patch(data, meta_to_remove=META_TO_REMOVE, attrs_to_remove=MANIFEST_ATTRS_TO_REMOVE):
    ax = Axml(data)
    report = {"attrs_removed": [], "elements_removed": [], "bytes_removed": 0}
    deletions = []          # (ini, fim) em posicoes do arquivo original

    # ---------- 1. atributos do <manifest> ----------
    for off, ctype, size in ax.stream():
        if ctype != START_ELEMENT:
            continue
        name, astart, asize, acount, attrs = ax.element_attrs(off)
        if name != "manifest":
            continue
        base = off + NODE_SIZE + astart
        idxs = [i for i, a in enumerate(attrs) if a["name"] in attrs_to_remove]
        if not idxs:
            break
        # remove da maior para a menor para nao invalidar os offsets
        for i in sorted(idxs, reverse=True):
            ini = base + i * asize
            deletions.append((ini, ini + asize))
            report["attrs_removed"].append(attrs[i]["name"])
        # tamanho do chunk do elemento e contagem de atributos
        n = len(idxs)
        report["_manifest_chunk"] = (off, size - n * asize, acount - n)
        break

    # ---------- 2. elementos <meta-data> ----------
    for start_off, end_off, name, attrs in _element_spans(ax):
        if name != "meta-data":
            continue
        nm = next((a for a in attrs if a["name"] == "name"), None)
        if nm is None or nm["raw"] is None:
            continue
        if nm["raw"] in meta_to_remove:
            deletions.append((start_off, end_off))
            report["elements_removed"].append(nm["raw"])

    if not deletions:
        return bytes(data), report

    # aplica remocoes de tras para frente
    out = bytearray(data)
    deletions.sort()
    for ini, fim in sorted(deletions, key=lambda r: r[0], reverse=True):
        del out[ini:fim]
        report["bytes_removed"] += fim - ini

    # ---------- 3. corrige cabecalhos ----------
    # tamanho total da arvore XML (offset 4)
    struct.pack_into("<I", out, 4, ax.root_size - report["bytes_removed"])

    # chunk do <manifest>: tamanho e contagem de atributos
    m = report.get("_manifest_chunk")
    if m:
        off, new_size, new_count = m
        # o offset do chunk <manifest> muda se houver remocoes antes dele
        shift = sum(fim - ini for ini, fim in deletions if fim <= off)
        off -= shift
        struct.pack_into("<I", out, off + 4, new_size)
        struct.pack_into("<H", out, off + 28, new_count)

    report.pop("_manifest_chunk", None)
    return bytes(out), report


def summarize(ax):
    """Assinatura semantica do manifesto, para comparar antes/depois."""
    out = []
    for start_off, end_off, name, attrs in _element_spans(ax):
        sig = []
        for a in attrs:
            sig.append("%s=%r/0x%x/%d" % (a["name"], a["raw"], a["data"], a["dtype"]))
        out.append("%s(%s)" % (name, ",".join(sig)))
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    data = open(src, "rb").read()
    before = summarize(Axml(data))
    new, report = patch(data)

    # verificacao: tudo deve continuar igual, exceto o que foi removido
    after = summarize(Axml(new))
    before_set, after_set = set(before), set(after)
    lost = before_set - after_set
    gained = after_set - before_set

    open(dst, "wb").write(new)
    print("bytes: %d -> %d (-%d)" % (len(data), len(new), report["bytes_removed"]))
    print("atributos removidos do <manifest>: %s" % (report["attrs_removed"] or "-"))
    print("meta-data removidos: %s" % (", ".join(report["elements_removed"]) or "-"))
    print("elementos antes=%d depois=%d | perdidos=%d novos=%d"
          % (len(before), len(after), len(lost), len(gained)))
    if gained:
        print("!! ATENCAO: elementos novos inesperados: %s" % list(gained)[:5])
    print("saida: %s" % dst)


if __name__ == "__main__":
    main()
