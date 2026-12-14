"""今日の盤面（1日1回・日本時間の日付で全員同じ盤面）の確かめ（Playwright / python）
使い方:  python3 tests/test_daily.py
  D1 盤面は 日本時間の日付だけで決まる（端末の時刻帯が ちがっても 同じ・日本時間で日付が かわると 別の盤面）
  D2 1日1回：始めた時点で 使った印（tashite-ten.daily）・とちゅうで やめても もう始まらない
  D3 遊び終えると 今日の記録（点）が残る・タイトルは 今日の記録だけ・「もう一回」は 通常で
  D4 前の日の印なら 今日は また遊べる・前の記録（印なし）も そのまま読めて 遊べる"""
import datetime
import json
import sys
import time

from playwright.sync_api import sync_playwright
from helpers import check, new_page, start_server, stored
import helpers

helpers.KEY = "tashite-ten.v1"
R = "tashite-ten/"
DKEY = "tashite-ten.daily"
QUIET = {"tutorial": {"ten": True}, "settings": {"se": False, "bgm": False}}


def dget(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem(%s)||'null')" % json.dumps(DKEY))


def board_at(browser, base, tz, when):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ja-JP", timezone_id=tz)
    ctx.add_init_script("localStorage.setItem(%s,%s)" % (json.dumps(helpers.KEY), json.dumps(json.dumps(QUIET))))
    pg = ctx.new_page()
    pg.clock.set_fixed_time(when)
    pg.goto(base + R)
    pg.click('#mode-seg [data-mode="daily"]')
    pg.click("#start")
    r = pg.evaluate("({b:__tt.state().board, today:HM.today(), local:new Date().getDate(), exp:__tt.makeBoard(__tt.dailySeed(HM.today()))})")
    ctx.close()
    return r


def test_seed(browser, base):
    print("[D1] 日本時間の日付で 同じ盤面")
    # UTC 12/15 20:00 = 日本 12/16 05:00 = ロサンゼルス 12/15 12:00
    t1 = datetime.datetime(2026, 12, 15, 20, 0, tzinfo=datetime.timezone.utc)
    a = board_at(browser, base, "Asia/Tokyo", t1)
    b = board_at(browser, base, "America/Los_Angeles", t1)
    c = board_at(browser, base, "Europe/London", t1 + datetime.timedelta(hours=2))  # 同じ日本の日付（12/16 07:00）
    d = board_at(browser, base, "Asia/Tokyo", datetime.datetime(2026, 12, 15, 14, 0, tzinfo=datetime.timezone.utc))  # 日本 12/15 23:00
    check("D1 日付は 日本時間（ロサンゼルスでも 12/16）", a["today"] == b["today"] == "2026-12-16" and b["local"] == 15, (a["today"], b["today"], b["local"]))
    check("D1 時刻帯が ちがっても 同じ盤面", a["b"] == b["b"] == c["b"])
    check("D1 盤面は 日付の数（tashite-ten:日付）から", a["b"] == a["exp"])
    check("D1 日本時間で 前の日なら 別の盤面", d["today"] == "2026-12-15" and d["b"] != a["b"])


def test_once(browser, base):
    print("[D2〜D4] 1日1回")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click('#mode-seg [data-mode="daily"]')
    check("D2 説明（全員同じ・1日1回）", pg.is_visible("#daily-note") and "1日1回" in pg.inner_text("#daily-note"), pg.inner_text("#daily-note"))
    today = pg.evaluate("HM.today()")
    pg.click("#start")
    d0 = dget(pg)
    check("D2 始めた時点で 使った印", d0 and d0["date"] == today and d0["started"] and not d0["done"], d0)
    pg.click("#quit")
    pg.wait_for_timeout(200)
    check("D2 やめると タイトルに「今日は遊びました」", "今日は遊びました" in pg.inner_text("#start") and "また あした" in pg.inner_text("#daily-note"), pg.inner_text("#start"))
    pg.click("#start")
    pg.wait_for_timeout(200)
    check("D2 押しても 始まらない", pg.is_visible("#scr-ready") and not pg.is_visible("#scr-play") and pg.evaluate("__tt.state()") is None)
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#start"); pg.wait_for_timeout(200)
    check("D2 開き直しても 始まらない", pg.is_visible("#scr-ready") and not pg.is_visible("#scr-play"))
    # 前の日の印 → 遊べる。遊び終えて 記録
    pg.evaluate("localStorage.setItem(%s, JSON.stringify({date:'2000-01-01',started:true,done:true,score:5}))" % json.dumps(DKEY))
    pg.reload(); pg.wait_for_timeout(300)
    check("D4 前の日の印なら タイトルは ふつう", pg.inner_text("#start").strip() == "プレイ", pg.inner_text("#start"))
    pg.click("#start")
    pg.evaluate("__tt.skipCountdown()")
    check("D4 前の日の印なら 今日は また遊べる", pg.is_visible("#scr-play") and pg.evaluate("__tt.state().mode") == "daily")
    for _ in range(3):
        t = pg.evaluate("__tt.findTen(__tt.state().board)")
        pg.evaluate("""(t=>{const s=__tt.cellXY(t[0],t[1]),e=__tt.cellXY(t[2],t[3]);
          const w=document.getElementById('tt-boardwrap');const o={pointerId:1,bubbles:true,isPrimary:true};
          w.dispatchEvent(new PointerEvent('pointerdown',Object.assign({clientX:s.x,clientY:s.y},o)));
          w.dispatchEvent(new PointerEvent('pointermove',Object.assign({clientX:e.x,clientY:e.y},o)));
          w.dispatchEvent(new PointerEvent('pointerup',Object.assign({clientX:e.x,clientY:e.y},o)));})(%s)""" % json.dumps(t))
    score = pg.evaluate("__tt.state().score")
    pg.evaluate("__tt.setLeft(0.1)")
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=6000)
    pg.wait_for_timeout(600)
    d1 = dget(pg)
    check("D3 今日の記録（done・点）", d1["done"] and d1["score"] == score and score > 0 and d1["date"] == today, (d1, score))
    check("D3 結果に 1日1回の説明", "1日1回" in pg.inner_text("#scr-result"))
    check("D3 「もう一回」は 通常で", pg.inner_text("#again").strip() == "通常で もう一回", pg.inner_text("#again"))
    pg.click("#res-ready"); pg.wait_for_timeout(200)
    check("D3 タイトルに 今日の記録だけ", ("今日の記録 %d個" % score) in pg.inner_text("#start") and ("今日の記録 %d個" % score) in pg.inner_text("#daily-note"),
          (pg.inner_text("#start"), pg.inner_text("#daily-note")))
    pg.click("#start"); pg.wait_for_timeout(200)
    check("D3 押しても 始まらない・記録は かわらない", pg.is_visible("#scr-ready") and dget(pg) == d1)
    # 通常で もう一回（結果から）
    pg.evaluate("localStorage.setItem(%s, JSON.stringify(Object.assign(%s,{date:'2000-01-01'})))" % (json.dumps(DKEY), json.dumps(d1)))
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#start"); pg.evaluate("__tt.skipCountdown()"); pg.evaluate("__tt.setLeft(0.1)")
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=6000); pg.wait_for_timeout(600)
    pg.click("#again"); pg.wait_for_timeout(200)
    check("D3 「通常で もう一回」で 通常が始まる", pg.is_visible("#scr-play") and pg.evaluate("__tt.state().mode") == "normal")
    ctx.close()
    # 前の記録（今日の印なし・今日の盤面の記録あり）
    old = {"v": 2, "settings": {"se": False, "bgm": False}, "tutorial": {"ten": True},
           "games": {"ten": {"modes": {"daily": {"best": 30, "plays": 4, "daily": {"2026-12-10": 30}, "history": [{"score": 30, "mode": "daily"}]}},
                             "extra": {"mode": "daily", "dailyDays": "2026-12-09,2026-12-10"}}}}
    ctx, pg = new_page(browser, base, storage=json.dumps(old))
    pg.goto(base + R); pg.wait_for_timeout(300)
    check("D4 前の記録が 読める（今日の盤面のベスト 30）", "30" in pg.inner_text("#best-label") and pg.inner_text("#start").strip() == "プレイ", pg.inner_text("#best-label"))
    pg.click("#start"); pg.evaluate("__tt.skipCountdown()")
    check("D4 前の記録でも 今日の盤面を 遊べる", pg.is_visible("#scr-play") and stored(pg)["games"]["ten"]["modes"]["daily"]["plays"] == 4)
    keys = pg.evaluate("Object.keys(localStorage)")
    check("D4 保存キーは tashite-ten. で始まる", all(k.startswith("tashite-ten.") or k.startswith("kyuppo") for k in keys), keys)
    ctx.close()


def main():
    srv, base = start_server()
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for t in (test_seed, test_once):
            t(browser, base)
        browser.close()
    srv.shutdown()
    sys.exit(helpers.summary(t0))


if __name__ == "__main__":
    main()
