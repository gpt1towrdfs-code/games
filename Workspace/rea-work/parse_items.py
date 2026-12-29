#!/usr/bin/env python3
"""Parseia os .enml de itens do GameSalad e extrai catalogo + estatisticas."""
import json, os, re, sys, zipfile

APK = "/home/user/rea-work/magic-rampage-8.2.7.apk"
OUT = "/home/user/rea-work/probe/items.json"

ITEM_RE = re.compile(r"^(\w+)\s*$", re.M)
BLOCK_RE = re.compile(r"^(?P<name>[A-Za-z0-9_]+)\s*\{(?P<body>.*?)^\}", re.M | re.S)


def parse_enml(text):
    """Blocos de topo: nome { campos } ; comentarios // ... ; campos chave = valor ;"""
    blocks = []
    # remove comentarios de linha
    text = re.sub(r"//[^\n]*", "", text)
    for m in re.finditer(r"^([A-Za-z0-9_]+)\s*\{", text, re.M):
        name = m.group(1)
        start = m.end()
        depth, i = 1, start
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[start:i - 1]
        fields = {}
        for fm in re.finditer(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;]*);", body, re.S):
            key = fm.group(1)
            val = " ".join(fm.group(2).split())
            fields[key] = val
        blocks.append({"block": name, "fields": fields})
    return blocks


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


z = zipfile.ZipFile(APK)
items = []
for n in sorted(x for x in z.namelist() if x.startswith("assets/items/") and x.endswith(".enml")):
    text = z.read(n).decode("utf-8", "replace")
    for b in parse_enml(text):
        f = b["fields"]
        items.append({
            "source": n.split("/")[-1],
            "block": b["block"],
            "name": f.get("name"),
            "type": f.get("type"),
            "secondaryType": f.get("secondaryType"),
            "damage": num(f.get("damage")),
            "armor": num(f.get("armor")),
            "armorBoost": num(f.get("armorBoost")),
            "magicBoost": num(f.get("magicBoost")),
            "fixedPrice": num(f.get("fixedPrice")),
            "coinPrice": num(f.get("coinPrice")),
            "maxLevelAllowed": num(f.get("maxLevelAllowed")),
            "speedBoost": num(f.get("speedBoost")),
            "jumpBoost": num(f.get("jumpBoost")),
            "daggerBoost": num(f.get("daggerBoost")),
            "pierceCount": num(f.get("pierceCount")),
            "text": f.get("text"),
            "raw": f,
        })

json.dump(items, open(OUT, "w"), indent=1, ensure_ascii=False)
print(f"itens parseados: {len(items)}")

types = {}
for it in items:
    types[it["type"]] = types.get(it["type"], 0) + 1
print("por type:", types)

arms = [i for i in items if i["type"] == "armor" or (i["armor"] or 0) > 0]
weap = [i for i in items if i["type"] == "weapon"]
print(f"\narmaduras: {len(arms)} | armas: {len(weap)}")

if arms:
    best = max(arms, key=lambda i: (i["armor"] or 0, i["armorBoost"] or 0))
    print("\n== ARMADURA com maior armor/armorBoost ==")
    for i in sorted(arms, key=lambda i: -((i["armor"] or 0) + (i["armorBoost"] or 0)))[:12]:
        print(f"   armor={i['armor']} boost={i['armorBoost']} maxLvl={i['maxLevelAllowed']} "
              f"gold={i['fixedPrice']} coin={i['coinPrice']}  {i['name']}  [{i['source']}]")

if weap:
    print("\n== ARMAS com maior damage ==")
    for i in sorted(weap, key=lambda i: -(i["damage"] or 0))[:15]:
        print(f"   dmg={i['damage']} armorBoost={i['armorBoost']} maxLvl={i['maxLevelAllowed']} "
              f"gold={i['fixedPrice']} coin={i['coinPrice']}  {i['name']}  [{i['source']}]")

allfields = {}
for it in items:
    for k in it["raw"]:
        allfields[k] = allfields.get(k, 0) + 1
print("\n== todos os campos (contagem) ==")
print(sorted(allfields.items(), key=lambda kv: -kv[1]))
