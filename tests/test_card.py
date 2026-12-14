"""結果を画像で保存の確かめ（Playwright / python）。今日の1問は もとから あるので、画像だけ 足した
使い方:  python3 tests/test_card.py
  C1 今日の1問の結果に「結果を画像で保存」：720x960 の PNG（今日の1問・点・キュッポのしるし）・保存（共有が使えないときは ダウンロード）
  C2 ふつうのプレイの結果にも 同じボタン
  C3 結果の画像ボタンと 右下の刻印が 重ならない（320x568 / 375x667 / 390x844）
写真：/home/claude/ui-refresh/shots/daily-tashite-ten.png（390x844 の結果の画像）"""
import base64
import json
import os
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright
from helpers import check, new_page, start_server
import helpers

# ---- ゲームごとの設定 ----
GAME = "tashite-ten"
helpers.KEY = "tashite-ten.v1"
R = GAME + "/"
GID = "ten"
QUIET = {"tutorial": {GID: True}, "settings": {"se": False, "bgm": False}}
G_EXPR = "__tt.G"


def _xy(pg, r, c):
    return pg.evaluate("__tt.cellXY(%d,%d)" % (r, c))


def _clear_one(pg):
    t = pg.evaluate("__tt.findTen(__tt.state().board)")
    if not t:
        return
    a, b = _xy(pg, t[0], t[1]), _xy(pg, t[2], t[3])
    pg.mouse.move(a["x"], a["y"]); pg.mouse.down()
    pg.mouse.move(b["x"], b["y"], steps=6); pg.mouse.up()
    pg.wait_for_timeout(150)


def _play(pg, mode):
    pg.click('#mode-seg [data-mode="%s"]' % mode)
    pg.click("#start")
    pg.evaluate("__tt.skipCountdown()")
    pg.wait_for_timeout(100)
    for _ in range(3):
        _clear_one(pg)
    pg.evaluate("__tt.setLeft(0.2)")


def play_daily(pg):
    _play(pg, "daily")


def play_normal(pg):
    _play(pg, "normal")
# --------------------------
OUT = pathlib.Path(os.environ.get("DAILY_SHOTS", "/home/claude/ui-refresh/shots"))
OUT.mkdir(parents=True, exist_ok=True)
TODAY = "2026-12-20"


def wait_result(pg):
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=8000)
    pg.wait_for_timeout(600)


def page(browser, base, w=390, h=844):
    ctx, pg = new_page(browser, base, w, h, storage=json.dumps(QUIET), init="window.HM={_fakeToday:'%s'};" % TODAY)
    ctx.set_default_timeout(8000)
    pg.goto(base + R)
    pg.wait_for_timeout(400)
    return ctx, pg


def card_info(pg):
    return pg.evaluate("""(()=>{const c=window.__card_G.makeCard();const g=c.getContext('2d');const px=g.getImageData(142,856,1,1).data;
      return {w:c.width,h:c.height,url:c.toDataURL('image/png'),mark:[px[0],px[1],px[2]]}})()""")


def test_card(browser, base):
    print("[C1・C2] 結果の画像")
    ctx, pg = page(browser, base)
    play_daily(pg)
    wait_result(pg)
    check("C1 今日の1問の結果に「結果を画像で保存」", pg.is_visible("#res-card"))
    pg.evaluate("window.__card_G = %s" % G_EXPR)
    info = card_info(pg)
    open(OUT / ("daily-%s-card.png" % GAME), "wb").write(base64.b64decode(info["url"].split(",")[1]))
    check("C1 720x960 の PNG（キュッポのしるし入り）", info["w"] == 720 and info["h"] == 960 and len(info["url"]) > 20000 and info["mark"][0] > 200 and info["mark"][2] < 120,
          (info["w"], info["h"], len(info["url"]), info["mark"]))
    pg.locator("#res-card").scroll_into_view_if_needed()
    with pg.expect_download() as dl:
        pg.click("#res-card")
    name = dl.value.suggested_filename
    check("C1 保存（共有が使えないときは ダウンロード）・ファイル名に 日付", name.startswith(GAME + "-") and name.endswith(".png") and TODAY in name, name)
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.locator("#res-card").scroll_into_view_if_needed()
    pg.screenshot(path=str(OUT / ("daily-%s.png" % GAME)))
    pg.click("#res-ready")
    pg.wait_for_timeout(300)
    play_normal(pg)
    wait_result(pg)
    check("C2 ふつうのプレイの結果にも 画像の保存", pg.is_visible("#res-card"))
    ctx.close()


def test_stamp(browser, base):
    print("[C3] 刻印と重ならない")
    for w, h in ((320, 568), (375, 667), (390, 844)):
        ctx, pg = page(browser, base, w, h)
        play_daily(pg)
        wait_result(pg)
        pg.locator("#res-card").scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        r = pg.evaluate("""(()=>{const R=e=>e&&e.getClientRects().length?e.getBoundingClientRect():null;
          const s=R(document.querySelector('.kyb-stamp')), b=R(document.getElementById('res-card'));
          return {hit: !!(s&&b&&!(s.right<=b.left||s.left>=b.right||s.bottom<=b.top||s.top>=b.bottom)), stamp: !!s}})()""")
        check("C3 %dx%d：画像の保存ボタンと 刻印が 重ならない" % (w, h), not r["hit"], r)
        ctx.close()


def main():
    srv, base = start_server()
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for t in (test_card, test_stamp):
            t(browser, base)
        browser.close()
    srv.shutdown()
    sys.exit(helpers.summary(t0))


if __name__ == "__main__":
    main()
