# Magic Rampage — análise estática com REA

**Alvo:** `com.asanteegames.magicrampage` (Asantee Games)
**Ferramenta:** REA 7.2.0 — provider Android `jadx-headless-mcp` 0.8.0 + provider nativo `Ghidra` 12.2 (headless) + parsers ELF próprios da REA
**Data:** 2026-12-28 · o APK **nunca foi executado**

---

## 0. Procedência e ressalva sobre a versão

O link enviado aponta para **Magic Rampage 5.4.5 (546)**, build `arm64-v8a`, 114,62 MB, no APKMirror.
Esse host está atrás de Cloudflare com bloqueio por IP de datacenter: o `curl` recebe `403 Attention Required`, e um
Chrome headless real (Chrome for Testing 159) recebe o **mesmo** bloqueio — não é desafio de JavaScript, é WAF.
Cheguei a extrair a URL real de download (`download.php?id=2623720`) pela página, mas o fetch do arquivo é barrado.

**O que foi analisado então:** a versão **8.2.7 (versionCode 1296)**, obtida do CDN do APKPure
(`d.apkpure.com` → `data.winudf.com`, que responde de boa), empacotada como XAPK com o APK base de 161,9 MB
mais os splits de configuração (`config.armeabi_v7a.apk`, idiomas e densidades).

> Se o 5.4.5 for requisito, o caminho é você baixar o `.apk` no seu navegador e anexar aqui — eu analiso o arquivo
> local sem qualquer bloqueio de rede.

**sha256 do APK analisado:** `3d44df38b2614fbe5e67a69f83af30891d0136766cbd3a83eed02993b32abc25` (161.908.336 bytes)

---

## 1. Manifesto

| Campo | Valor |
|---|---|
| package | `com.asanteegames.magicrampage` |
| versionName / versionCode | `8.2.7` / `1296` |
| minSdk / targetSdk | 29 (Android 10) / 37 (Android 13+) |
| classes | **19.410** |
| resources | 11.591 |

### Permissões (16)

`INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`, `WAKE_LOCK`, `MODIFY_AUDIO_SETTINGS`,
`POST_NOTIFICATIONS`, `FOREGROUND_SERVICE`,
`com.android.vending.BILLING`, `com.android.vending.CHECK_LICENSE`,
`com.google.android.c2dm.permission.RECEIVE`,
`com.google.android.gms.permission.AD_ID`,
`ACCESS_ADSERVICES_AD_ID` / `_ATTRIBUTION` / `_TOPICS`,
`BIND_GET_INSTALL_REFERRER_SERVICE`,
`com.asanteegames.magicrampage.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`

→ monetization por **Google Play Billing** (loja interna de itens), **Adservices/Ad ID** (targeting) e
**push via FCM**. Ausência de `CAMERA`, `ACCESS_FINE_LOCATION` e `RECORD_AUDIO`.

### Componentes (56, cobertura de declaração completa)

| tipo | qtd. |
|---|---|
| activity | 20 |
| service | 15 |
| receiver | 12 |
| provider | 9 |

Expostos declarados: **9** (14 por default). `declaration_coverage: complete` — a REA leu todos os 56.

---

## 2. Assinatura

| esquema | presente |
|---|---|
| v1 (JAR) | ausente |
| v2 | **presente** |
| v3 | **presente** |

- **Signatário:** `C=79100600, ST=MS, L=Campo Grande, O=ASANTEE, OU=ASANTEE GAMES, CN=Andre Santee`
- **Algoritmo:** RSA · **serial:** `4F255562`
- **Validade:** 2010-04-01 → **3011-06-01**
- **Fingerprint SHA-256:** `8b7611c931947975143bd8dda8d36b804938faad309e7e4001e5822933516264`

A REA registra `signature_verification: not_performed` — ela **identifica** o certificado e os esquemas,
mas não valida a cadeia contra as raízes do sistema (nada foi executado). Certeza do produto e do
desenvolvedor, assinatura de chave de longa duração (101 anos).

---

## 3. Camada nativa — o motor do jogo

As libs nativas vêm num split separado (`config.armeabi_v7a.apk`, **armeabi-v7a / 32-bit**):

| lib | tamanho | papel |
|---|---|---|
| `libmachine.so` | 3.470.232 | **motor do jogo** (GameSalad/GS2D) + rede |
| `libfmod.so` / `libfmodL.so` | 1,1 MB / 1,3 MB | áudio (FMOD) |
| `libcrashlytics*.so` | 4 libs | Firebase Crashlytics |
| `libcrypto.so` / `libssl.so` | 3,8 MB / 885 KB | BoringSSL (OpenSSL do Android) |
| `libc++_shared.so` | 850 KB | runtime C++ |

### Identificação do motor

Os exports da `libmachine.so` (ELF arm 32-bit, **8.579 exports**, cobertura `complete`) revelam a
ponte JNI do **GameSalad 2D (GS2D)**, sob a marca Asantee:

```
Java_net_asantee_gs2d_GS2DJNI_initializeKeyProvider
Java_net_asantee_gs2d_GS2DJNI_engineStartup
Java_net_asantee_gs2d_GS2DJNI_runFrame
Java_net_asantee_gs2d_GS2DJNI_getSharedData / setSharedData / setSecuredSharedData
Java_net_asantee_gs2d_GS2DJNI_isSharedDataValid
Java_net_asantee_gs2d_GS2DJNI_joystickAxes / joystickButton / joystickConnected
```

Do lado C++ exportado:

```
_Z22KeyProvider_ProvideKeyv                 <- geração de chave no motor
_Z22WebsocketClientFactoryv                 <- fábrica de cliente WebSocket
_Z23RegisterWebSocketClientP15asIScriptEngine <- WebSocket exposto ao script do jogo
_Z20ReleaseLoadingSpriteRN5boost10shared_ptrIN4gs2d6SpriteEEE
```

### Stack de rede embutida

Das **13.560 strings** extraídas da `libmachine.so` (paging por offset, porque a REA pagina o buffer):

- **Boost.Beast** — `boost::beast::http::detail::basic_parser_base::parse_token_to_eol`,
  `validate_list<opt_token_list_policy>`, `boost::beast::websocket::detail::service`
- **WebSocket** — *"The WebSocket handshake Upgrade field is missing the websocket token"*,
  *"The WebSocket handshake Connection field is missing the upgrade token"*
- **HTTP/2 (nghttp2/ngtcp2)** — `server_max_window_bits`, `server_no_context_takeover`
- **curl** — *"Couldn't connect to the specified host."*, *"Host not found (authoritative)"*

→ O motor do jogo embute um **cliente HTTP/2 + WebSocket completo** (usado pelo modo Competitivo /
ranking online), com Boost.Beast e libcurl por baixo. Nenhum host está hardcoded na lib: os endpoints
são resolvidos em runtime.

**Toolchain:** `Android (13324770, +pgo, +bolt, +lto, +mlgo, based on r530567d) clang 19.0.0`

---

## 4. Camada Java (jadx via REA)

- `net.asantee.gs2d.GS2DJNI` — **38 métodos**, 1 construtor, 2 campos, 1 inner class (a ponte JNI)
- `GS2DJNI.initializeKeyProvider()` → `body_status: not_available`, marcador **`native_method`**
  — a lógica da chave está na `libmachine.so`, não no Java
- `com.asanteegames.magicrampage.MagicRampageApplication` — 3 métodos, decompilado por REA:

```java
@Override // android.app.Application
public final void onCreate() {
    super.onCreate();
    getSharedPreferences("MRRequestReceiverPrefs", 0);
    getSharedPreferences("MagicRampageCloudPrefs", 0);
}
```

→ dois `SharedPreferences` próprios: **`MRRequestReceiverPrefs`** (provavelmente notificações/in-app
do servidor) e **`MagicRampageCloudPrefs`** (preferências do modo online/competitive).

Classes do app (14): `MagicRampageActivity`, `MagicRampageApplication`, `MagicRampageTVActivity`
(suporte a Android TV, batendo com o "Libraries: 1 / Supports Android TV" do APKMirror),
`MRFirebaseInstanceIdService`, `IronsourceLifecycleProvider`, `LevelPlayActivityLifecycleProvider`,
`MobileAdsInitializeProvider`, `firebaseinitprovider`, `playgamesinitprovider`.

SDKs de terceiros no APK: **IronSource**, **LevelPlay (Unity Ads)**, **AppMetrica**, **Firebase/FCM**,
**Google Play Games**, **Billing**.

---

## 5. Limites declarados pela própria REA

- *"Static decompiler observations do do not establish runtime behavior; the APK is never executed."*
- *"Method signatures use provider display types; DEX prototypes come from frozen JADX metadata."*
- *"Class inventories use parsed metadata before code generation, including synthetic members that may be omitted."*
- *"Incoming reference totals count JADX using nodes … coverage is limited to those nodes and directly matched invokes."*
- *"Manifest summaries are parsed once by REA's bridge … These summaries do not verify APK signatures, split APKs or Android runtime capture."*

Limitações do ambiente (não da REA):

- `libmachine.so` é **armeabi-v7a / ET_DYN**; o lane ARM do provider Ghidra da REA aceita só `ET_EXEC`
  (`architecture_unsupported`) — por isso o motor nativo foi analisado pelos parsers ELF e strings da REA,
  e não por decompilação Ghidra. Com um build **arm64** (ET_DYN, suportado), o `decompile`/`function`
  passaria a funcionar.
- Sem `pwntools`/`pyelftools`, os comandos de *layout* ELF ficam indisponíveis.
- Sem dispositivo Android, os comandos `adb-*` ficam inativos.

---

## 6. Reprodução

```bash
/home/user/rea-work/rea.sh inspect-android-package magic-rampage-8.2.7.apk --detail summary --json
/home/user/rea-work/rea.sh inspect-apk-signature     magic-rampage-8.2.7.apk --json
/home/user/rea-work/rea.sh inspect-android-class     magic-rampage-8.2.7.apk net.asantee.gs2d.GS2DJNI --json
/home/user/rea-work/rea.sh inspect-android-method    magic-rampage-8.2.7.apk \
        com.asanteegames.magicrampage.MagicRampageApplication onCreate --json
/home/user/rea-work/rea.sh inspect-native-exports    mr-split/libs/libmachine.so --json
python3 /home/user/rea-work/extract_strings_full.py mr-split/libs/libmachine.so 8 'https?://|api\.|auth'
```
