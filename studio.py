#!/usr/bin/env python3
"""Optional local UI for the existing Excel utilities. Run python3 studio.py."""
import argparse
import base64
import binascii
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import secrets
import sys
import tempfile
import threading
import webbrowser
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
for skill in ("just-this", "messy-excel"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

MAX_FILE = 10 * 1024 * 1024
MAX_BODY = 28 * 1024 * 1024
MAX_ROWS = 5000


class InputError(ValueError):
    """A short, fixed error code for the bilingual interface."""


def write_workbook(value, path):
    if not isinstance(value, str) or not value:
        raise InputError("files")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise InputError("workbook") from None
    if len(raw) > MAX_FILE:
        raise InputError("size")
    path.write_bytes(raw)


def audit(data, folder):
    from compare import compare, parse_policy
    before, after = folder / "before.xlsx", folder / "after.xlsx"
    write_workbook(data.get("before"), before)
    write_workbook(data.get("after"), after)
    policy = data.get("policy")
    if type(data.get("hide", False)) is not bool:
        raise InputError("input")
    if policy is not None:
        # This UI only builds one bounded font rule. Keep the full policy API in the CLI.
        if (not isinstance(policy, dict) or set(policy) != {"expect"}
                or not isinstance(policy["expect"], list) or len(policy["expect"]) != 1):
            raise InputError("policy")
        rule = policy["expect"][0]
        if (not isinstance(rule, dict) or set(rule) != {"sheet", "range", "field", "equals"}
                or rule["field"] != "font.name"
                or not all(isinstance(v, str) and 0 < len(v) <= 128 for v in rule.values())):
            raise InputError("policy")
        try:
            parse_policy(policy, {rule["sheet"]})
        except ValueError:
            raise InputError("policy") from None
    try:
        return compare(before, after, policy=policy, hide_values=data.get("hide", False), limit=100)
    except ValueError as exc:
        if "use an existing sheet name" in str(exc):
            raise InputError("sheet") from None
        raise InputError("workbook") from None


def pack_files(folder, names):
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(folder / name, name)
    return base64.b64encode(output.getvalue()).decode("ascii")


def run_example(data, folder):
    from tools.demo import build_demo
    from compare import compare
    if data:
        raise InputError("input")
    build_demo(folder)
    policy = json.loads((ROOT / "examples/font-only.json").read_text(encoding="utf-8"))
    result = compare(folder / "before.xlsx", folder / "drift.xlsx", policy=policy, limit=100)
    return {"report": result, "archive": pack_files(folder, ("before.xlsx", "correct.xlsx", "drift.xlsx"))}


def make_pack(data, folder):
    from generate import generate, KINDS
    from verify import verify
    rows, seed, percent = (data.get(k) for k in ("rows", "seed", "percent"))
    kinds, locale, layout = (data.get(k) for k in ("kinds", "locale", "layout"))
    if (type(rows) is not int or not 1 <= rows <= MAX_ROWS
            or type(seed) is not int or abs(seed) > 2147483647
            or type(percent) is not int or not 0 <= percent <= 100
            or locale not in ("zh", "en") or layout not in ("report", "plain")
            or not isinstance(kinds, list) or not 1 <= len(kinds) <= len(KINDS)
            or not all(isinstance(k, str) and k in KINDS for k in kinds)
            or len(set(kinds)) != len(kinds)):
        raise InputError("options")
    if rows < 3 and layout == "report":
        raise InputError("layout")
    if ((rows * percent + 50) // 100 == rows
            and any(k in kinds[:rows] for k in ("same_name", "duplicate_id"))):
        raise InputError("duplicate")
    directory = folder / "fixtures"
    info = generate(directory, rows=rows, rate=percent / 100, locale=locale,
                    layout=layout, kinds=kinds, seed=seed)
    del info["row_map"], info["cells"]
    result = verify(directory)
    return {"summary": result, "counts": info["counts"],
            "archive": pack_files(directory, ("messy.xlsx", "clean.xlsx", "answer-key.json"))}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Do not print requests, filenames or data to the console.
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(30)

    def reply(self, status, body):
        html = isinstance(body, bytes)
        if not html:
            body = json.dumps(body, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; "
                         "script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; "
                         "base-uri 'none'; form-action 'none'; img-src data:")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get("Host") == self.server.authority

    def do_GET(self):
        if not self.local() or self.path != "/":
            return self.reply(404, {"error": "missing"})
        self.reply(200, self.server.page)

    def do_POST(self):
        if (not self.local() or self.headers.get("Origin") != "http://" + self.server.authority
                or self.headers.get("X-TinySkeptic") != self.server.key
                or self.headers.get_content_type() != "application/json"
                or self.headers.get("Transfer-Encoding")):
            return self.reply(403, {"error": "session"})
        routes = {"/audit": audit, "/generate": make_pack, "/example": run_example}
        if self.path not in routes:
            return self.reply(404, {"error": "missing"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= (MAX_BODY if self.path == "/audit" else 4096):
            return self.reply(413, {"error": "size"})
        if not self.server.busy.acquire(blocking=False):
            return self.reply(409, {"error": "busy"})
        try:
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise InputError("input")
                with tempfile.TemporaryDirectory(prefix="tinyskeptic-") as name:
                    action = routes[self.path]
                    result = action(data, Path(name))
            except InputError as exc:
                return self.reply(400, {"error": str(exc)})
            except (ValueError, BadZipFile, OSError, TypeError, KeyError, IndexError, SyntaxError):
                return self.reply(400, {"error": "workbook" if self.path == "/audit" else "options"})
            except Exception:
                # Workbook parsers may include pieces of user data in errors.
                return self.reply(422, {"error": "workbook" if self.path == "/audit" else "internal"})
            self.reply(200, result)
        finally:
            self.server.busy.release()


def create_server():
    page = (ROOT / "start.html").read_text(encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.key = secrets.token_urlsafe(32)
    server.authority = "127.0.0.1:" + str(server.server_port)
    server.busy = threading.Lock()
    server.page = page.replace('name="studio-key" content=""',
                               'name="studio-key" content="' + server.key + '"').encode()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="show the URL without opening it")
    args = parser.parse_args()
    try:
        import openpyxl
        if not (3, 1, 5) <= tuple(map(int, openpyxl.__version__.split(".")[:3])) < (4,):
            raise ImportError
    except (ImportError, ValueError):
        sys.exit('需要 openpyxl，请运行 / Install the Excel dependency with\n'
                 f'"{sys.executable}" -m pip install "openpyxl>=3.1.5,<4"\n'
                 '也可以直接打开 start.html 查看离线示例。 / Open start.html for offline examples.')
    with create_server() as server:
        url = "http://" + server.authority + "/"
        print(f"TinySkeptic  {url}\n按 Ctrl+C 停止 / Press Ctrl+C to stop", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
