"""Run Otsevo locally: refresh data now and every 15 minutes, serve the site on http://127.0.0.1:8080/.

    python run_local.py            (or double-click start.bat)
Stop with Ctrl+C. Standard library only.
"""
import functools
import http.server
import os
import subprocess
import sys
import threading
import time
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(ROOT, "public")
PORT = int(os.environ.get("PORT", "8080"))
EVERY = 15 * 60

HEADERS = {
    "Content-Security-Policy": "default-src 'self'; script-src 'self' https://challenges.cloudflare.com; frame-src https://challenges.cloudflare.com; style-src 'self'; img-src 'self' https://otsevo.goatcounter.com; font-src 'self'; "
                               "connect-src 'self' https://wggzxsxjokjauubuhrhi.supabase.co; object-src 'none'; base-uri 'none'; form-action 'none'; "
                               "frame-ancestors 'none'; require-trusted-types-for 'script'; trusted-types otsevo-captcha",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
}


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
                      ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".woff2": "font/woff2"}

    def end_headers(self):
        for k, v in HEADERS.items():
            self.send_header(k, v)
        if self.path.startswith("/data/") or self.path.split("?")[0].endswith((".html", ".js", ".css", "/")):
            self.send_header("Cache-Control", "no-cache")  # always revalidate code: no stale app.js after updates
        super().end_headers()

    server_version = "otsevo-dev"
    sys_version = ""

    def list_directory(self, path):  # no directory listings
        self.send_error(404)
        return None

    def send_head(self):
        if "\x00" in self.path or "%00" in self.path:
            self.send_error(400)
            return None
        return super().send_head()

    def log_message(self, *args):
        pass


def collect():
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "collector", "collect.py")], check=False)


def collect_loop():
    while True:
        time.sleep(EVERY)
        collect()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("Собираю данные из источников (около 20 секунд)...")
    collect()
    threading.Thread(target=collect_loop, daemon=True).start()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=PUBLIC))
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Отсево работает: {url}  (обновление каждые 15 минут, остановить: Ctrl+C)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("Остановлено.")
