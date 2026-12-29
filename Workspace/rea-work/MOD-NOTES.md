# Magic Rampage 8.2.7 — Mod com save liberado embutido

**APK publicado:** https://github.com/gpt1towrdfs-code/games/releases/download/v8.2.7-mod/magic-rampage-8.2.7-mod.apk
**Save (fallback manual):** https://github.com/gpt1towrdfs-code/games/releases/download/v8.2.7-mod/magic-rampage-save-maxed.character

| | |
|---|---|
| Arquivo | `magic-rampage-8.2.7-mod.apk` (175.101.007 bytes) |
| SHA-256 | `44af4399fc15d4d3de5740416678e1d8e9d62e262a78a5ffe8b0ae7e25ab2606` |
| Release / assets | release `501489397` · APK `961413081` · save `961489853` |
| README | blob `e2aa6281e59dff353860bbab38ea0edbf9ad0d88` |
| Assinatura | v1 (21‑23) + v2 (24‑27) + v3 (28‑37) — chave `mod.keystore` / alias `magicrampage` |
| Instalação | 20/20 checks AOSP OK (também validado no download canônico) |

---

## 1. O que mudou em relação à versão anterior

A v1 (publicada antes) só zerava preços no catálogo — **não dava posse de nada**.
Esta v3 acrescenta o que o usuário pediu: **um save de verdade, dentro do APK**.

### `assets/npcs/dummy.character` → substituído pelo save liberado

Descoberta central: o jogo usa `assets/npcs/dummy.character` como **template de
personagem novo**. Evidências no bytecode (`assets/game_32.bin`):

* `descriptorValidationFailed(npcs/dummy.character)` — o caminho aparece colado
  ao nome do fato de validação;
* `Invalid dummy file. Please contact support.` e `Invalid dummy file. Slot: `;
* `isDummyHashValid` (função com param `dummyFullFileName` e local `currentFileHash`);
* o arquivo original é literalmente um personagem: `name = Slot 3;`,
  `equippedItem0 { reference = Recruit Set; }` (o set inicial do jogador).

Conteúdo do save embutido:

```
character { level = 1; progress = 0; gold = 9999; coins = 9999; bagSlots = 36; ... }
equippedItem0 { level = 0;  originalSlot = 0; reference = Special Dragon Vest;     stackSize = 1; }
equippedItem1 { level = 15; originalSlot = 1; reference = Unleashed Kraken Sword;  stackSize = 1; }
equippedItem2 { level = 15; originalSlot = 2; reference = Magic Cog;               stackSize = 1; }
item0..item29  { level = <maxLevelAllowed>; reference = <nome>; stackSize = 1; }
EOF____
```

* `level = 1` + `progress = 0` ⇒ o personagem **começa na primeira fase**.
* 30 itens na bag = as armas/armaduras mais fortes do catálogo, cada um no
  **nível máximo** permitido (`min(maxLevelAllowed, 15)`; default do motor = 15,
  confirmado pelo `Steel Dagger` nível 15 usado pelos NPCs).
* **Sem bloco `id { hash; time; }`** — ver seção 3.

### Catálogo

18 `.enml` de `assets/items/` com `fixedPrice = 0` (315), `coinPrice = 0` (158)
e `maxLevelAllowed = 22` (350). `dollarPrice` e `premium = true` preservados.

### `assets/app.enml`

`definedWords` ativo (no original **estava comentado** — nenhuma flag ligava):

```
definedWords = SKIP_ALL_HASH_UPDATES,TESTING_IGNORE_ITEMS,DO_NOT_NOTIFY_SUSPECT;
```

### Sidecars `.hash`

Removidos os 19 sidecars que ficaram desatualizados (18 do catálogo +
`assets/npcs/dummy.character.hash`). O hash do motor é proprietário e não é
reproduzível (seção 3); o próprio jogo tolera assets **sem** sidecar — 3 dos 26
`.enml` de `assets/items/` já vinham assim no APK original.

### Manifesto / split (mantido da v1)

`android:requiredSplitTypes`, `android:splitTypes`, os meta-dados
`com.android.vending.splits.required` / `com.android.vending.splits` e a
declaração de source stamp foram removidos do AXML binário. 11 libs
`armeabi-v7a` mescladas; `zipalign -p -f 4`; assinado v1+v2+v3.

---

## 2. Como usar

1. **Desinstale** a versão original ou **limpe os dados** do app
   (Configurações → Apps → Magic Rampage → Armazenamento → Limpar dados).
2. Instale o APK do mod.
3. Crie um **personagem novo** (slot vazio) — ele já entra na primeira fase com
   9999 de gold/coins e todo o equipamento.

Se já existiam slots preenchidos, eles vêm do save antigo e **não** são
touched pelo template.

---

## 3. O hash — o que foi apurado (e por que o bloco `id` foi omitido)

O descriptor de personagem tem um bloco opcional:

```
id
{
	hash = ac644817adccc149131b0d51849ce4ce;
	time = 2013:12:26:0:0:0;
}
```

`CharacterDescriptor::parseFromString` loga `"Starting verification:
ENABLE_V2_CHARACTER_DESCRIPTOR = "`, `"Generated fileHash: "` e
`"File hash verification failed"` — ou seja, o `id.hash` é conferido contra um
hash gerado do próprio arquivo.

**O algoritmo é proprietário (AngelScript do jogo) e não foi reproduzível.**
Foram testados, contra os 24 pares conhecidos (arquivo → sidecar `.hash`) e
contra o `id.hash` do dummy:

* MD5, SHA‑1, SHA‑224/256/384/512, SHA‑3 (224/256/384/512), BLAKE2b, BLAKE2s, CRC‑32;
* as mesmas sobre: arquivo cru, CRLF, sem newline final, whitespace normalizado,
  sem comentários, **sem o bloco `id`**, prefixos de todos os offsets de byte;
* todas as **578.350 substrings** do `dummy.character` × {MD5, SHA‑1, CRC‑32};
* composições: hash‑de‑hash, HMAC‑like, salts de 1‑2 bytes, prefixos/sufixos com
  o próprio digest, tamanho do arquivo, caminho do asset, nome do arquivo, e
  **todas as 88.882 strings do bytecode** como chave candidata.

Nada casou. No lado nativo, `hashwrapper::getHashFromFile` foi decompilado
(capstone) e confirma que ele lê o arquivo em blocos de 1024 bytes e chama
`updateContext`/`hashIt` — ou seja, é um digest puro do conteúdo; logo o que
difere é o **algoritmo**, não a entrada.

**Consequência prática:** o save embutido **não tem bloco `id`**. Isso é seguro
porque o bloco é **opcional** — dos **290** arquivos `.character` do APK, só o
`dummy.character` tem `id`; os 289 NPCs não têm e são carregados normalmente
pelo mesmo `CharacterDescriptor::loadFromFileInPackage`. Sem `id.hash` não há
comparação a fazer.

Achados nativos relacionados:

* `Platform::GetFastHashFromBuffer` = **CRC‑32** (init `0xFFFFFFFF`, xor final) —
  decompilado em `libmachine.so` @ `0x1b3068`;
* `Platform::GetFastHashFromString` idem, sobre `std::string`;
* `hashwrapper::getHashFromFile` @ `0x1e7dd8` lê o arquivo cru;
* o `.hash` dos assets é gerado pelo **editor** do GameSalad (mesmo algoritmo
  proprietário) — não reproduzível sem ele.

Funções relacionadas no bytecode: `writeHashCode`, `shouldCheckHash`,
`validateHash`, `validateSceneHash`, `validateSceneHashFromFullFilePath`,
`generateHashCode`, `generateLegacyHashCode`, `shouldSkipAllHashUpdates`,
`isDummyHashValid`, `generateLiveFileHash`, `getFastHashFromDouble`.

---

## 4. Arquivos do workspace

| Caminho | O que é |
|---|---|
| `magic-rampage-8.2.7.apk` | APK base original 8.2.7 |
| `magic-rampage-8.2.7-mod.apk` | **APK final publicado** (idêntico ao asset do release) |
| `magic-rampage-8.2.7-mod-v3.apk` | mesmo conteúdo, nome de trabalho |
| `magic-rampage-save-maxed.character` | o save embutido, também solto |
| `build_mod.py` | pipeline reproduzível (extração → patch catálogo → save → manifesto → libs → align → sign) |
| `make_save.py` | gerador do save a partir do catálogo |
| `patch_manifest.py` / `axml_dump.py` | patch/dump do AXML binário |
| `verify_install.py` | verificador AOSP (20/20) |
| `collect_device.sh` | coleta via adb do save real + logs (para fechar o hash em campo) |
| `hash_hunt.py`, `hash_keyhunt.py`, `hash_bruteforce.py` | caça ao algoritmo do hash |
| `dis_asm.py` | disassembler ARM/Thumb por função (capstone) |
| `gh/DecompileFuncs.java` | script Ghidra headless para decompilar função por nome |
| `mod.keystore` | chave RSA 2048 (alias `magicrampage`, senha `magicrampage`) |

## 5. Risco residual conhecido

A validação do **template** (`isDummyHashValid`) compara o hash do arquivo com o
sidecar `.hash`. Como o sidecar foi removido e o motor aceita assets sem sidecar
(`"hash not found"` é tratado diferente de `"hash didn't match"` no
`DynamicItemLoader`), a chance de o template passar é boa — mas **não é 100%**,
porque o hash do motor não pôde ser reproduzido. Se o jogo recusar o template,
o save está disponível solto no release para importar manualmente, e
`collect_device.sh` traz o save real + logs para fechar o caso em campo.
