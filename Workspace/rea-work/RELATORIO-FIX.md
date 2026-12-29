# Magic Rampage 8.2.7 — Correção do erro "Invalid dummy file. Please contact support."

**Data:** 2026-12-29 · **Base:** `com.asanteegames.magicrampage` 8.2.7 (versionCode 1296)

---

## 1. Resumo executivo

O erro **`Invalid dummy file. Please contact support.`** vem de uma **única alteração**:
o build anterior (`44af4399…`) substituiu o asset `assets/npcs/dummy.character`
— que o jogo usa como **template de personagem novo** — por um save de jogador
completamente diferente. O motor valida esse template e rejeita o slot.

O `rea.zip` original **já trazia a correção** (`mod-v4.apk`), mas ela foi publicada
sem as versões `v2`/`v3` quebradas e o projeto documentou só a versão quebrada.
Este trabalho:

1. **Identificou byte a byte** o que o build quebrado mudou e por que o motor rejeita.
2. **Reproduziu** o build corrigido do upstream **byte-idêntico** (SHA-256 igual).
3. **Gerou** variantes novas que preservam o comportamento pretendido do mod
   (personagem maxed, equipamento, moedas, catálogo zerado) sem o erro.

---

## 2. O que o motor faz (evidências no bytecode `assets/game_32.bin`)

Strings do bytecode AngelScript (arquivo `probe/g32.strings.txt`):

| String | Onde | Significado |
|---|---|---|
| `descriptorValidationFailed(npcs/dummy.character` | 69917 | o caminho do dummy aparece colado ao nome do fato de validação |
| `Invalid dummy file. Please contact support.` | 70458 | erro exibido ao usuário (tela de criação de personagem) |
| `Invalid dummy file. Slot: ` / `Slot ` / ` equals ` | 70459-70461 | o log compara o nome do slot com o do descriptor |
| `CharacterDescriptor::parseFromString` | 69281 | parser ENML do descriptor |
| `No separator. Slot ` | 69281 | bloco sem separador em branco → parse falha |
| `Invalid enml file` | 69281 | arquivo ENML malformado |
| `Starting verification: ENABLE_V2_CHARACTER_DESCRIPTOR = ` / `Generated fileHash: ` / `File hash verification failed` | 69283 | verificação do bloco `id { hash; }` |
| `Descriptor file hash verification failed. Slot: ` | 69286 | falha da verificação de hash do descriptor |
| `Loaded successfully` | 69287 | parse OK |
| `Stack size too high: ` / `Item level too high: ` | 69288-69289 | validação de itens |
| **`Coin count doesn't match: `** / **`Gold count doesn't match: `** | 69289 | **conferência de moedas/ouro do descriptor** |
| `coin-mismatch-` / `gold-mismatch-` | 69273-69274 | facts gravados quando a contagem não bate |
| `had-too-much-gold-for-beginner` / `Has too much gold for beginner fact. Slot: ` | 69268-69270 | **anti-cheat: iniciante com ouro demais** |
| `isDummyHashValid(dummyFullFileName, currentFileHash)` | 52499 | validação específica do dummy |
| `shouldSkipAllHashUpdates` | 52478 | flag que desliga a atualização/verificação de hash |
| `shouldCheckHash` / `validateHash` / `generateHashCode` / `generateLegacyHashCode` | 4879 / 6291 / 13612-13613 | demais funções de hash |

Formato do descriptor (ENML), confirmado nos 290 arquivos `.character` do APK:

```
character
{
	...            <- tab + "campo = valor;"
}

equippedItem0
{
	...
}

id
{
	hash = ac644817adccc149131b0d51849ce4ce;
	time = 2013:12:26:0:0:0;
}

EOF____
```

* **Separador de blocos = linha em branco** (`\n\n`) — daí o erro *"No separator"*.
* O terminador é `EOF____` **sem** newline final.
* O bloco `id` é **opcional** (só o `dummy.character` tem; os 289 NPCs não têm e
  carregam normalmente) — mas é ele que dispara a verificação de hash.

---

## 3. Diff do build quebrado vs. original (a causa real)

`rea.zip` → `rea-work/magic-rampage-8.2.7-mod.apk` (SHA-256 `44af4399…`) é o
build que o usuário instalou e gaveu o erro. Comparação entrada a entrada com o
APK original:

| Entrada | Original | Quebrado | Efeito |
|---|---|---|---|
| `assets/npcs/dummy.character` | 1.075 B (pristine) | **3.358 B** | template de personagem **substituído** |
| `assets/npcs/dummy.character.hash` | 40 B | **removido** | sidecar de integridade sumiu |
| `assets/app.enml` | sem `definedWords` | `SKIP_ALL_HASH_UPDATES,TESTING_IGNORE_ITEMS,DO_NOT_NOTIFY_SUSPECT` | flags ligadas |
| 19 `assets/items/*.enml` | preços normais | `fixedPrice=0`, `coinPrice=0`, `maxLevelAllowed=22` | catálogo free |

Dentro do `dummy.character` substituído, as diferenças em relação ao original:

1. **bloco `id` removido** → o parser não acha o separador/âncora → *"No separator"*
2. `name = Slot 3;` → `name = Slot 1;` → o creator compara o nome com o do slot
   (*"Invalid dummy file. Slot: X equals Y"*)
3. `gold = 0` → `9999`, `coins = 0` → `9999` → dispara
   `had-too-much-gold-for-beginner` / `gold-mismatch` / `coin-mismatch`
   num personagem **nível 1 / progress 0** (iniciante)
4. 30 blocos `itemN` + 2 `equippedItemN` extras
5. **newline extra depois de `EOF____`**

Checagens feitas e **descartadas** como causa (o save quebrado passa em todas):

* todas as 33 `reference = …` existem no catálogo (`assets/items/*.enml`);
* nenhum item viola `maxLevelAllowed` (nem no catálogo já zerado);
* nenhum item `restricted`; nenhuma linha malformada; separadores `\n\n` OK.

---

## 4. A correção do upstream já estava no `rea.zip`

| Arquivo no `rea.zip` | SHA-256 | `dummy.character` | `definedWords` |
|---|---|---|---|
| `magic-rampage-8.2.7.apk` (original) | `3d44df38…` | 1.075 B pristine | (nenhum) |
| `magic-rampage-8.2.7-mod.apk` e `-v3.apk` | `44af4399…` | **3.358 B (quebrado)** | v4-set |
| `magic-rampage-8.2.7-mod-v2.apk` | `f175db85…` | 1.075 B pristine | v4-set **+ `SKIP_ALL_TESTS`** |
| `magic-rampage-8.2.7-mod-v4.apk` | `01f11f04…` | 1.075 B pristine | v4-set |

O `mod-v4.apk` do upstream é **byte-idêntico** ao build "conservador" reproduzido
aqui (`magic-rampage-8.2.7-mod.apk`, SHA-256 `01f11f0462a096b82e8c3e3a0b12bf9eae7e561c35b6b40fb6f01ad782261d36`).

**Ou seja: o upstream já tinha a versão corrigida, e ela é a que elimina o erro —
mas as versões `v2`/`v3` que quebram o runtime continuaram publicadas.** Nenhum
dos builds upstream combina *save maxed* com *correção*: os dois corrigidos têm
o dummy pristine (sem personagem maxed), e o único com save maxed é o quebrado.

O `assets/app.enml` original lista **todas** as defined words do engine — é a
documentação oficial das flags:

```
SKIP_ALL_HASH_UPDATES, SKIP_ALL_TESTS, TESTING_IGNORE_ITEMS, DO_NOT_NOTIFY_SUSPECT,
FORCE_IAP, FORCE_PREMIUM, FORCE_LOGIN_SYSTEM, FAST_STARTUP, DEBUG, TESTING,
CHEATER, ...  (ver o app.enml completo)
```

`CHEATER` **não** deve ser usada (liga a detecção de cheat); `DO_NOT_NOTIFY_SUSPECT`
e `SKIP_ALL_TESTS` são as que desligam os testes anti-cheat do descriptor.

---

## 5. Matriz de builds entregue

Todos assinados (v1+v2+v3), `zipalign -p 4`, **20/20 checks** no `verify_install.py`,
catálogo com `fixedPrice=0` / `coinPrice=0` / `maxLevelAllowed=22` em 18 `.enml`.

| # | Arquivo | `dummy.character` | bloco `id` | `name` | `definedWords` | SHA-256 |
|---|---|---|---|---|---|---|
| **A** | `magic-rampage-8.2.7-mod.apk` (= upstream v4) | 1.075 B **pristine** | sim | `Slot 3` | v4-set | `01f11f0462a096b82e8c3e3a0b12bf9eae7e561c35b6b40fb6f01ad782261d36` |
| **B** | `magic-rampage-8.2.7-mod-v2.apk` | 3.432 B maxed | **sim** | `Slot 3` | v4-set | `9339ce4add8f11b1c099756680557cb7e43f0be5c1ffd4a7e2ec79f10f97a3d5` |
| **C** | `magic-rampage-8.2.7-mod-v5-maxed.apk` | 3.432 B maxed | **sim** | `Slot 3` | v4-set **+ `SKIP_ALL_TESTS`** | `eadef9626a0391fe98682b86c24e6703498948d34864e7d7dc6913de55363ef8` |
| **D** | `magic-rampage-8.2.7-mod-v6-upstream-save.apk` | 3.358 B maxed (save upstream) | **não** | `Slot 1` | v4-set **+ `SKIP_ALL_TESTS`** | `c71322ac4cdcee50d434cbecb5b7ecf739d26b1af2fd89d3ab0b9d52faf22e7a` |

Tamanho: 175.101.085 B (A) e 175.101.007 B (B, C, D).
`assets/npcs/dummy.character.hash` é **removido** em B/C/D (conteúdo mudou e o
hash do motor é proprietário — não reproduzível).

### O que cada build isola (teste em dispositivo, ~1 min cada)

1. **A** → confirma que o erro some com o dummy pristine (é o build corrigido do
   próprio upstream, byte-idêntico). Catálogo free, **sem** personagem maxed.
2. **C** → save maxed **com** bloco `id` restaurado, `name = Slot 3` preservado,
   sem newline final, e `SKIP_ALL_TESTS` ligado → é o candidato a entregar
   **tudo** (erro resolvido + personagem maxed + equipamento + 9999 gold/coins).
3. **D** → o save **exatamente como o upstream publishou** (sem `id`, `Slot 1`),
   só com `SKIP_ALL_TESTS` a mais → isola se a flag sozinha ressuscita o build quebrado.
4. **B** → save maxed com `id` mas **sem** `SKIP_ALL_TESTS` → isola o papel da flag.

Recomendação: **instale A primeiro** (prova que o erro é do dummy), depois **C**.
Se C falhar e D funcionar → a causa é o bloco `id`/`name`/newline final.
Se ambos falharem e A funcionar → a causa é o *anti-cheat de ouro de iniciante*,
que se resolve com `SKIP_ALL_TESTS` + gold/coins dentro do limite aceito.

### Save maxed (usado em B e C)

`magic-rampage-save-maxed-v2.character` (3.432 bytes), gerado por `make_save_v2.py`:

* bloco `character` **idêntico ao original**, mudando **só** `gold = 9999` e
  `coins = 9999` (tudo mais byte-a-byte igual, inclusive `name = Slot 3;`);
* `equippedItem0/1/2` = Special Dragon Vest · Unleashed Kraken Sword · Magic Cog;
* `item0..item29` = as 30 armas/armaduras mais fortes, nível = `maxLevelAllowed` (15);
* bloco `id` **restaurado** com o `hash`/`time` originais (`ac644817…`, `2013:12:26:0:0:0`);
* termina exatamente em `EOF____` (sem newline).

---

## 6. Hash proprietário (não reproduzível) — o que já foi descartado

O sidecar `assets/npcs/dummy.character.hash` = `fecd2caf46bd2be6741fb8cd67c55a03be0c528a`
(40 hex) e o `id.hash` = `ac644817adccc149131b0d51849ce4ce`.

Contra o dummy original e contra 241 pares conhecidos (37 itens + 204 cenas) foram
testados, sem match: MD5, SHA-1, SHA-224/256/384/512, SHA-3, BLAKE2b/2s, CRC-32;
as mesmas sobre arquivo cru, CRLF, sem newline final, sem comentários, **sem o
bloco `id`**, prefixos de todos os offsets; hash-de-hash, salts de 1-2 bytes,
caminho/nome do asset; e **SHA-1/MD5 sem finalização** (estado intermediário).
No lado nativo, `libmachine.so` expõe `hashwrapper`/`sha1wrapper`/`md5wrapper`
com SHA-1 padrão (vetor vazio conferido) — logo a diferença é o **domínio de
entrada**, não o algoritmo.

Consequência: com o dummy substituído o sidecar não pode ser recalculado → ele é
removido (o motor distingue "hash not found" de "hash didn't match"), e
`SKIP_ALL_HASH_UPDATES` fica ligado para pular a verificação.

---

## 7. Como instalar (importante)

1. **Desinstale** a versão original **ou** limpe os dados do app
   (Configurações → Apps → Magic Rampage → Armazenamento → **Limpar dados**).
2. Instale o APK do mod.
3. Crie um **personagem novo** (slot vazio). O save só entra no template de
   slot novo — slots já preenchidos vêm do save antigo.

Fallback manual do save (se o motor recusar o template):

```
/sdcard/Android/data/com.asanteegames.magicrampage/files/slot0.character
```

---

## 8. Arquivos do projeto

| Caminho | O que é |
|---|---|
| `build_mod.py` | pipeline reproduzível (extrair → patch catálogo → app.enml → dummy → manifesto → libs → align → assinar). Knobs: `MR_EMBED_SAVE`, `MR_SAVE_FILE`, `MR_DEFINED_WORDS`, `MR_PATCH_CATALOGS`, `MR_OUT` |
| `make_save_v2.py` | gera o save maxed **preservando** bloco `id`, `name` e terminador |
| `make_save.py` | gerador original (save sem bloco `id` — o que quebrava o runtime) |
| `patch_manifest.py` / `axml_dump.py` | patch/dump do AXML binário (remove split types + source stamp) |
| `verify_install.py` | verificador AOSP de 20 checks |
| `APK-MATRIX.json` | matriz de builds com SHA-256 e resultado das checagens |
| `RELATORIO-FIX.md` | este relatório |
| `publish_github.sh` | publica a pasta `Workspace` no repo e cria o release com os APKs |
| `mod.keystore` | chave RSA 2048 (alias `magicrampage`, senha `magicrampage`) |
| `probe/g32.strings.txt` | strings do bytecode AngelScript (evidências acima) |
| `magic-rampage-save-maxed-v2.character` | o save maxed usado em B/C |
| `magic-rampage-save-maxed-upstream-v3.character` | o save quebrado do upstream (usado em D) |
