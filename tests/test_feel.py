"""手ざわり（消えるときの ふくらみ・れんぞく・ゆれ）のテスト。見た目と音だけで、点数は変わらない。
使い方:  python3 tests/test_feel.py [--no-shots]"""
import json
import sys
import time

from playwright.sync_api import sync_playwright
from helpers import check, new_page, no_overflow, start_server, shot
import helpers
helpers.KEY = "tashite-ten.v1"

R = "tashite-ten/"
COLS, ROWS = 10, 17
SPY = """window.__snd = []; (function wrap(){ if (!window.HM || !HM.sound) return setTimeout(wrap, 5);
  var p = HM.sound.play; HM.sound.play = function (n, a) { window.__snd.push([n, a]); return p.apply(this, arguments); }; })();"""


def board_with(cells):
    b = [9] * (COLS * ROWS)
    b[12 * COLS + 9] = 1
    for (r, c), v in cells.items():
        b[r * COLS + c] = v
    return b


def drag(pg, a, z):
    def xy(r, c):
        p = pg.evaluate("__tt.cellXY(%d,%d)" % (r, c))
        return p["x"], p["y"]
    pg.mouse.move(*xy(*a))
    pg.mouse.down()
    pg.mouse.move(*xy(*z), steps=4)
    pg.mouse.up()


def begin(pg, se=True):
    pg.goto(base_url + R)
    pg.click("#start")
    pg.evaluate("__tt.skipCountdown()")
    pg.wait_for_function("window.__snd !== undefined")
    pg.evaluate("window.__snd.length = 0")


def run(browser, w, h, reduced=False):
    ctx, pg = new_page(browser, base_url, width=w, height=h,
                       storage=json.dumps({"tutorial": {"ten": True}, "settings": {"se": True, "bgm": False}}), init=SPY)
    if reduced:
        pg.emulate_media(reduced_motion="reduce")
    begin(pg)
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(2, 0): 3, (2, 1): 7, (5, 3): 1, (5, 4): 2, (6, 3): 3, (6, 4): 4,
                                                             (9, 8): 5, (9, 9): 5, (11, 0): 2, (11, 1): 8})))
    drag(pg, (2, 0), (2, 1))
    puffs = pg.locator(".tt-puff").count()
    shaken1 = pg.evaluate("document.getElementById('tt-board').classList.contains('tt-shake')")
    score1 = pg.evaluate("__tt.state().score")
    drag(pg, (5, 3), (6, 4))  # 4個（大きく消す）・2つ目の れんぞく
    shaken2 = pg.evaluate("document.getElementById('tt-board').classList.contains('tt-shake')")
    chain_txt = pg.locator(".float .tt-chain").last.inner_text() if pg.locator(".float .tt-chain").count() else ""
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('tt-board').classList.remove('tt-shake')")
    drag(pg, (9, 8), (9, 9))  # 右はし・3つ目の れんぞく（2個でも ゆれる）
    shaken3 = pg.evaluate("document.getElementById('tt-board').classList.contains('tt-shake')")
    snd = pg.evaluate("window.__snd")
    sc = pg.evaluate("__tt.state().score")
    pg.wait_for_timeout(200)
    ov = no_overflow(pg) and pg.evaluate("document.documentElement.scrollHeight <= innerHeight + 0.5")
    pg.wait_for_timeout(800)
    left = pg.locator(".tt-puff").count()
    # れんぞくが 切れる（2.5秒 あける）
    pg.evaluate("(() => { const s = __tt.FEEL; s.CHAIN_MS = 1; })()")
    pg.wait_for_timeout(20)
    drag(pg, (11, 0), (11, 1))
    snd2 = pg.evaluate("window.__snd")
    ctx.close()
    return dict(puffs=puffs, shaken1=shaken1, shaken2=shaken2, shaken3=shaken3, score1=score1, score=sc, snd=snd, snd2=snd2,
                chain_txt=chain_txt, ov=ov, left=left)


def main():
    global base_url
    srv, base_url = start_server()
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        print("[1] 10で消すと 数字が ふくらんで はじける・れんぞく・ゆれ（点数は そのまま）")
        r = run(browser, 390, 844)
        check("消した数だけ ふくらむ数字が出る（2個）", r["puffs"] == 2, r["puffs"])
        check("2個を1回だけでは ゆれない", not r["shaken1"])
        check("4個を一度に消すと 盤面が小さく ゆれる", r["shaken2"])
        check("3回 れんぞくで（2個でも）ゆれる", r["shaken3"])
        check("れんぞく 表示（れんぞく 2）", r["chain_txt"] == "れんぞく 2", r["chain_txt"])
        names = [s[0] for s in r["snd"]]
        check("音：消す音は毎回・れんぞくの音は2回目から（2・3）",
              names.count("clear") == 3 and [s[1] for s in r["snd"] if s[0] == "chain"] == [2, 3], r["snd"])
        check("点数は これまでどおり（消した数字の数 2+4+2）", r["score1"] == 2 and r["score"] == 8, r["score"])
        check("ふくらむ数字は あとで消える", r["left"] == 0, r["left"])
        chains = [s for s in r["snd2"] if s[0] == "chain"]
        check("間があくと れんぞくは 切れる（れんぞくの音なし）", len(chains) == 2, r["snd2"])
        print("[2] 動きを減らす設定：ゆれない・ふくらみは うすく消えるだけ")
        r = run(browser, 390, 844, reduced=True)
        check("動きを減らす：ゆれない", not r["shaken2"] and not r["shaken3"])
        check("動きを減らす：点数は同じ", r["score"] == 8)
        ctx, pg = new_page(browser, base_url, storage=json.dumps({"tutorial": {"ten": True}, "settings": {"se": True}}), init=SPY)
        pg.emulate_media(reduced_motion="reduce")
        begin(pg)
        pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(2, 0): 3, (2, 1): 7})))
        drag(pg, (2, 0), (2, 1))
        check("動きを減らす：ふくらみは still（大きくならない）", pg.locator(".tt-puff.still").count() == 2)
        ctx.close()
        print("[3] 3サイズで はみ出さない")
        for w, h in ((320, 568), (375, 667), (390, 844)):
            r = run(browser, w, h)
            check("%dx%d：はみ出さない・効果が出る" % (w, h), r["ov"] and r["puffs"] == 2 and r["shaken2"], r["ov"])
        browser.close()
    srv.shutdown()
    sys.exit(helpers.summary(t0))


if __name__ == "__main__":
    main()
