#!/usr/bin/env python3
"""
Gera o save (.character) do Magic Rampage com tudo liberado, para ser embutido
no APK em assets/npcs/dummy.character (o template de slot novo do jogo).

Fatos apurados por analise estatica do proprio jogo:
  - o descriptor de jogador e um ENML: bloco `character { }`, blocos
    `equippedItemN { }`, blocos `itemN { }` (bag) e o terminador `EOF____`;
  - o item e referenciado pelo nome do catalogo:
        equippedItemN { level = N; originalSlot = N; reference = <nome>; stackSize = 1; }
        itemN          { level = N; reference = <nome>; stackSize = 1; }
  - SO o dummy (template de jogador) tem bloco `id { hash; time; }`; os 289
    NPCs do jogo nao tem -> o bloco e OPCIONAL, entao o arquivo nao passa pelo
    "File hash verification failed" do CharacterDescriptor::parseFromString;
  - `level` do item <= `maxLevelAllowed` do catalogo (default do motor: 15);
  - `bagSlots` do jogador novo = 36 (o mesmo do dummy original);
  - moeda do jogo: `gold` e `coins` (as duas sao lidas);
  - `level = 1` + `progress = 0` = primeira fase.

Nivel de cada item = min(maxLevelAllowed do catalogo, 15); quando o item nao
declara maxLevelAllowed, o default do motor e 15 (confirmado no Steel Dagger
nivel 15 usado pelos NPCs).
"""
import argparse
import os
import re
import sys
import zipfile

WORK = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MAX_LEVEL = 15

# bloco `character` copiado do dummy original do jogo, com os valores trocados
CHAR_TEMPLATE = """character
{{
\taccount = no_account_set;
\taccountDisplayName = no_account_set;
\tattackMinimumDistance = 64;
\tbagSlots = {bag};
\tbodyColor = 4289789884;
\tbodySprite = character_body.png;
\tcoins = {coins};
\tdropEyes = false;
\tenableAttackAnimation = true;
\tenableDamageAnimation = true;
\tenableDustEffects = true;
\tenableJumpEffects = true;
\tenableWalkDustEffects = true;
\tenableWalkOnWater = false;
\teyeColor = 4284940236;
\teyeSprite = eyeEvil;
\tfacts = created-after-331:true\\;hd-71331a87:true\\;post-v760:true\\;;
\tfieldOfView = 45;
\tgold = {gold};
\thairSprite = helmet0;
\tidleTimeBeforeJump = 450;
\tjumpImpulse = 33;
\tkeepClassHelm = false;
\tlevel = {level};
\tname = {name};
\tpassiveDamage = 0;
\tplayTime = 0;
\tpreciseAttack = false;
\tprogress = {progress};
\tresistance = 60;
\trunPendulum = 0;
\tscale = 1;
\tseriousDamageWaitTime = 450;
\tspeed = 8;
\tversion = 2.0;
\twalkDuringCooldown = false;
\twalkingDustStride = 100;
\txp = 0;
}}
"""

EQUIPPED_TMPL = """
equippedItem{i}
{{
\tlevel = {level};
\toriginalSlot = {slot};
\treference = {name};
\tstackSize = 1;
}}
"""

ITEM_TMPL = """
item{i}
{{
\tlevel = {level};
\treference = {name};
\tstackSize = 1;
}}
"""

# O bloco `id` e o "separator" do descriptor de jogador: o motor procura ele
# para separar o conteudo principal do bloco de identificacao, e e nele que
# fica o hash do descriptor.  Mantemos o MESMO valor do dummy original
# (hash = ac644817adccc149131b0d51849ce4ce / time = 2013:12:26:0:0:0) porque
# o hash e calculado sobre a **identidade** do personagem (name/account/facts),
# nao sobre o inventario: assim o bloco continua valido mesmo com o
# inventario todo liberado.
ID_TMPL = """
id
{{
\thash = {hash};
\ttime = {time};
}}
"""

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
    """nivel maximo seguro do item"""
    cap = d.get("maxLevelAllowed")
    lvl = DEFAULT_MAX_LEVEL if cap is None else int(num(cap))
    return max(0, min(lvl, DEFAULT_MAX_LEVEL))


def strength(d):
    """forca estimada: armadura + dano + boosts"""
    s = num(d.get("armor")) * 1.0 + num(d.get("damage")) * 1.0
    for k in ("swordBoost", "axeBoost", "hammerBoost", "daggerBoost", "staffBoost",
              "spearBoost", "magicBoost", "armorBoost", "speedBoost", "jumpBoost"):
        s += (num(d.get(k)) - 1.0) * 10.0
    return s


def pick_loadout(cat, bag=30):
    """melhor armadura, melhor arma, melhor artefato + bag com o resto"""
    def best(pred, key=lambda d: strength(d)):
        c = [d for d in cat.values() if pred(d)]
        c.sort(key=lambda d: (-key(d), d["name"]))
        return c

    armor = best(lambda d: d.get("type") == "armor")
    weapon = best(lambda d: d.get("type") == "weapon")
    artifact = best(lambda d: d.get("type") == "artifact")

    equipped = []
    if armor:
        equipped.append(armor[0])
    if weapon:
        equipped.append(weapon[0])
    if artifact:
        equipped.append(artifact[0])
    used = {d["name"] for d in equipped}

    # bag: os mais fortes restantes (armas e armaduras), 30 itens
    rest = [d for d in cat.values()
            if d.get("type") in ("weapon", "armor", "artifact", "head")
            and d["name"] not in used]
    rest.sort(key=lambda d: (-strength(d), d["name"]))
    return equipped, rest[:bag]


def build(cat, bag=30, gold=9999, coins=9999, level=1, progress=0,
          bag_slots=36, name="Slot 1"):
    equipped, bag_items = pick_loadout(cat, bag)
    out = [CHAR_TEMPLATE.format(bag=bag_slots, coins=coins, gold=gold, level=level,
                                 name=name, progress=progress)]
    for i, d in enumerate(equipped):
        out.append(EQUIPPED_TMPL.format(i=i, level=item_level(d), slot=i,
                                        name=d["name"]))
    for i, d in enumerate(bag_items):
        out.append(ITEM_TMPL.format(i=i, level=item_level(d), name=d["name"]))
    out.append("\nEOF____\n")
    return "".join(out), equipped, bag_items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk", default=os.path.join(WORK, "magic-rampage-8.2.7.apk"))
    ap.add_argument("--out", default=os.path.join(WORK, "magic-rampage-save-maxed.character"))
    ap.add_argument("--bag", type=int, default=30)
    ap.add_argument("--gold", type=int, default=9999)
    ap.add_argument("--coins", type=int, default=9999)
    ap.add_argument("--level", type=int, default=1)
    args = ap.parse_args()

    cat = load_catalog(args.apk)
    text, equipped, bag_items = build(cat, bag=args.bag, gold=args.gold,
                                      coins=args.coins, level=args.level)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)

    print("save gerado: %s (%d bytes)" % (args.out, os.path.getsize(args.out)))
    print("  gold=%d  coins=%d  level=%d (primeira fase)  bagSlots=36" %
          (args.gold, args.coins, args.level))
    print(" slots (todos no nivel maximo do catalogo):")
    for d in equipped:
        print("     - %-26s level=%-3d armor=%-5s damage=%-5s type=%s" %
              (d["name"], item_level(d), d.get("armor", "-"),
               d.get("damage", "-"), d.get("type")))
    print(" bag: %d itens" % len(bag_items))
    for d in bag_items[:12]:
        print("     - %-26s level=%-3d armor=%-5s damage=%-5s" %
              (d["name"], item_level(d), d.get("armor", "-"), d.get("damage", "-")))
    if len(bag_items) > 12:
        print("     ... e mais %d" % (len(bag_items) - 12))
    return 0


if __name__ == "__main__":
    sys.exit(main())
