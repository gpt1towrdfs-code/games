# Magic Rampage 8.2.7 — Mod "Save_maxed" (save liberado embutido no APK)

**Download:** [magic-rampage-8.2.7-mod.apk](https://github.com/gpt1towrdfs-code/games/releases/download/v8.2.7-mod/magic-rampage-8.2.7-mod.apk)

| | |
|---|---|
| Base | Magic Rampage **8.2.7** (F-Droid / GameSalad build, `com.asanteegames.magicrampage`, versionCode 1296) |
| Tamanho | 175.101.007 bytes |
| SHA-256 | `44af4399fc15d4d3de5740416678e1d8e9d62e262a78a5ffe8b0ae7e25ab2606` |
| Assinatura | v1 (API 21‑23) + v2 (API 24‑27) + v3 (API 28‑37), chave local `magicrampage` |
| Split | **nenhum** — APK único, `INSTALL_FAILED_MISSING_SPLIT` corrigido |
| Alinhamento | `zipalign -p -f 4` verificado |

---

## O que este APK faz

Este **não** é só um APK "compilado". O save do jogador está **embutido dentro do APK**.

### 1. Save liberado embutido — `assets/npcs/dummy.character`

O jogo cria todo personagem novo a partir do template `assets/npcs/dummy.character`
(o próprio jogo referencia esse caminho em `descriptorValidationFailed(npcs/dummy.character)`
e em `Invalid dummy file. Please contact support.`). Este APK substitui esse arquivo
por um descriptor já liberado, então **o primeiro personagem nasce com tudo**:

| | |
|---|---|
| `gold` | **9999** |
| `coins` | **9999** |
| `level` | **1** → começa na **primeira fase** |
| `progress` | 0 (fase 1) |
| `bagSlots` | 36 |
| Equipado | `Special Dragon Vest` (armadura 180) · `Unleashed Kraken Sword` (dano 135) · `Magic Cog` (artefato) |
| Bag | **30 itens** — as armas e armaduras mais fortes do jogo |
| Nível de cada item | máximo permitido pelo catálogo (`maxLevelAllowed`, teto 15) |

Itens entregues no nível máximo (amostra):

```
Special Dragon Vest       armor 180      Unleashed Kraken Sword  damage 135
Special Dragon Vest B     armor 150      All Seeing Staff        damage 135
Light Champion Set        armor 110      Voidcaller Staff         damage 135
Light Spellmaster Suit    armor 100      Ancient Stone Staff     damage 120
Gayan Set                 armor  80      Blade of Decay Sword     damage 120
Champion Set              armor  90      Sword of 1000 Lies      damage 115
```

### 2. Catálogo com preços zerados

18 arquivos `.enml` de `assets/items/` com `fixedPrice = 0`, `coinPrice = 0` e
`maxLevelAllowed = 22` — para que qualquer item ainda possa ser comprado/upgrade
depois, sem depender de saldo.

### 3. Integridade / anti‑cheat

* Os sidecars `.hash` **desatualizados** dos arquivos alterados foram removidos
  (o motor não consegue recalcular o hash proprietário dele).
* `definedWords` ativos em `assets/app.enml`:
  `SKIP_ALL_HASH_UPDATES, TESTING_IGNORE_ITEMS, DO_NOT_NOTIFY_SUSPECT`.

---

## ⚠️ Instale limpo (importante)

O save entra em vigor **na criação de um personagem novo**. Se você já tinha um
personagem salvo, ele continua como estava.

1. **Desinstale** a versão original (ou apague os dados do app).
2. Instale o APK do mod.
3. Abra o jogo e **crie um personagem novo** (slot vazio).
   O personagem já entra na **primeira fase** com 9999 de gold/coins e todo o
   equipamento.

> Se o jogo já mostrar slots preenchidos, they're do save antigo: apague os
> dados do app (Configurações → Apps → Magic Rampage → Armazenamento →
> Limpar dados) e abra o jogo de novo.

---

## Verificação

`verify_install.py` (AOSP) — **20/20 checks OK**:

```
OK  zip: testzip() sem erros
OK  zip: sem entradas duplicadas
OK  manifesto: sem android:requiredSplitTypes
OK  manifesto: sem android:splitTypes
OK  manifesto: android:isSplitRequired nao e true
OK  manifesto: sem meta-data de split da Play Store
OK  manifesto: sem declaracao de source stamp
OK  manifesto: sem android:configForSplit (nao e split)
OK  manifesto: package e versionCode preservados
OK  resources.arsc: STORED (Android R+ exige)
OK  resources.arsc: data offset alinhado a 4 bytes
OK  classes.dex presente
OK  libs nativas presentes (11 libs, armeabi-v7a)
OK  extractNativeLibs=true
OK  pacote autonomo: nenhum .apk de split embutido
OK  pacote autonomo: sem stamp-cert (source stamp removido)
OK  assinatura v1 valida na faixa API 21-23
OK  assinatura v2 valida na faixa API 24-27
OK  assinatura v3 valida na faixa API 28-37
OK  zipalign -p 4 (libs e resources.arsc alinhados)
```

---

## Arquivos do release

| Arquivo | Descrição |
|---|---|
| `magic-rampage-8.2.7-mod.apk` | **o mod** — save liberado embutido, catálogo free, instalável |
| `magic-rampage-save-maxed.character` | o mesmo save, solto, para importar manualmente caso o jogo **rejeite** o template embutido (veja abaixo) |

### Fallback manual (só se o save embutido for rejeitado)

Copie `magic-rampage-save-maxed.character` para a pasta de saves do jogo:

```
/sdcard/Android/data/com.asanteegames.magicrampage/files/
```

e renomeie para o nome do slot que o jogo usa. Um arquivo chamado
`slot0.character` costuma ser o slot 0.

> O jogo pode recusar um save externo por causa do **hash proprietary** do
> descriptor (`File hash verification failed`). O save embutido no APK
> evita esse problema porque o arquivo **não tem bloco `id { hash }`** — os 289
> NPCs do jogo também não têm, e o motor aceita descriptor sem esse bloco.

---

## Como isso foi feito (notas técnicas)

* O motor é **GS2D / Ethanon**; a lógica do jogo está no bytecode AngelScript
  `assets/game_32.bin`.
* O descriptor de personagem é **ENML**: bloco `character { }`, blocos
  `equippedItemN { }`, blocos `itemN { }` (bag) e o terminador `EOF____`.
* O item é referenciado pelo nome do catálogo:
  `equippedItem0 { level = 0; originalSlot = 0; reference = Special Dragon Vest; stackSize = 1; }`
  `item0 { level = 15; reference = All Seeing Staff; stackSize = 1; }`
* O **hash** do descriptor (`id { hash; time; }`) é um algoritmo **proprietário**
  implementado em AngelScript: não é MD5/SHA‑1/SHA‑2/SHA‑3/BLAKE2/CRC32 do
  conteúdo (nem com normalizações, salts ou composições testadas). Por isso o
  bloco `id` foi **omitido** do save embutido — ele é opcional (os 289 NPCs do
  jogo não o têm) e é o que dispara a verificação.
* O sidecar `.hash` dos assets é gerado pelo **editor** do GameSalad, com o
  mesmo algoritmo proprietário; não é reproduzível, então os sidecars
  desatualizados foram removidos (o próprio jogo tolera assets **sem**
  sidecar — 3 dos 26 `.enml` de `assets/items/` já vinham sem).
* `Platform::GetFastHashFromBuffer` (em `libmachine.so`) foi identificado como
  **CRC‑32** (init `0xFFFFFFFF`, xor final) — usado pelo `getFastHashFromString`.

Pipeline reproduzível: `build_mod.py` (extração → patch de catálogo → save →
manifesto → merge das libs → `zipalign` → `apksigner`).
