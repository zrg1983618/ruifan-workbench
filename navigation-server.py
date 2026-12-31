#!/usr/bin/env python3
"""Local launcher for the navigation dashboard and its public RSS feeds."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote
from urllib.request import Request, urlopen
import html
import json
import mimetypes
import os
import re
import time
import webbrowser
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
WORKBENCH = Path(os.environ["WORKBENCH_DIR"]).expanduser().resolve() if os.environ.get("WORKBENCH_DIR") else None
FEEDS = {
    "solidot": "https://www.solidot.org/index.rss",
    "football": "https://news.baidu.com/n?cmd=4&class=chinasoccer&tn=rss",
    "steam": "https://store.steampowered.com/feeds/news.xml?l=schinese",
    "tech": "https://www.ithome.com/rss/",
    "sport": "https://news.baidu.com/n?cmd=4&class=sportnews&tn=rss",
    "game": "https://www.gcores.com/rss",
}
CACHE = {}

def fetch_news(category, force=False):
    cached = CACHE.get(category)
    if not force and cached and time.time() - cached[0] < 600:
        return cached[1]
    request = Request(FEEDS[category], headers={"User-Agent": "PersonalNavigation/1.0 RSS reader"})
    with urlopen(request, timeout=12) as response:
        content = response.read(5_000_000)
    root = ET.fromstring(content)
    items = []
    for entry in root.findall(".//item")[:40]:
        title = html.unescape(re.sub(r"<[^>]*>", "", entry.findtext("title", ""))).strip()
        link = entry.findtext("link", "").strip()
        if title and urlparse(link).scheme in ("http", "https"):
            items.append({"title": title, "link": link, "date": entry.findtext("pubDate", "")})
    if not items:
        atom = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("a:entry", atom)[:40]:
            title = html.unescape(entry.findtext("a:title", "", atom)).strip()
            link = next((n.get("href", "") for n in entry.findall("a:link", atom)
                         if n.get("rel", "alternate") == "alternate"), "")
            date = entry.findtext("a:published", "", atom) or entry.findtext("a:updated", "", atom)
            if title and urlparse(link).scheme in ("http", "https"):
                items.append({"title": title, "link": link, "date": date})
    if not items:
        ns = {"rss": "http://purl.org/rss/1.0/", "dc": "http://purl.org/dc/elements/1.1/"}
        for entry in root.findall("rss:item", ns)[:40]:
            title = html.unescape(entry.findtext("rss:title", "", ns)).strip()
            link = entry.findtext("rss:link", "", ns).strip()
            if title and urlparse(link).scheme in ("http", "https"):
                items.append({"title": title, "link": link, "date": entry.findtext("dc:date", "", ns)})
    if not items:
        raise ValueError("RSS feed contains no items")
    CACHE[category] = (time.time(), items)
    return items

class DashboardHandler(BaseHTTPRequestHandler):
    def send_content(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/navigation-wide.html"):
            self.send_content(200, "text/html; charset=utf-8", (ROOT / "navigation-wide.html").read_bytes())
        elif parsed.path.startswith("/workbench/"):
            if WORKBENCH is None:
                self.send_content(404, "text/plain; charset=utf-8", "请配置 WORKBENCH_DIR 后重启服务".encode("utf-8"))
                return
            relative = unquote(parsed.path[len("/workbench/"):])
            target = (WORKBENCH / relative).resolve()
            if not target.is_relative_to(WORKBENCH) or not target.is_file():
                self.send_content(404, "text/plain; charset=utf-8", "文件不存在".encode("utf-8"))
                return
            try:
                content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
                if content_type.startswith("text/"):
                    content_type += "; charset=utf-8"
                self.send_content(200, content_type, target.read_bytes())
            except OSError:
                self.send_content(500, "text/plain; charset=utf-8", "文件读取失败".encode("utf-8"))
        elif parsed.path == "/api/news":
            category = parse_qs(parsed.query).get("category", ["tech"])[0]
            if category not in FEEDS:
                self.send_content(400, "application/json", b'{"error":"Unknown category"}')
                return
            try:
                body = json.dumps({"items": fetch_news(category, parse_qs(parsed.query).get("refresh") == ["1"])}, ensure_ascii=False).encode("utf-8")
                self.send_content(200, "application/json; charset=utf-8", body)
            except Exception:
                self.send_content(502, "application/json", b'{"error":"Feed unavailable"}')
        else:
            self.send_content(404, "text/plain", b"Not found")

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8765), DashboardHandler)
    address = f"http://127.0.0.1:{server.server_port}/"
    print("导航站已启动。关闭此窗口即可停止。")
    print(address, flush=True)
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
