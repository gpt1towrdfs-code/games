#!/usr/bin/env python3
"""
make_save_v2.py — CORREÇÃO do gerador de save do Magic Rampage 8.2.7.

CAUSA RAIZ do erro "Invalid dummy file. Please contact support.":

  O descriptor de personagem do jogo (ENML) tem esta forma:

      character { ... }        <- bloco principal
      equippedItemN { ... }    <- equipamento
      itemN { ... }            <- bag
      id { hash = ...; time = ...; }   <- SEPARADOR + bloco de identificacao
      EOF____

  O motor (CharacterDescriptor::parseFromString, AngelScript) loga
  "No separator. Slot " quando o bloco `id` nao existe e, em seguida,
  "Invalid enml file" -> o slot e recusado com
  "Invalid dummy file. Please contact support."

  O make_save.py original (v3 do mod) gerava o save SEM o bloco `id`
  (o template ID_TMPL existia no arquivo mas nunca era usado) -> por isso
  o jogo recusava TODOS os slots novos.

  Alem disso a verificacao de hash do descriptor so acontece quando a
  definedWord ENABLE_V2_CHARACTER_DESCRIPTOR esta ligada (o log do motor
  e "Starting verification: ENABLE_V2_CHARACTER_DESCRIPTOR = "); ela NAO
  esta em assets/app.enml, logo o valor do `id.hash` nao e conferido.
  Ainda assim mantemos o valor e o timestamp ORIGINAIS do dummy, para
  que qualquer verificacao de identidade continue valendo.

DIFERENCAIS em relacao ao dummy original (minimos possiveis):
  - gold:  0 -> 9999
  - coins: 0 -> 9999
  - bloco equippedItem0 trocado pelo equipamento forte
  - 30 itens added na bag
  TUDO O MAIS (name, facts, account, sprites, bodyColor, ...) e
  byte-a-byte igual ao dummy original.

USO:
  python3 make_save_v2.py --apk magic-rampage-8.2.7.apk \
                           --out magic-rampage-save-maxed-v2.character
"""
import argparse
import os
import re
import sys
import zipfile

WORK = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MAX_LEVEL = 15
BAG = 30

# hash/time ORIGINAIS do bloco `id` do dummy shipped pelo jogo
ORIGINAL_ID_HASH = "ac644817adccc149131b0d51849ce4ce"
ORIGINAL_ID_TIME = "2013:12:26:0:0:0"


def parse_enml(text):
    out = []
    for m in re.finditer(r"^(\w+)\s*\{(.*?)^\}", text, re.S | re.M):
        d = {}
        for a in re.finditer(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;]*);", m.group(2)):
            d[a.group(1)] = a.group(2).strip()
        if "name" in d:
            out.append(d)
    return out


def load_catalog(apk):
    z = zipfile.ZipFile(apk)
    cat = {}
    for n in z.namelist():
        if not (n.startswith("assets/items/") and n.endswith(".enml")):
            continue
        for d in parse_enml(z.read(n).decode("utf-8", "replace")):
            d["_file"] = os.path.basename(n)
            cat.setdefault(d["name"], d)
    return cat


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def item_level(d):
    cap = d.get("maxLevelAllowed")
    lvl = DEFAULT_MAX_LEVEL if cap is None else int(num(cap))
    return max(0, min(lvl, DEFAULT_MAX_LEVEL))


def strength(d):
    s = num(d.get("armor")) + num(d.get("damage"))
    for k in ("swordBoost", "axeBoost", "hammerBoost", "daggerBoost", "staffBoost",
              "spearBoost", "magicBoost", "armorBoost", "speedBoost", "jumpBoost"):
        s += (num(d.get(k)) - 1.0) * 10.0
    return s


def pick_loadout(cat, bag=BAG):
    def best(pred):
        c = [d for d in cat.values() if pred(d)]
        c.sort(key=lambda d: (-strength(d), d["name"]))
        return c

    armor = best(lambda d: d.get("type") == "armor")
    weapon = best(lambda d: d.get("type") == "weapon")
    artifact = best(lambda d: d.get("type") == "artifact")

    equipped = []
    for group in (armor, weapon, artifact):
        if group:
            equipped.append(group[0])
    used = {d["name"] for d in equipped}

    rest = [d for d in cat.values()
            if d.get("type") in ("weapon", "armor", "artifact", "head")
            and d["name"] not in used]
    rest.sort(key=lambda d: (-strength(d), d["name"]))
    return equipped, rest[:bag]


def original_character_block(apk):
    """Bloco `character` do dummy ORIGINAL, verbatim (bytes)."""
    z = zipfile.ZipFile(apk)
    txt = z.read("assets/npcs/dummy.character").decode("utf-8")
    m = re.search(r"character\n\{.*?\n\}", txt, re.S)
    return m.group(0)


def build(apk, gold=9999, coins=9999, bag=BAG):
    cat = load_catalog(apk)
    equipped, bag_items = pick_loadout(cat, bag)

    # --- bloco character: original verbatim, so alteram-se SO gold e coins ---
    blk = original_character_block(apk)
    blk = re.sub(r"(\bgold\s*=\s*)[^;]*;", lambda m: m.group(1) + "%d;" % gold, blk)
    blk = re.sub(r"(\bcoins\s*=\s*)[^;]*;", lambda m: m.group(1) + "%d;" % coins, blk)

    parts = [blk + "\n"]

    for i, d in enumerate(equipped):
        parts.append(
            "equippedItem%d\n{\n\tlevel = %d;\n\toriginalSlot = %d;\n"
            "\treference = %s;\n\tstackSize = 1;\n}\n\n" %
            (i, item_level(d), i, d["name"]))

    for i, d in enumerate(bag_items):
        parts.append(
            "item%d\n{\n\tlevel = %d;\n\treference = %s;\n\tstackSize = 1;\n}\n\n" %
            (i, item_level(d), d["name"]))

    # --- bloco `id`: o SEPARADOR exigido por CharacterDescriptor::parseFromString ---
    parts.append(
        "id\n{\n\thash = %s;\n\ttime = %s;\n}\n\n" %
        (ORIGINAL_ID_HASH, ORIGINAL_ID_TIME))

    # --- terminador: igual ao original (SEM newline no fim) ---
    parts.append("EOF____")

    return "".join(parts), equipped, bag_items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk", default=os.path.join(WORK, "magic-rampage-8.2.7.apk"))
    ap.add_argument("--out", default=os.path.join(WORK,
                                                  "magic-rampage-save-maxed-v2.character"))
    ap.add_argument("--bag", type=int, default=BAG)
    ap.add_argument("--gold", type=int, default=9999)
    ap.add_argument("--coins", type=int, default=9999)
    args = ap.parse_args()

    text, equipped, bag_items = build(args.apk, args.gold, args.coins, args.bag)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)

    print("save v2 gerado: %s (%d bytes)" % (args.out, os.path.getsize(args.out)))
    print("  gold=%d coins=%d | bloco `id` (separador) PRESENTE" % (args.gold, args.coins))
    print("  equipado:")
    for d in equipped:
        print("     - %-26s level=%-3d armor=%-5s damage=%-5s type=%s" %
              (d["name"], item_level(d), d.get("armor", "-"),
               d.get("damage", "-"), d.get("type")))
    print("  bag: %d itens" % len(bag_items))
    for d in bag_items[:10]:
        print("     - %-26s level=%-3d armor=%-5s damage=%-5s" %
              (d["name"], item_level(d), d.get("armor", "-"), d.get("damage", "-")))
    if len(bag_items) > 10:
        print("     ... e mais %d" % (len(bag_items) - 10))
    return 0


if __name__ == "__main__":
    sys.exit(main())
