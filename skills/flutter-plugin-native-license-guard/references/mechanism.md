# The C core: API, obfuscation, request, verdict, watchdog

The core is a dependency-free C file plus a header. It exposes a small function table
and keeps everything sensitive inside. Names below are placeholders (`<core>`, etc.).

## Public API (header)

Export only these under `-fvisibility=hidden`; mark each
`__attribute__((visibility("default")))` (call it `CORE_API`). Everything else
(`static`) stays hidden.

```c
/* Build the POST url + body from the site origin and purchase code.
 * Returns 1 on success (both buffers filled, NUL-terminated), 0 otherwise. */
CORE_API int  core_rq(const char *origin, const char *key,
                      char *urlOut, int urlCap, char *bodyOut, int bodyCap);

/* Evaluate the server response. 0 = ok, 1 = must-block (msgOut filled). */
CORE_API int  core_ev(int httpCode, const char *body, char *msgOut, int msgCap);

/* Evaluate AND, when the verdict is block, terminate — inside the binary so the
 * caller cannot skip the decision. */
CORE_API void core_chk(int httpCode, const char *body);

/* Handshake: mark that the Dart->native path executed (disarms the watchdog). */
CORE_API void core_hs(void);

/* Arm the watchdog: if core_hs() is not seen within graceSeconds, block.
 * Idempotent; safe to call more than once. graceSeconds <= 0 uses the default. */
CORE_API void core_arm(int graceSeconds);

/* Block immediately (hard crash) with msg, or the default when msg is NULL. */
CORE_API void core_blk(const char *msg);
```

Design rule: the only thing that acts on the verdict is `core_chk`/`core_blk`, and they
`abort()` from inside the binary. There is deliberately **no** function that returns the
verdict for the host language to branch on — that branch would be the thing a cracker
deletes.

## Secret obfuscation (rolling XOR)

Store each secret as a byte table XORed with a short rolling key. Decode into a local
buffer only when needed; never keep a plaintext copy.

```c
static const unsigned char LK[] = { /* short key, e.g. 5 bytes */ };
#define LK_N 5
static const unsigned char S_EP[]  = { /* endpoint bytes  */ };   /* + length */
static const unsigned char S_TOK[] = { /* auth token bytes */ };
/* also: field names (p1/p2/p3), default block message, the JSON key "message" */

static int dec(const unsigned char *src, int n, char *out, int cap) {
    if (cap <= n) return 0;
    for (int i = 0; i < n; i++) out[i] = (char)(src[i] ^ LK[i % LK_N]);
    out[n] = '\0';
    return n;
}
```

Why: plaintext string literals in a binary are dumped by `strings`. XOR tables are not.
It is obfuscation, not encryption — enough to stop casual extraction, paired with the
debug-only gating and the watchdog. **The encoder** (host script that turns a plaintext
secret + key into the byte table) stays in the private repo; rotate the key per secret
set. The real tables are never copied outside that repo.

## Building the request

`core_rq` decodes the endpoint and token, percent-encodes the two dynamic inputs
(the site origin and the purchase code) with a tiny `unreserved()`/`form_enc()` pair
(RFC 3986 unreserved set, uppercase hex), and assembles a url-encoded body:

```
<p1>=<origin>&<p2>=<key>&<p3>=<token>
```

Everything is bounded (`app()` checks remaining capacity before each `memcpy`). The
field names `p1/p2/p3` and the token are themselves decoded from XOR tables, so the body
format is not visible in the source either.

## Evaluating the verdict

```c
CORE_API int core_ev(int httpCode, const char *body, char *msgOut, int msgCap) {
    if (httpCode == 403) {                 /* server's "not licensed" */
        if (!json_msg(body, msgOut, msgCap))   /* pull {"message":"..."} */
            dec(S_MSG, S_MSG_N, msgOut, msgCap); /* fall back to default */
        return 1;                          /* must block */
    }
    return 0;                              /* anything else: ok */
}
```

`json_msg` is a minimal, dependency-free scan for `{"message":"..."}` (find the decoded
key, skip `:` and quotes, copy until the closing quote, handle `\` escapes). Good enough
for a flat body; no JSON library is linked. Treat only `403` as the block signal so a
network error or 5xx does not crash a developer who is briefly offline — those are
handled by the watchdog instead.

## Block + watchdog

```c
static _Atomic int g_hs = 0;      /* handshake seen */
static _Atomic int g_armed = 0;   /* watchdog started */
static int g_grace = 60;          /* default seconds */

CORE_API void core_hs(void) { g_hs = 1; }           /* permanent, once */

CORE_API void core_blk(const char *msg) {
    /* Android: __android_log_write(ERROR, "<tag>", m); else fprintf(stderr,...) */
    abort();                                         /* hard crash */
}

static void *wd_run(void *arg) {
    int left = g_grace;
    while (left > 0 && !g_hs) { sleep(1); left--; }
    if (!g_hs) core_blk(NULL);
    return NULL;
}

CORE_API void core_arm(int graceSeconds) {
    int expected = 0;
    if (!atomic_compare_exchange_strong(&g_armed, &expected, 1)) return; /* once */
    if (graceSeconds > 0) g_grace = graceSeconds;
    pthread_t t;
    if (pthread_create(&t, NULL, wd_run, NULL) == 0) pthread_detach(t);
}
```

Key properties:

- **Handshake is permanent and set before any network.** `resolve()` calls `core_hs()`
  first, so the watchdog is defused by the first `resolve` regardless of the network
  result. Offline still defuses.
- **At most one watchdog thread**, via the atomic test-and-set on `g_armed`.
- **The watchdog only bites a build that makes zero network calls** for `grace` seconds
  — i.e. a build where the Dart→native path was stripped out.

## Build flags

Android (per ABI, NDK clang, API floor 21):

```
-O2 -fPIC -fvisibility=hidden -shared \
  -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,-s \
  -I<src> <src>/core.c <src>/core_jni.c -llog -o <out>/<abi>/lib<core>.so
```

Build all of `arm64-v8a armeabi-v7a x86_64 x86` into `android/src/main/jniLibs/<abi>/`.

iOS (static lib → xcframework, min 13.0):

```
clang -O2 -fPIC -fvisibility=hidden -I<src> -target <triple> -isysroot <sdk> \
  -c core.c -o core.o ; ar rcs lib<core>.a core.o
# device arm64; simulator arm64 + x86_64 lipo'd into one; then:
xcodebuild -create-xcframework -library <dev>.a -headers <hdr> \
  -library <sim-fat>.a -headers <hdr> -output <core>.xcframework
```

`<hdr>` holds `core.h` plus a `module.modulemap` (`module <core> { header "core.h" export * }`).
