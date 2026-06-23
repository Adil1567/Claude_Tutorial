# 📚 JWT Authentication & Authorization

> **Sources:**
> - https://www.vaadata.com/en/blog/jwt-json-web-token-vulnerabilities-common-attacks-and-security-best-practices/
> - https://www.apisec.ai/blog/jwt-security-vulnerabilities-prevention
> - https://clerk.com/blog/future-of-auth-stateless-and-stateful
> - https://www.openidentityplatform.org/blog/stateless-vs-stateful-authentication
> - RFC 7519 (JWT), RFC 7515 (JWS), RFC 7518 (JWA)

---

## 🗺️ Overview

### Authentication vs Authorization — the distinction that matters

```
Authentication → "Who are you?"         → Verifies IDENTITY
Authorization  → "What can you do?"     → Enforces PERMISSIONS

Flow:
  Client → [credentials] → Server → authenticate → issue token
  Client → [token] → Server → authorize → grant/deny resource
```

JWT handles **both**: identity is embedded in the payload (authentication),
and role/scope claims drive access decisions (authorization).

---

### JWT Structure: Token Anatomy

A JWT is three base64url-encoded segments joined by `.`:

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9
.eyJzdWIiOiJ1c2VyMTIzIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzUwMDAwMDAwLCJleHAiOjE3NTAwMDkwMDB9
.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c

└─────────────────────────────────────────────────────┘
 HEADER                  PAYLOAD              SIGNATURE
```

**Header (JOSE — JSON Object Signing & Encryption):**
```json
{
  "alg": "HS256",   // signing algorithm — HS256 | RS256 | ES256 | none (DANGER)
  "typ": "JWT"
}
```

**Payload (Claims):**
```json
{
  "sub": "user123",       // Registered: subject (user ID)
  "iss": "auth.app.com",  // Registered: issuer
  "aud": "api.app.com",   // Registered: audience
  "iat": 1750000000,      // Registered: issued at (Unix epoch)
  "exp": 1750009000,      // Registered: expiration
  "nbf": 1750000000,      // Registered: not before
  "jti": "uuid-v4",       // Registered: JWT ID (for revocation)
  "role": "admin",        // Private claim (developer-defined)
  "email_verified": true  // Private claim
}
```

> **Critical:** The payload is base64url-encoded, NOT encrypted. Anyone
> who intercepts the token can read every claim. Never put secrets,
> passwords, or PII directly in JWT payload without JWE (encrypted tokens).

**Signature:**
```
# Symmetric (HS256):
HMAC-SHA256(
  base64url(header) + "." + base64url(payload),
  secret_key
)

# Asymmetric (RS256):
RSA-SHA256(
  base64url(header) + "." + base64url(payload),
  private_key         ← only the auth server holds this
)
# verification uses public_key → services can verify without being able to forge
```

---

### 🔬 Cryptographic Mechanics — Step by Step

Understanding exactly what happens at the byte level removes all the mystery
from JWT security and makes the attack surface obvious.

#### Step 0 — base64url encoding

Base64url is standard base64 with two character substitutions and no padding:

```
Standard base64:  uses +, /, and = padding
base64url:        replaces + → -,  / → _,  strips = padding

Why: makes the output safe in URLs and HTTP headers without percent-encoding.
```

```python
import base64, json

def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def b64url_decode(s: str) -> bytes:
    # Re-add padding before decoding
    padding = 4 - len(s) % 4
    return base64.urlsafe_b64decode(s + "=" * (padding % 4))

# Example:
header = {"alg": "HS256", "typ": "JWT"}
encoded_header = b64url_encode(json.dumps(header, separators=(",", ":")).encode())
# → "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
```

The header and payload are **only encoded, not encrypted**. Decoding is
trivial without any key.

---

#### Step 1 — JWT Creation (Signing)

```
Input:  header dict, payload dict, secret/private key

1. Serialize header to compact JSON (no extra spaces):
   header_json = '{"alg":"HS256","typ":"JWT"}'

2. Serialize payload to compact JSON:
   payload_json = '{"sub":"user123","exp":1750009000,"iat":1750000000}'

3. base64url-encode both:
   H = base64url(header_json.encode("utf-8"))
   P = base64url(payload_json.encode("utf-8"))

4. Construct the signing input — this is what gets signed:
   signing_input = H + "." + P
   # e.g. "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyMTIzIi4uLn0"

5. Compute the signature over signing_input using the key
   (algorithm-specific — see below)

6. base64url-encode the raw signature bytes:
   S = base64url(signature_bytes)

7. Final JWT:
   token = H + "." + P + "." + S
```

```python
import hmac, hashlib, json, base64

def create_jwt_hs256(payload: dict, secret: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}

    H = b64url_encode(json.dumps(header, separators=(",",":")).encode())
    P = b64url_encode(json.dumps(payload, separators=(",",":")).encode())

    signing_input = f"{H}.{P}".encode("ascii")

    # HMAC-SHA256: one-way keyed hash over the signing input
    sig_bytes = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    S = b64url_encode(sig_bytes)

    return f"{H}.{P}.{S}"
```

---

#### Step 2 — JWT Verification

```
Input:  token string, key (secret or public key), expected claims

1. Split token on "." → [H, P, S]
   If not exactly 3 parts → reject immediately

2. Decode the header (no key needed — it's just base64url):
   header = json.loads(b64url_decode(H))

3. *** DO NOT trust header["alg"] — whitelist your own algorithm ***
   if header["alg"] not in ALLOWED_ALGORITHMS: raise error

4. Recompute the signature over the same signing_input:
   signing_input = (H + "." + P).encode("ascii")
   expected_sig  = compute_signature(signing_input, key, algorithm)

5. Compare signatures in constant time (prevent timing attacks):
   if not hmac.compare_digest(b64url_decode(S), expected_sig): raise error
   ↑ MUST be constant-time — byte-by-byte early-exit allows timing oracle attacks

6. Decode and validate claims:
   claims = json.loads(b64url_decode(P))
   now = int(time.time())

   if claims["exp"] <= now:          raise TokenExpiredError
   if claims.get("nbf", 0) > now:    raise TokenNotYetValidError
   if claims["iss"] != EXPECTED_ISS: raise InvalidIssuerError
   if claims["aud"] != EXPECTED_AUD: raise InvalidAudienceError

7. Return claims — only now are they trustworthy
```

```python
import hmac, time

def verify_jwt_hs256(token: str, secret: str, audience: str, issuer: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token")

    H, P, S = parts

    header = json.loads(b64url_decode(H))
    if header.get("alg") != "HS256":          # strict whitelist
        raise ValueError(f"Rejected algorithm: {header.get('alg')}")

    signing_input = f"{H}.{P}".encode("ascii")
    expected = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()

    # constant-time comparison — critical security detail
    if not hmac.compare_digest(b64url_decode(S), expected):
        raise ValueError("Invalid signature")

    claims = json.loads(b64url_decode(P))
    now = int(time.time())

    if claims.get("exp", 0) <= now:
        raise ValueError("Token expired")
    if claims.get("nbf", now) > now:
        raise ValueError("Token not yet valid")
    if claims.get("iss") != issuer:
        raise ValueError(f"Invalid issuer: {claims.get('iss')}")
    if claims.get("aud") != audience:
        raise ValueError(f"Invalid audience: {claims.get('aud')}")

    return claims
```

---

#### Algorithm Deep Dive: HS256 (HMAC-SHA256)

**What HMAC is:**

```
HMAC(key, message) = SHA256(
    (key XOR opad) || SHA256((key XOR ipad) || message)
)

opad = 0x5c repeated 64 times
ipad = 0x36 repeated 64 times
||   = byte concatenation

Simplified mental model:
  - SHA256 alone is NOT a MAC — it's length-extension-attackable
  - HMAC wraps SHA256 in a double-keyed construction that is provably secure
    as a PRF (pseudo-random function) if SHA256 is a PRF
```

**Properties:**
```
✅ Fast (native CPU instruction support for SHA256 on modern x86/ARM)
✅ Simple — one shared secret
❌ Shared secret: EVERYONE who can verify can also FORGE tokens
   → In microservices, every service knows the secret → compromise of one = all compromised
❌ Key rotation requires coordination across all services simultaneously
❌ No way to delegate verification without delegating forgery
```

**Key requirements for HS256:**
```
Minimum: 256 bits (32 bytes) — matches SHA256 output size
Recommended: 512 bits (64 bytes) — matches SHA256 block size exactly
MUST be: cryptographically random (os.urandom(64), NOT a password/phrase)

import secrets
SECRET = secrets.token_bytes(64)  # 512-bit secret
```

---

#### Algorithm Deep Dive: RS256 (RSA-SHA256 / RSASSA-PKCS1-v1_5)

**What RSA signing does:**

```
Key generation:
  p, q = two large primes (~1024 bits each for 2048-bit key)
  n = p × q                           (public modulus)
  e = 65537                           (public exponent, standard)
  d = modular_inverse(e, (p-1)(q-1)) (private exponent)

  Public key  = (n, e)  — safe to publish
  Private key = (n, d)  — auth server only, never shared

Signing (private key operation):
  1. Hash the signing_input:
     digest = SHA256(signing_input)         # 32 bytes

  2. Pad the digest (PKCS#1 v1.5 padding):
     padded = 0x00 0x01 [0xFF × padding] 0x00 [DigestInfo ASN.1 prefix] [digest]
     # total length = key size in bytes (256 bytes for 2048-bit key)

  3. RSA private key operation:
     signature_int = pow(padded_int, d, n)  # modular exponentiation with d
     signature_bytes = signature_int.to_bytes(256, "big")

Verification (public key operation):
  1. RSA public key operation (reverse):
     recovered_padded = pow(sig_int, e, n)  # modular exponentiation with e

  2. Strip PKCS#1 v1.5 padding → recover DigestInfo + digest

  3. Recompute: expected_digest = SHA256(signing_input)

  4. Compare: recovered_digest == expected_digest → valid
```

**Why this works (trapdoor function):**
```
pow(m, d, n) is trivially reversible if you know d:
  pow(pow(m, d, n), e, n) == m  (by Euler's theorem)

But computing d from (n, e) alone requires factoring n = p × q
Factoring a 2048-bit n is computationally infeasible with known algorithms.
```

**Properties:**
```
✅ Services only need the PUBLIC key to verify → can't forge tokens
✅ Compromise of a verifying service doesn't compromise token issuance
✅ Key distribution via JWKS endpoint (services auto-fetch public keys)
✅ Enables zero-downtime key rotation (publish new key, rotate gracefully)
❌ ~6× slower than HS256 for signing (but verification is fast)
❌ Key management complexity (need PKI or at least key rotation process)
❌ Larger keys (2048–4096 bit) vs 256-bit HMAC secret
```

---

#### Algorithm Deep Dive: ES256 (ECDSA P-256 with SHA-256)

```
Same asymmetric trust model as RS256 (private signs, public verifies)
but uses Elliptic Curve Discrete Logarithm instead of integer factoring.

Key sizes:
  RS256: 2048-bit key → 256-byte signature
  ES256:  256-bit key →  64-byte signature   ← same security level, much smaller

Why ES256 is preferred for modern systems:
  - Smaller tokens (64-byte sig vs 256-byte sig → ~150 bytes difference in JWT)
  - Faster key generation and signing
  - Same asymmetric properties as RS256
  - P-256 curve is widely supported and NIST-approved

from cryptography.hazmat.primitives.asymmetric.ec import (
    SECP256R1, generate_private_key, ECDSA
)
from cryptography.hazmat.primitives.hashes import SHA256

private_key = generate_private_key(SECP256R1())
public_key  = private_key.public_key()

# Sign
signature = private_key.sign(signing_input, ECDSA(SHA256()))

# Verify
public_key.verify(signature, signing_input, ECDSA(SHA256()))
# raises InvalidSignature if tampered
```

---

#### Algorithm Comparison Summary

```
┌──────────┬────────────┬─────────────────┬──────────────┬──────────────┬─────────────────────────┐
│ Algorithm│ Key type   │ Who can forge?  │ Sig size     │ Speed        │ Best for                │
├──────────┼────────────┼─────────────────┼──────────────┼──────────────┼─────────────────────────┤
│ HS256    │ Symmetric  │ Anyone w/ secret│ 32 bytes     │ Very fast    │ Single-server, internal │
│ RS256    │ Asymmetric │ Private key only│ 256 bytes    │ Moderate     │ Microservices, legacy   │
│ ES256    │ Asymmetric │ Private key only│ 64 bytes     │ Fast         │ Microservices, mobile   │
│ RS512    │ Asymmetric │ Private key only│ 512 bytes    │ Slower       │ When 512-bit hash needed│
│ none     │ None       │ Anyone          │ 0 bytes      │ —            │ NEVER in production     │
└──────────┴────────────┴─────────────────┴──────────────┴──────────────┴─────────────────────────┘
```

**Decision rule:**
```
Single service, no microservices, server controls all verification?
  → HS256 is fine (keep the secret out of VCS, rotate every 90 days)

Multiple services / third-party verification / zero-trust architecture?
  → ES256 (preferred) or RS256
  → Publish public key at /.well-known/jwks.json
  → Auth server alone holds the private key
```

---

```
JWS (JSON Web Signature)   — signs but does NOT encrypt payload
  └── base64(header).base64(payload).signature
  └── Anyone can READ the payload; integrity is guaranteed by signature
  └── Most common form (what people mean when they say "JWT")

JWE (JSON Web Encryption)  — encrypts the payload
  └── payload is ciphertext; only holder of decryption key can read it
  └── Used when claims contain sensitive data
```

---

### Full Authentication/Authorization Flow

```
┌─────────┐  POST /login                ┌─────────────┐
│  Client │ ───────────────────────────► │  Auth Server│
│         │  {user, pass}               │             │
│         │ ◄─────────────────────────── │  validates  │
│         │  access_token (JWT, 15min)  │  credentials│
│         │  refresh_token (opaque/JWT) │             │
└─────────┘  [HttpOnly cookie / memory] └─────────────┘
     │
     │  GET /api/orders
     │  Authorization: Bearer <access_token>
     ▼
┌─────────────┐
│  Resource   │  1. Decode header → get alg
│  Server     │  2. Verify signature with whitelisted algorithm
│  (API)      │  3. Validate: exp > now, iss == expected, aud == this service
│             │  4. Extract claims → check role/scope
│             │  5. Grant or deny
└─────────────┘

Token refresh (before access_token expires):
  Client → POST /auth/refresh (refresh_token)
  Auth Server → check refresh_token validity (stateful lookup)
               → issue new access_token + rotate refresh_token
               → mark old refresh_token as used (theft detection)
```

---

## 🔑 Stateful vs Stateless Authentication

This is the central architectural trade-off, not just a JWT concept.

### HTTP Session (Stateful)

```
Login:
  Server creates session → stores {userId, roles, ...} in DB/Redis
  Returns:  Set-Cookie: sessionId=abc123; HttpOnly; Secure

Per request:
  Browser → Cookie: sessionId=abc123
  Server  → DB lookup: SELECT * FROM sessions WHERE id='abc123'
           → session valid? → serve request

Revocation: DELETE FROM sessions WHERE id='abc123' → instant effect
```

**Properties:**
| Property | Value |
|---|---|
| Per-request DB cost | ~10–20ms |
| Session revocation | Immediate |
| Scale complexity | Requires shared session store (Redis/DB) across instances |
| Token size | Small (just an ID) |
| Horizontal scaling | Needs sticky sessions OR centralized session store |

### JWT (Stateless)

```
Login:
  Server signs JWT with all necessary claims → returns token
  Client stores token (memory, HttpOnly cookie)

Per request:
  Client → Authorization: Bearer <jwt>
  Server → verify HMAC/RSA signature (CPU-only, <1ms)
           → check exp, iss, aud claims
           → NO DB lookup → serve request

Revocation: ❌ Can't revoke before exp without introducing state
           → must either wait for exp OR maintain a blocklist (Redis)
```

**Properties:**
| Property | Value |
|---|---|
| Per-request cost | <1ms (cryptographic verification only) |
| Session revocation | Not native; requires blocklist (adds state back) |
| Scale complexity | None — any server with the key can verify |
| Token size | 300–1000+ bytes depending on payload |
| Horizontal scaling | Trivial — stateless by design |

### The Real Trade-off Table

| | **HTTP Session** | **JWT (stateless)** |
|---|---|---|
| Revoke session immediately | ✅ | ❌ (need blocklist) |
| Stale data risk | Low (server controls state) | High (claims baked in at issue time) |
| DB hit per request | Yes (10–20ms) | No (<1ms) |
| Horizontal scale | Needs shared store | Trivial |
| Token size | Tiny (ID only) | Larger (carries all claims) |
| SSO/Microservices | Complex (shared session store) | Natural (verify anywhere with public key) |
| Sensitive claim exposure | Never leaves server | In token (readable if not JWE) |

### The Hybrid Pattern (Production Best Practice)

Clerk's production approach (and what most serious auth systems use):

```
Access Token:  JWT, 5–15 min expiry   → stateless verification on every API call
Refresh Token: opaque/long-lived      → stateful DB lookup ONLY on refresh

Result:
  - Revocation works within [access token TTL] seconds (not immediately, not never)
  - The vast majority of requests (99%+) hit no DB
  - Compromise window is bounded by the access token lifetime
```

```
Access token  TTL:  5–15 min  (short — limits compromise window)
Refresh token TTL:  7–30 days (long — drives UX)
Refresh token rotation: on every use + detect reuse → revoke all sessions on theft
```

---

## 🔐 Security Concerns & Best Practices

### Vulnerability Matrix

| Attack | Severity | Root Cause |
|---|---|---|
| `alg: none` bypass | Critical | Library accepts unsigned tokens |
| Algorithm confusion (RS256→HS256) | Critical | Server doesn't whitelist algorithm |
| jwk header injection | Critical | Server trusts client-supplied public key |
| jku SSRF/injection | Critical | Server fetches attacker-controlled JWKS URL |
| kid path traversal / SQLi | High | `kid` param used unsanitized in file/DB lookup |
| Weak HS256 secret (brute force) | High | Short/dictionary secrets |
| Missing signature verification | Critical | Dev forgot to enable verify in library |
| localStorage storage | High | XSS can steal token |
| Missing `exp` validation | High | Tokens valid forever |
| Missing `aud` validation | Medium | Token from service A works on service B |
| Sensitive data in payload | Medium | Payload is base64, not encrypted |

---

### Attack Deep Dives

**1. `alg: none` — signature stripping**
```
Original JWT header:  {"alg": "HS256", "typ": "JWT"}
Attacker modifies to: {"alg": "none",  "typ": "JWT"}

Then removes the signature (keeps the trailing dot):
  forged_jwt = base64(header) + "." + base64(modified_payload) + "."

Vulnerable libraries that don't whitelist algorithms accept this as valid.
Bypass variants: "None", "NONE", "nOnE" — never use a blacklist.
```

**2. Algorithm Confusion (RS256 → HS256)**
```
Server setup: sign with private key (RS256), verify with public key
Attack:
  Attacker obtains public key (from /.well-known/jwks.json or TLS cert)
  Changes header: {"alg": "HS256"}
  Signs the forged JWT with: HMAC-SHA256(payload, public_key_as_secret)
  
Server verifies HS256 using its "key" which it assumes is the RSA public key
→ Accepts the forged token ← complete auth bypass
```

**3. `jwk` header injection**
```json
{
  "alg": "RS256",
  "typ": "JWT",
  "jwk": {                    ← attacker-controlled public key
    "kty": "RSA",
    "e": "AQAB",
    "kid": "attacker-kid",
    "n": "<attacker public modulus>"
  },
  "kid": "attacker-kid"
}
```
Attacker signs with their own private key. Server fetches key from `jwk` header
and verifies successfully → privilege escalation to any user/role.

**4. `kid` path traversal**
```
kid: "../../../../dev/null"
→ Server reads /dev/null (empty), uses empty string as HMAC secret
→ Attacker signs JWT with empty secret → valid

kid: "key' UNION SELECT 'known-secret'--"  ← SQL injection variant
```

---

### Secure Implementation Checklist

**Algorithm hardening:**
```python
# Python (PyJWT) — ALWAYS whitelist, never trust the header
import jwt

payload = jwt.decode(
    token,
    public_key,
    algorithms=["RS256"],          # explicit whitelist — never pass algorithms=None
    audience="https://api.app.com",
    issuer="https://auth.app.com",
    options={
        "verify_signature": True,
        "verify_exp": True,
        "require": ["exp", "iat", "sub", "jti"]
    }
)
```

```javascript
// Node.js (jsonwebtoken)
const payload = jwt.verify(token, publicKey, {
  algorithms: ["RS256"],           // never trust token's alg field
  audience: "https://api.app.com",
  issuer: "https://auth.app.com",
  clockTolerance: 30               // 30s clock skew tolerance
});
```

**Token storage:**
```javascript
// Express — set token in HttpOnly cookie
res.cookie("accessToken", jwt, {
  httpOnly: true,    // JS cannot read (XSS protection)
  secure: true,      // HTTPS only
  sameSite: "strict",// CSRF protection
  maxAge: 900_000,   // 15 minutes in ms
  path: "/api"
});

// Never do this:
localStorage.setItem("token", jwt);   // XSS steals it instantly
sessionStorage.setItem("token", jwt); // same problem
```

**Token revocation with Redis + jti:**
```python
import redis
import uuid

r = redis.Redis()

def issue_token(user_id: str) -> str:
    jti = str(uuid.uuid4())
    payload = {
        "sub": user_id,
        "jti": jti,
        "exp": int(time.time()) + 900,  # 15 min
        "iat": int(time.time()),
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm="RS256")

def verify_token(token: str) -> dict:
    payload = jwt.decode(token, PUBLIC_KEY, algorithms=["RS256"], ...)
    
    # Check revocation list
    if r.get(f"revoked:{payload['jti']}"):
        raise ValueError("Token revoked")
    
    return payload

def revoke_token(jti: str, exp: int):
    ttl = exp - int(time.time())
    if ttl > 0:
        r.setex(f"revoked:{jti}", ttl, "1")
```

**Refresh token rotation with theft detection:**
```python
def refresh_access_token(refresh_token: str):
    decoded = jwt.decode(refresh_token, SECRET, algorithms=["HS256"])
    jti = decoded["jti"]
    
    # Was this token already rotated? → theft detected
    if r.get(f"rotated:{jti}"):
        # Revoke ALL user sessions
        revoke_all_sessions(decoded["sub"])
        raise SecurityError("Refresh token reuse detected — possible theft")
    
    # Mark old refresh token as rotated
    r.setex(f"rotated:{jti}", 30 * 86400, "1")  # 30 days TTL
    
    # Issue new pair
    new_access = issue_access_token(decoded["sub"])
    new_refresh = issue_refresh_token(decoded["sub"])
    return new_access, new_refresh
```

**RS256 key generation (production):**
```python
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048          # minimum; prefer 4096 for long-lived keys
)

# Save private key (auth server only, never share)
private_pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)

# Publish public key (JWKS endpoint, all services can verify)
public_pem = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
)
```

**JWKS endpoint with rotation support:**
```python
# Auth server exposes two keys during rotation: current + previous
@app.get("/.well-known/jwks.json")
def jwks():
    return {
        "keys": [
            {
                "kid": "2026-06-primary",
                "kty": "RSA", "use": "sig", "alg": "RS256",
                "n": current_key_n, "e": "AQAB"
            },
            {
                "kid": "2026-05-rotating",   # Keep 24–48h grace period
                "kty": "RSA", "use": "sig", "alg": "RS256",
                "n": previous_key_n, "e": "AQAB"
            }
        ]
    }

# Consuming service: cache JWKS for 1h (not 24h — delays rotation)
# Select key by matching kid from token header → verify
```

---

### Token Lifetime Guidelines

| App Type | Access Token TTL | Refresh Token TTL |
|---|---|---|
| Banking / Financial | 5–10 min | 7 days |
| Healthcare (HIPAA) | 10–15 min | 14 days |
| Enterprise SaaS | 15–60 min | 90 days |
| Consumer Social | 1–2 hours | 365 days |

Short-lived access tokens bound the compromise window. Refresh tokens drive
the UX (staying logged in). The access/refresh split is the right abstraction.

---

## 🧠 Quiz

**Q1.** A JWT with `"alg": "RS256"` is signed by the auth server's private key.
An attacker changes the header to `"alg": "HS256"` and re-signs using the
server's public key as the HMAC secret. What is necessary on the server side
for this attack to succeed?

- A) The server must not validate the `exp` claim
- B) The server must use the same key object for both RS256 and HS256 verification without whitelisting the algorithm
- C) The attacker must know the private key
- D) The payload must contain an `isAdmin` claim

**Answer: B** — The attack works only when the server passes its RSA key object into the verify function and trusts the `alg` field from the token header. An explicit `algorithms=["RS256"]` whitelist prevents this entirely regardless of what the token header says.

---

**Q2.** You store JWTs in `localStorage` on the frontend. A third-party analytics
script you include gets compromised and runs `document.cookie` but finds nothing.
Are your JWTs safe?

**Answer:** No. `localStorage` is accessible via `document.localStorage` (not cookies), so the compromised script runs `localStorage.getItem("token")` and exfiltrates the JWT. HttpOnly cookies are the correct defense — they're inaccessible to JavaScript entirely.

---

**Q3.** Your API issues JWTs with a 30-day expiry and no refresh token mechanism.
A user's token is compromised. What are your mitigation options and their
trade-offs?

**Answer:**
- **Option A: Token blocklist (Redis)** — Store the `jti` of compromised tokens with TTL = remaining token lifetime. Adds a Redis lookup on every request (re-introduces state). Correct approach for immediate revocation.
- **Option B: Rotate signing key** — Immediately invalidates ALL issued tokens (scorched earth). All users get logged out. Only viable in catastrophic breach scenarios.
- **Option C: Wait for expiry** — Zero engineering cost, but user is compromised for up to 30 days. Unacceptable.

The real lesson: 30-day access tokens are architecturally broken. Use 15-min access + 30-day refresh with rotation.

---

**Q4.** A developer implements JWT verification as:
```python
header = base64url_decode(token.split(".")[0])
payload = base64url_decode(token.split(".")[1])
alg = json.loads(header)["alg"]
jwt.decode(token, SECRET, algorithms=[alg])  # ← passes alg from token header
```
What is the critical flaw and how would you exploit it?

**Answer:** The algorithm is read from the untrusted token header and passed directly to the decoder. An attacker:
1. Changes `alg` to `"none"` → sends `header.payload.` (no signature) → library accepts as valid
2. Changes `alg` to `"HS256"` if the secret is also used for RS256 → confusion attack

Fix: hardcode `algorithms=["RS256"]` (or whatever your policy is). Never derive the algorithm from the token itself.

---

**Q5.** What is the `aud` (audience) claim for, and what concrete attack does missing `aud` validation enable?

**Answer:** `aud` declares which service(s) the token is intended for. Without it, a valid token issued for `service-A` can be replayed against `service-B`. In a microservices architecture where all services share the same signing key or trust the same JWKS, this enables cross-service privilege escalation: an attacker obtains a low-privilege token for one service and reuses it to call a higher-privilege endpoint on another. Each service must check `aud == "my-service-identifier"` before trusting any claims.

---

## 🛠️ Practice Tasks

### Task 1 — Exploit and Fix `alg: none`

**Setup:** Write a minimal FastAPI (or Flask) app that:
- `POST /login` → returns a HS256 JWT
- `GET /admin` → verifies the JWT and returns `{"secret": "admin-data"}`

**Challenge:**
1. Forge a JWT with `"alg": "none"` and `"role": "admin"` in the payload
2. Confirm the endpoint accepts it (if you implement it naively with `algorithms=None`)
3. Fix the implementation with an explicit whitelist
4. Confirm the forged token is now rejected with 401

**Success criterion:** The fixed `/admin` endpoint rejects any token with `alg` not in `["HS256"]` with a 401, including `none`, `None`, `NONE`.

---

### Task 2 — Implement Refresh Token Rotation with Theft Detection

**Challenge:** Implement a complete token lifecycle using PyJWT + Redis:

```
POST /login     → issue access_token (15min) + refresh_token (7d, stored HttpOnly)
POST /refresh   → rotate refresh_token, detect reuse
POST /logout    → revoke current refresh_token
GET  /protected → validate access_token with full claims verification
```

Requirements:
- `jti` in all tokens (uuid4)
- Refresh token reuse → revoke ALL user sessions + return 401
- Access token: RS256 with 2048-bit key pair
- Refresh token: HS256 with 256-bit secret (different secret, different purpose)

**Success criterion:** Write a test that:
1. Logs in → gets access + refresh tokens
2. Uses refresh → gets new tokens
3. Replays the OLD refresh token → server detects reuse, revokes all sessions, returns 401
4. Old access token is now also rejected (because all sessions revoked)

---

### Task 3 — Build a JWKS Endpoint with Key Rotation

**Challenge:** Implement key rotation without downtime:

1. Auth server exposes `GET /.well-known/jwks.json` with two keys: `current` and `previous`
2. Issue new tokens signed with `current` key (kid = "v2")
3. Client verifies by: decode header → extract `kid` → find matching key in JWKS → verify
4. Rotate: add `v3` as current, demote `v2` to previous, remove `v1` entirely
5. Tokens signed with `v2` must still verify during rotation

**Implementation hint:** Use the `jwcrypto` or `python-jose` library to serialize RSA keys to JWK format.

**Success criterion:** A token issued with `kid=v2` before rotation is still valid after rotation completes (because `v2` is still in the JWKS as `previous`). A token with `kid=v1` (removed) is rejected with a clear key-not-found error.
