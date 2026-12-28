# Games

Repositorio dedicado exclusivamente a jogos. Este release traz o **Magic Rampage 8.2.7 (versionCode 1296)** modificado.

## Magic Rampage 8.2.7 - Mod

**Download:** [magic-rampage-8.2.7-mod.apk](https://github.com/gpt1towrdfs-code/games/releases/download/v8.2.7-mod/magic-rampage-8.2.7-mod.apk)

Pagina do release: <https://github.com/gpt1towrdfs-code/games/releases/tag/v8.2.7-mod>

### O que o mod faz

| Modificacao | Detalhe |
|---|---|
| Upgrades liberados | `maxLevelAllowed = 22` em 350 itens do catalogo |
| Moedas / precos | `fixedPrice = 0` em 315 itens e `coinPrice = 0` em 158 itens |
| Armadura mais forte | `Special Dragon Vest` (armor 180) |
| Armas de maior dano | `Voidcaller Staff`, `All Seeing Staff`, `Unleashed Kraken Sword` (damage 135) |
| Integridade GS2D | `SKIP_ALL_HASH_UPDATES`, `SKIP_ALL_TESTS`, `TESTING_IGNORE_ITEMS` em `assets/app.enml` |

### Especificacoes do APK

- Pacote: `com.asanteegames.magicrampage`
- Versao: 8.2.7 (versionCode 1296) | minSdk 29 | targetSdk 37
- ABI: `armeabi-v7a` (32-bit only, igual ao original)
- Tamanho: 175.106.661 bytes
- SHA-256: `411686f29670ea222f8c2895d6637df90b3305cda482a197ef4b02d4f4ca2f61`
- Assinatura: chave local RSA 2048 (`CN=Magic Rampage Local Mod`) | v1 (API 21) + v2 (API 24-27) + v3 (API 29-37)
- Alinhamento: `zipalign` verificado (`Verification succesful`)

### Avisos importantes

1. O APK foi **re-assinado com chave local**. Por isso ele **nao instala por cima** da versao oficial: desinstale antes de instalar.
2. Login e servicos externos podem nao funcionar, ja que a assinatura difere da original.
3. O catalogo com precos reais (`dollarPrice`) e as skins premium (`premium = true`) foram preservados.
4. Nenhum balanceamento interno foi alterado - apenas os precos e limites de upgrade do catalogo.

### Como foi feito

Patch estatico sobre os arquivos `assets/items/*.enml` e `assets/app.enml` do APK original 8.2.7, reconstrucao do pacote preservando `resources.arsc` e `AndroidManifest.xml` sem compressao, `zipalign` e assinatura oficial do Android Build-Tools 34. O jogo nunca foi executado durante o processo.
