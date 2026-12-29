# Analise REA — `magic-rampage.apk`

Gerado pela REA (Reverse Engineer Anything) 7.2.0 — analise estatica, o APK nunca e executado.

## Manifesto

- **package_name**: `com.asanteegames.magicrampage`
- **version_name**: `8.2.7`
- **version_code**: `1296`
- **min_sdk**: `29`
- **target_sdk**: `37`
- **permissoes** (16):
  - `com.google.android.gms.permission.AD_ID`
  - `android.permission.INTERNET`
  - `com.android.vending.BILLING`
  - `com.android.vending.CHECK_LICENSE`
  - `android.permission.WAKE_LOCK`
  - `android.permission.ACCESS_NETWORK_STATE`
  - `android.permission.MODIFY_AUDIO_SETTINGS`
  - `android.permission.ACCESS_WIFI_STATE`
  - `android.permission.ACCESS_ADSERVICES_AD_ID`
  - `android.permission.ACCESS_ADSERVICES_ATTRIBUTION`
  - `android.permission.ACCESS_ADSERVICES_TOPICS`
  - `com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE`
  - `android.permission.POST_NOTIFICATIONS`
  - `com.google.android.c2dm.permission.RECEIVE`
  - `android.permission.FOREGROUND_SERVICE`
  - `com.asanteegames.magicrampage.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`

## Assinatura

- sha256 do APK: `3d44df38b2614fbe5e67a69f83af30891d0136766cbd3a83eed02993b32abc25`
- tamanho: 161908336 bytes
- **v2**: presente
- **v3**: presente
- signatario: `C=79100600, ST=MS, L=Campo Grande, O=ASANTEE, OU=ASANTEE GAMES, CN=Andre Santee`
  - fingerprint sha256: `8b7611c931947975143bd8dda8d36b804938faad309e7e4001e5822933516264`
  - serial: `4F255562` | valido ate `3011-06-01T14:19:14.000Z`
  - algoritmo da chave: `rsa`

## Limites declarados pela propria REA

- Static decompiler observations do not establish runtime behavior; the APK is never executed.
- Method signatures use provider display types; DEX prototypes come from frozen JADX metadata. Display names may be aliases, and overload indices are local to this engine and artifact.
- Class inventories use parsed metadata before code generation, including synthetic members that may be omitted from decompiled source. Source positions remain unknown.
- Incoming reference totals count JADX using nodes. Direct invoke entries within a using method report raw DEX code-unit offsets and method indexes, but coverage is limited to those nodes and directly matched invokes; it does not establish every possible dynamic or reflective call site.
- Manifest summaries are parsed once by REA's bridge from the exact root AndroidManifest.xml resource, using namespace-aware XML attributes; decoded XML is retained. These summaries do not verify APK signatures, split APKs or Android runtime capture.

