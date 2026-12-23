"""Turn accounts on: write public/config.js and allow the Supabase origin in every CSP.

Usage (run it yourself, the key is typed locally and never shown):
    python tools/set_supabase.py https://YOURPROJECT.supabase.co
Then paste the *publishable / anon* key when asked. NEVER the service_role / secret key.
    python tools/set_supabase.py --off      # accounts off again
"""
from __future__ import annotations

import base64
import getpass
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSP_FILES = ["public/index.html", "public/about.html", "public/legal.html", "public/_headers", "run_local.py"]
CONNECT = re.compile(r"connect-src 'self'[^;\"]*")


def set_csp(origin: str) -> None:
    for rel in CSP_FILES:
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as fh:
            s = fh.read()
        new = CONNECT.sub("connect-src 'self'" + (f" {origin}" if origin else ""), s)
        if new != s:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
        print(("updated " if new != s else "ok      ") + rel)


def write_config(url: str, key: str) -> None:
    path = os.path.join(ROOT, "public", "config.js")
    with open(path, encoding="utf-8") as fh:
        s = fh.read()
    s = re.sub(r"supabaseUrl: '[^']*'", f"supabaseUrl: '{url}'", s)
    s = re.sub(r"supabaseAnonKey: '[^']*'", f"supabaseAnonKey: '{key}'", s)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print("updated public/config.js")


def is_public_key(key: str) -> bool:
    if key.startswith("sb_publishable_"):
        return bool(re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]{10,}", key))
    if re.fullmatch(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", key):
        part = key.split(".")[1]
        try:
            claims = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
        except ValueError:
            return False
        return claims.get("role") == "anon"
    return False


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--off":
        write_config("", "")
        set_csp("")
        return 0
    if len(sys.argv) != 2 or not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", sys.argv[1]):
        print(__doc__)
        return 2
    key = getpass.getpass("Supabase publishable (anon) key: ").strip()
    if not is_public_key(key):
        print("Not a publishable/anon key (a secret or service_role key must never go on the site). Nothing changed.")
        return 2
    write_config(sys.argv[1], key)
    set_csp(sys.argv[1])
    print("Done. Bump ?v= in index.html if the site is already published.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
