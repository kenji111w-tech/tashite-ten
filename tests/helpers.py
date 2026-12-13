"""テストの共通部品（Playwright / python）。
このリポジトリの 親フォルダを 127.0.0.1 の1つのサーバーで配り、/<リポジトリ名>/ で開く（本番の GitHub Pages と同じ形）。
記録のキーは ゲームごと（KEY はテストの側で入れる）。LEGACY は 以前の 4本共通の キー。"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw  # キュッポ工房キットの読みこみを手元のファイルで返す（KYUPPO_KIT=off で読めない状態）
kyuppo_kit_pw.install()

KEY = "game.v1"   # 各テストで helpers.KEY = "…" にする
LEGACY = "hima.v1"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PARENT = os.path.dirname(REPO)
SHOTS = os.path.join(PARENT, "shots")
TAKE_SHOTS = "--no-shots" not in sys.argv

results = []
page_errors = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("  OK  " if ok else "  NG  ") + name + (("  … " + str(detail)) if detail and not ok else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def start_server():
    handler = functools.partial(Quiet, directory=PARENT)
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def new_page(browser, base, width=390, height=844, storage=None, init=None, touch=True, legacy=None):
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1,
                              has_touch=touch, locale="ja-JP", timezone_id="Asia/Tokyo")
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base.rstrip("/"))
    if storage is not None:
        ctx.add_init_script("try{ if(!sessionStorage.getItem('__seeded')){ localStorage.setItem(%s,%s); sessionStorage.setItem('__seeded','1'); } }catch(e){}"
                            % (json.dumps(KEY), json.dumps(storage)))
    if legacy is not None:
        ctx.add_init_script("try{ if(!sessionStorage.getItem('__seededL')){ localStorage.setItem(%s,%s); sessionStorage.setItem('__seededL','1'); } }catch(e){}"
                            % (json.dumps(LEGACY), json.dumps(legacy)))
    if init:
        ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: page_errors.append("%s: %s" % (pg.url, e)))
    pg.on("console", lambda m: m.type == "error" and page_errors.append("%s console: %s" % (pg.url, m.text)))
    return ctx, pg


def shot(pg, name, full=False):
    if TAKE_SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name), full_page=full)


def stored(pg, key=None):
    return pg.evaluate("JSON.parse(localStorage.getItem(%s)||'null')" % json.dumps(key or KEY))


def no_overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 0.5")


BROKEN = {
    "こわれたJSON": "{broken",
    "型がちがう": json.dumps({"settings": "x", "games": {"tower": {"modes": {"normal": {"best": "abc", "daily": [1], "history": "zz", "last": 5}}, "extra": {"a": {"b": 1}}},
                                                      "shop": 3, "kotoba": {"modes": [1]}},
                          "stamps": [1, 2], "badges": {"tower": {"t10": 5, "zzz": "2026-12-01"}, "shop": [1]}, "tutorial": None}),
    "中身がおかしい": json.dumps({"settings": {"se": "yes", "cvd": 1}, "games": {"tower": {"modes": {"normal": {"best": [9], "plays": -3, "daily": {"x": 1, "2026-12-01": "a"}}}}},
                              "stamps": {"2026-13-99": ["tower"], "2026-12-01": "tower"}, "badges": "x"}),
    "null": "null",
    "数字だけ": "12345",
}
NO_STORAGE = """(function(){var e=function(){throw new Error('denied')};
  Storage.prototype.getItem=e; Storage.prototype.setItem=e; Storage.prototype.removeItem=e;})();"""


def pwa_checks(pg, base_repo):
    man = pg.evaluate("fetch('manifest.webmanifest').then(r=>r.json())")
    sizes = sorted(i["sizes"] for i in man["icons"])
    check("manifest（standalone・192・512）", man["display"] == "standalone" and "192x192" in sizes and "512x512" in sizes)
    ok = all(pg.evaluate("fetch('icons/icon-%d.png').then(r=>r.status)" % n) == 200 for n in (180, 192, 512))
    check("アイコン 180/192/512", ok)
    check("apple-touch-icon 180・全画面 meta・safe-area",
          pg.get_attribute('link[rel="apple-touch-icon"]', "sizes") == "180x180"
          and pg.locator('meta[name="apple-mobile-web-app-capable"][content="yes"]').count() == 1
          and "viewport-fit=cover" in pg.get_attribute('meta[name="viewport"]', "content"))


def no_ads_words(text):
    return not any(w in text for w in ["課金", "購入", "ガチャ", "広告を見"]) or "広告・課金は ありません" in text


def summary(t0):
    import time
    check("ページエラー 0", not page_errors, page_errors[:5])
    ng = [r for r in results if not r[1]]
    print("\n%d 件中 %d 件 OK（%.0f 秒）" % (len(results), len(results) - len(ng), time.time() - t0))
    return 1 if ng else 0


def common_checks(pg, title):
    """単体のゲームとして完結しているか（キュッポ工房キットの帯の「ほかのゲーム」以外に、トップ・ほかのゲームへのリンクがない）"""
    html = pg.evaluate("(()=>{const d=document.documentElement.cloneNode(true);d.querySelectorAll('.kyb-bar').forEach(e=>e.remove());return d.outerHTML})()")
    check("トップ・ほかのゲームへのリンクがない（キットの帯の外）", "choi-asobi" not in html and "ほかの ゲーム" not in html and "ほかのゲーム" not in html
          and pg.locator('a[href*=".."]').count() == 0 and "トップへ" not in html)
    check("タイトル「%s」" % title, title in pg.title())
