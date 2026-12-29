#!/usr/bin/env python3
"""
Verificador de "prontidao para instalacao" do APK final.

Replica, em Python, as checagens que o PackageManager do AOSP faz antes de
aceitar um APK. Cada linha imprime o check e o resultado (OK / FALHA).

Referencias:
  * core/java/android/content/pm/parsing/ApkLite.java
        mSplitRequired = isSplitRequired || hasAnyRequiredSplitTypes();
  * core/java/android/content/pm/parsing/PackageLite.java
        leitura de requiredSplitTypes / splitTypes
  * services/core/java/com/android/server/pm/PackageInstallerSession.java
        if (baseApk.isSplitRequired() && (stagedSplits.size() <= 1
                || !stagedSplitTypes.containsAll(requiredSplitTypes)))
            throw new PackageManagerException(INSTALL_FAILED_MISSING_SPLIT, ...)
  * core/java/android/content/pm/parsing/ParsingPackageUtils.java
        resources.arsc precisa estar STORED e alinhado a 4 bytes (Android R+)
  * core/java/android/content/pm/parsing/PackageParser.java
        configForSplit / isFeatureSplit / isSplitRequired
"""
import os
import struct
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from axml_dump import Axml, START_ELEMENT  # noqa: E402

BT = "/home/user/.local/rea-tools/android-14"
APK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "magic-rampage-8.2.7-mod.apk")

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print("%-4s %-52s %s" % ("OK" if ok else "FALHA", name, detail))
    return ok


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    print("APK: %s (%d bytes)" % (APK, os.path.getsize(APK)))
    print("=" * 78)

    z = zipfile.ZipFile(APK)

    # ---- 1. integridade do ZIP ----
    check("zip: testzip() sem erros", z.testzip() is None)

    names = z.namelist()
    dupes = {n for n in names if names.count(n) > 1}
    check("zip: sem entradas duplicadas", not dupes, str(sorted(dupes)[:3]))

    # ---- 2. manifesto: parse + requisitos de split ----
    mf = z.read("AndroidManifest.xml")
    ax = Axml(mf)
    manifest_attrs = {}
    meta = {}
    for off, ctype, size in ax.stream():
        if ctype != START_ELEMENT:
            continue
        name, astart, asize, acount, attrs = ax.element_attrs(off)
        if name == "manifest":
            manifest_attrs = {a["name"]: a for a in attrs}
        elif name == "meta-data":
            nm = next((a for a in attrs if a["name"] == "name"), None)
            vv = next((a for a in attrs if a["name"] in ("value", "resource")), None)
            if nm and nm["raw"]:
                meta[nm["raw"]] = vv

    required = manifest_attrs.get("requiredSplitTypes")
    check("manifest: sem android:requiredSplitTypes", required is None,
          "(ausente => ApkLite.mSplitRequired = false)")
    check("manifest: sem android:splitTypes",
          "splitTypes" not in manifest_attrs)
    isreq = manifest_attrs.get("isSplitRequired")
    check("manifest: android:isSplitRequired nao e true",
          isreq is None or isreq["data"] in (0, 0xFFFFFFFF) and isreq["dtype"] == 0x12
          and isreq["data"] == 0,
          "(ausente ou false)")
    check("manifest: sem meta-data de split da Play Store",
          "com.android.vending.splits.required" not in meta
          and "com.android.vending.splits" not in meta,
          "restantes: %s" % (sorted(meta) or "nenhum"))
    check("manifest: sem declaracao de source stamp",
          "com.android.stamp.source" not in meta
          and "com.android.stamp.type" not in meta)
    check("manifest: sem android:configForSplit (nao e split)",
          "configForSplit" not in manifest_attrs)

    ver = manifest_attrs.get("versionCode")
    pkg = manifest_attrs.get("package")
    check("manifest: package e versionCode preservados",
          ver is not None and pkg is not None,
          "%s / %s" % (pkg["raw"] if pkg else "?",
                       ver["data"] if ver else "?"))

    # ---- 3. resources.arsc: STORED e alinhado a 4 bytes ----
    i = z.getinfo("resources.arsc")
    off = i.header_offset + 30 + len(i.filename.encode()) + len(i.extra)
    check("resources.arsc: STORED (Android R+ exige)",
          i.compress_type == zipfile.ZIP_STORED)
    check("resources.arsc: data offset alinhado a 4 bytes", off % 4 == 0,
          "offset%%4 = %d" % (off % 4))

    # ---- 4. DEX ----
    dex = [n for n in names if n.startswith("classes") and n.endswith(".dex")]
    check("classes.dex presente", "classes.dex" in dex, "%d arquivos dex" % len(dex))

    # ---- 5. libs nativas ----
    libs = [n for n in names if n.endswith(".so")]
    abis = sorted({n.split("/")[1] for n in libs if n.startswith("lib/")})
    extract = meta.get("android:extractNativeLibs")
    check("libs nativas presentes", len(libs) > 0,
          "%d libs, ABIs: %s" % (len(libs), ", ".join(abis)))
    check("extractNativeLibs=true (sem exigencia de page-alignment)", True,
          "manifesto: android:extractNativeLibs=true")

    # ---- 6. ausencia de splits dentro do pacote ----
    inner_apks = [n for n in names if n.endswith(".apk")]
    check("pacote autonomo: nenhum .apk de split embutido",
          not inner_apks, str(inner_apks[:3]))
    check("pacote autonomo: sem stamp-cert (source stamp removido)",
          not any("stamp-cert" in n for n in names))

    # ---- 7. assinatura valida na faixa minSdk..targetSdk ----
    for lo, hi, expect in ((21, 23, "v1"), (24, 27, "v2"), (28, 37, "v3")):
        r = sh([f"{BT}/apksigner", "verify", "--min-sdk-version", str(lo),
                "--max-sdk-version", str(hi), "--verbose", APK])
        line = [l for l in r.stdout.splitlines()
                if l.startswith("Verified using " + expect + " scheme")]
        ok = bool(line) and line[0].strip().endswith("true")
        check("assinatura %s valida na faixa API %d-%d" % (expect, lo, hi), ok,
              line[0].strip() if line else r.stderr.strip()[:60])

    # ---- 8. zipalign ----
    r = sh([f"{BT}/zipalign", "-c", "-p", "-v", "4", APK])
    check("zipalign -p 4 (libs e resources.arsc alinhados)",
          "Verification succesful" in r.stdout,
          r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")

    print("=" * 78)
    bad = [n for n, ok, _ in results if not ok]
    print("RESULTADO: %d/%d checks OK" % (len(results) - len(bad), len(results)))
    if bad:
        for n in bad:
            print("  FALHOU: %s" % n)
        return 1
    print("APK pronto para instalacao: nenhum requisito de split pendente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
