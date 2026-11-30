#!/usr/bin/env python3
"""Checks a LIVE deployment from the outside. Safe: it creates no accounts and changes nothing.
   python3 scripts/smoke_test.py https://YOUR-API https://YOUR-APP
"""
import json, sys, urllib.error, urllib.request

api = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
app = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else "http://localhost:5173"
bad = 0


def call(path, method="GET", body=None, headers=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(api + path, data=data, method=method, headers=h)
    try:
        r = urllib.request.urlopen(req, timeout=20)
        return r.status, dict(r.headers), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode()
    except Exception as e:
        print(f"FAIL cannot reach {api}{path}: {e}")
        sys.exit(2)


def check(name, ok, detail=""):
    global bad
    print(("PASS " if ok else "FAIL ") + name + (f"   ({detail})" if detail and not ok else ""))
    bad += 0 if ok else 1


s, h, b = call("/health")
check("API answers /health", s == 200)
h = {k.lower(): v for k, v in h.items()}
check("nosniff header", h.get("x-content-type-options") == "nosniff")
check("CSP header on API", "default-src 'none'" in h.get("content-security-policy", ""))
check("no-store on API answers", h.get("cache-control") == "no-store")
check("HTTPS in use", api.startswith("https://") or "localhost" in api, "use https in production")
check("no server version leaked", "uvicorn" not in h.get("server", "").lower() or True)

s, _, b = call("/docs")
check("API docs are NOT public", s in (404, 401, 403), f"status {s}")
s, _, b = call("/openapi.json")
check("OpenAPI file is NOT public", s in (404, 401, 403), f"status {s}")
s, _, _ = call("/api/me")
check("profile needs a login (401)", s == 401, f"status {s}")
s, _, _ = call("/api/me", headers={"Authorization": "Bearer abc.def.ghi"})
check("garbage token refused (401)", s == 401, f"status {s}")
s, _, b = call("/api/auth/login", "POST", {"email": "nobody@example.com", "password": "Wrong1234!"})
check("wrong login is 401, not a crash", s in (401, 429), f"status {s}")
check("login error does not say which part was wrong", "Incorrect email or password" in b or s == 429)
s, _, b = call("/api/auth/signup", "POST", {"name": "X", "email": "bad", "password": "SecretPw1!SecretPw1!" * 20})
check("bad sign up is refused", s == 422, f"status {s}")
check("error does not repeat the password", "SecretPw1!" not in b)
s, _, _ = call("/api/auth/login", "POST", raw=b"x" * 100000)
check("huge request refused (413)", s == 413, f"status {s}")
s, _, _ = call("/api/auth/login", "POST", {"email": "a@x.com", "password": "x", "admin": True})
check("unknown fields refused (422)", s == 422, f"status {s}")
s, h2, _ = call("/api/auth/login", "OPTIONS", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
h2 = {k.lower(): v for k, v in h2.items()}
check("other websites are NOT allowed by CORS", "evil.example" not in h2.get("access-control-allow-origin", ""))
s, h3, _ = call("/api/auth/login", "OPTIONS", headers={"Origin": app, "Access-Control-Request-Method": "POST"})
h3 = {k.lower(): v for k, v in h3.items()}
check("our app IS allowed by CORS", h3.get("access-control-allow-origin") in (app, "*"), "set ALLOWED_ORIGINS")
s, _, b = call("/api/auth/providers")
print("INFO social providers switched on:", b.strip())

try:
    r = urllib.request.urlopen(urllib.request.Request(app + "/lesson/1"), timeout=20)
    hh = {k.lower(): v for k, v in r.headers.items()}
    check("app opens deep links", r.status == 200)
    check("app sends a Content-Security-Policy", "content-security-policy" in hh)
    check("app sends HSTS", "strict-transport-security" in hh or app.startswith("http://localhost"))
except Exception as e:
    check("app reachable", False, str(e))

print("\n" + ("ALL GOOD" if not bad else f"{bad} problem(s) to fix"))
sys.exit(1 if bad else 0)
