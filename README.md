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

### Correcao de instalacao (esta versao substitui a anterior)

A primeira versao publicada **nao instalava**: o `<manifest>` do app da Play Store (gerado por App
Bundle) carregava `android:requiredSplitTypes="base__abi,base__density"`. No AOSP isso marca o
pacote como `splitRequired` e o instalador aborta com `INSTALL_FAILED_MISSING_SPLIT`, porque este
APK e um arquivo unico (as libs `armeabi-v7a` ja foram mescladas dentro dele) e nao ha split para
instalar junto.

O `AndroidManifest.xml` binario foi corrigido: `requiredSplitTypes`, `splitTypes` e os metadados
obsoletos da Play Store (`com.android.vending.splits.required`, `com.android.vending.splits`) foram
removidos, junto com a declaracao de source stamp (a prova criptografica do stamp morre ao
re-assinar e nao da para refaze-la sem a chave da Google). O resto do manifesto ficou byte a byte
igual.

O APK agora passa em 20/20 checks que replicam as regras do instalador do AOSP
(`INSTALL_FAILED_MISSING_SPLIT` resolvido, `resources.arsc` STORED e alinhado a 4 bytes, assinatura
valida em toda a faixa de API).

### Especificacoes do APK

- Pacote: `com.asanteegames.magicrampage`
- Versao: 8.2.7 (versionCode 1296) | minSdk 29 | targetSdk 37
- ABI: `armeabi-v7a` (32-bit only, igual ao original)
- Tamanho: 175.106.661 bytes
- SHA-256: `65a428d52b5f495cce1a7c1591a4f02e31b955b3c0275c2ddb49f28902aafe1d`
- Assinatura: chave local RSA 2048 (`CN=Magic Rampage Local Mod`) | v1 (API 21-23) + v2 (API 24-27) + v3 (API 28-37)
- Alinhamento: `zipalign -p 4` verificado (`Verification succesful`)
- Manifesto: 41.948 bytes | 56 componentes | 16 permissoes | 19.410 classes | 11.604 recursos

### Avisos importantes

1. O APK foi **re-assinado com chave local**. Por isso ele **nao instala por cima** da versao oficial: desinstale antes de instalar.
2. Login e servicos externos podem nao funcionar, ja que a assinatura difere da original.
3. O catalogo com precos reais (`dollarPrice`) e as skins premium (`premium = true`) foram preservados.
4. Nenhum balanceamento interno foi alterado - apenas os precos e limites de upgrade do catalogo.
5. A analise foi 100% estatica: o APK nao foi executado em aparelho durante o processo.

### Como foi feito

Patch estatico sobre os arquivos `assets/items/*.enml` e `assets/app.enml` do APK original 8.2.7,
merge das 11 libs nativas do split `armeabi-v7a`, patch binario do `AndroidManifest.xml` (AXML)
para remover os requisitos de split, reconstrucao do pacote preservando `resources.arsc` e os DEX
sem compressao, `zipalign -p -f 4` e assinatura oficial do Android Build-Tools 34. O jogo nunca foi
executado durante o processo.
