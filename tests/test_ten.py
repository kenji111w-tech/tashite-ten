"""テンスクエア（足して10で消す）の通しテスト（Playwright / python）
使い方:  python3 tests/test_ten.py [--no-shots] [名前の一部]"""
import json
import sys
import time

from playwright.sync_api import sync_playwright
from helpers import (BROKEN, NO_STORAGE, check, new_page, no_overflow, page_errors, pwa_checks,
                     shot, start_server, stored, common_checks)
import helpers
helpers.KEY = "tashite-ten.v1"

R = "tashite-ten/"
QUIET = {"tutorial": {"ten": True}, "settings": {"se": False, "bgm": False}}
COLS, ROWS = 10, 17


def st(pg):
    return pg.evaluate("__tt.state()")


def wait_result(pg, timeout=6000):
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=timeout)
    pg.wait_for_timeout(550)


def begin(pg, mode=None):
    if mode:
        pg.click('#mode-seg [data-mode="%s"]' % mode)
    pg.click("#start")
    pg.evaluate("__tt.skipCountdown()")


def xy(pg, r, c, dx=0.0, dy=0.0):
    p = pg.evaluate("__tt.cellXY(%d,%d)" % (r, c))
    return p["x"] + dx * p["cs"], p["y"] + dy * p["cs"]


def drag(pg, a, b, hold=None, steps=6):
    """a, b は 画面の座標（x, y）"""
    pg.mouse.move(*a)
    pg.mouse.down()
    pg.mouse.move(*b, steps=steps)
    if hold:
        hold()
    pg.mouse.up()


def touch_drag(pg, a, b):
    cdp = pg.context.new_cdp_session(pg)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": a[0], "y": a[1]}]})
    for k in range(1, 7):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": a[0] + (b[0] - a[0]) * k / 6, "y": a[1] + (b[1] - a[1]) * k / 6}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def board_with(cells, fill=9):
    """fill で埋めた盤面に {(r,c): v} を置く（9 どうしは 10 にならないので まわりが じゃましない）"""
    b = [fill] * (COLS * ROWS)
    b[12 * COLS + 9] = 1  # 消せる組を 1つ 残しておく（消し尽くしで 終わらないように）
    for (r, c), v in cells.items():
        b[r * COLS + c] = v
    return b


def py_find_ten(b):
    for r0 in range(ROWS):
        for r1 in range(r0, ROWS):
            for c0 in range(COLS):
                for c1 in range(c0, COLS):
                    if sum(b[r * COLS + c] for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)) == 10:
                        return True
    return False


def test_first_play(browser, base):
    print("[1] お手本 → 3・2・1 → 指で囲む（合計のリアルタイム表示）→ 消える → 時間切れ → 結果・記録・スタンプ")
    ctx, pg = new_page(browser, base, storage=json.dumps({"settings": {"se": False, "bgm": False}}))
    pg.goto(base + R)
    check("最初の1回は お手本が出る", pg.is_visible("#tut"))
    pg.wait_for_selector("#tut-actions:not([hidden])", timeout=12000)
    pg.click("#tut-skip")
    shot(pg, "tashite-ten-start.png")
    pg.click("#start")
    s = st(pg)
    check("はじめは 3・2・1（まだ さわれない）", pg.is_visible("#tt-count") and not s["running"])
    check("盤面 10×17・数字は1〜9", len(s["board"]) == COLS * ROWS and all(1 <= v <= 9 for v in s["board"]))
    pg.wait_for_function("__tt.state().running", timeout=4000)
    check("通常では 終了ボタンなし（中断だけ）", not pg.is_visible("#tt-end"))
    check("3秒で 始まる・残り 2:00", pg.inner_text("#tt-time") in ("2:00", "1:59"))
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(3, 2): 4, (3, 3): 5, (4, 2): 1, (4, 3): 2})))
    # 4 → 4+5=9 → 4+5+1+2=12（×）→ 4+1=5 → 4+5+1=10 … 長方形なので 3つは 囲めない。4+5+1+? の代わりに 1+9=10 を つくる
    pts = []

    def watch():
        pts.append((pg.inner_text("#tt-sum-n"), pg.evaluate("document.getElementById('tt-sel').className"), pg.inner_text("#tt-bubble")))
    pg.mouse.move(*xy(pg, 3, 2))
    pg.mouse.down()
    watch()
    pg.mouse.move(*xy(pg, 3, 3), steps=3)
    watch()
    pg.mouse.move(*xy(pg, 4, 3), steps=3)
    watch()
    pg.mouse.move(*xy(pg, 4, 2), steps=3)
    watch()
    check("囲んでいる間 合計が出る（4 → 9 → 12 → 5）", [p[0] for p in pts] == ["4", "9", "12", "5"], pts)
    check("10を超えると ×（形と色）", "over" in pts[2][1] and pts[2][2] == "12 ×", pts[2])
    pg.mouse.up()
    check("10 以外は 消えない", st(pg)["score"] == 0)
    # 10 を 作って 消す（4+5+1 は 長方形でないので 1 と 9 で）
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(5, 5): 3, (5, 6): 7, (6, 5): 6, (6, 6): 4})))

    def at10():
        check("ちょうど10で 枠が光る・✓", "ten" in pg.get_attribute("#tt-sel", "class") and "✓" in pg.inner_text("#tt-bubble")
              and "ten" in pg.get_attribute("#tt-sum", "class"))
    drag(pg, xy(pg, 5, 5), xy(pg, 5, 6), at10)
    s = st(pg)
    check("指を離すと 消える（2個）", s["score"] == 2 and s["board"][5 * COLS + 5] == 0 and s["board"][5 * COLS + 6] == 0, s["score"])
    check("スコア表示", pg.inner_text("#tt-score") == "2")
    # 空いたますは 0：6 と 4 を 空きごと 囲む
    drag(pg, xy(pg, 5, 5), xy(pg, 6, 6))
    check("空いたますを 含めて 囲める（6+4、+2個）", st(pg)["score"] == 4)
    # タッチでも
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(10, 0): 1, (11, 0): 2, (12, 0): 3, (13, 0): 4})))
    touch_drag(pg, xy(pg, 10, 0), xy(pg, 13, 0))
    check("タッチで たて4個を 囲んで 消す", st(pg)["score"] == 8 and st(pg)["maxGroup"] == 4, st(pg))
    pg.evaluate("__tt.setLeft(0.3)")
    wait_result(pg)
    d = stored(pg)
    check("時間切れで 結果（8個）", pg.inner_text("#res-num").startswith("8"))
    check("1分あたり 4個", "4" in pg.inner_text("#res-permin"))
    check("記録を保存（通常・ベスト8）", d["games"]["ten"]["modes"]["normal"]["best"] == 8)
    check("スタンプ・実績（四つ組）", len(d["stamps"]) == 1 and "g4" in d["badges"]["ten"])
    shot(pg, "tashite-ten-result.png", full=True)
    pg.click("#again")
    check("もう一回（新しい盤面）", pg.is_visible("#scr-play"))
    pg.click("#quit")
    common_checks(pg, "テンスクエア")
    ctx.close()


def test_edges(browser, base):
    print("[2] 合計の判定・囲みの端（盤の外まで なぞる・角から角・戻す）")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    begin(pg)
    # 角：右下の 2個を 盤の外から
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(16, 8): 2, (16, 9): 8})))
    drag(pg, xy(pg, 16, 8), xy(pg, 16, 9, dx=3, dy=3))
    check("盤の外まで なぞっても 端で止まる（右下の角）", st(pg)["score"] == 2)
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(0, 0): 5, (0, 1): 5})))
    drag(pg, xy(pg, 0, 1), xy(pg, 0, 0, dx=-2, dy=-4))
    check("左上の角（右から左へ・外へ）", st(pg)["score"] == 4)
    # 盤の端の すぐ外から なぞり始める
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(8, 0): 3, (8, 1): 7})))
    drag(pg, xy(pg, 8, 0, dx=-0.45), xy(pg, 8, 1))
    check("ますの 左の 端ぎりぎりから", st(pg)["score"] == 6)
    # ますの 境目（右の 端ぎりぎり）は となりに はみ出ない
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(9, 4): 4, (9, 5): 6, (9, 6): 1})))

    def chk():
        check("ますの 右端ぎりぎりでも となりに 入らない（合計10）", st(pg)["sel"]["c1"] == 5 and st(pg)["sel"]["sum"] == 10, st(pg)["sel"])
    drag(pg, xy(pg, 9, 4), xy(pg, 9, 5, dx=0.45), chk)
    # 広げて 戻す
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(2, 2): 1, (2, 3): 9})))
    seen = []
    sc0 = st(pg)["score"]
    pg.mouse.move(*xy(pg, 2, 2)); pg.mouse.down()
    pg.mouse.move(*xy(pg, 4, 5), steps=4); seen.append(st(pg)["sel"]["sum"])
    pg.mouse.move(*xy(pg, 2, 3), steps=4); seen.append(st(pg)["sel"]["sum"])
    pg.mouse.up()
    check("広げすぎても 指を戻せば 囲みも戻る（%s → 10）" % seen[0], seen[0] > 10 and seen[1] == 10 and st(pg)["score"] == sc0 + 2)
    # 全部の盤面を 囲む（角から角）
    sc0 = st(pg)["score"]
    b = [0] * (COLS * ROWS)
    b[0] = 3; b[-1] = 7
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(b))
    drag(pg, xy(pg, 0, 0), xy(pg, ROWS - 1, COLS - 1), steps=12)
    check("盤面ぜんぶ（左上〜右下）を 囲める", st(pg)["score"] == sc0 + 2)
    check("消せる組がなくなると 知らせて 終わる", pg.is_visible("#tt-msg") and "もうありません" in pg.inner_text("#tt-msg"))
    wait_result(pg)
    check("消し尽くしの 実績", "clean" in stored(pg)["badges"]["ten"])
    # 判定（js と python の 両方で）
    pg.click("#again")
    pg.evaluate("__tt.skipCountdown()")
    import random
    rnd = random.Random(5)
    bad = 0
    for k in range(40):
        b = [rnd.choice([0, 0, 9, 8, 9]) for _ in range(COLS * ROWS)]
        if k % 2:
            b[rnd.randrange(len(b))] = rnd.choice([1, 2])
        js = pg.evaluate("!!__tt.findTen(%s)" % json.dumps(b))
        if js != py_find_ten(b):
            bad += 1
    check("「消せる組が まだあるか」の判定が 全探索と一致（40盤面）", bad == 0)
    r = pg.evaluate("__tt.rectInfo(%s,0,0,1,1)" % json.dumps(board_with({(0, 0): 1, (0, 1): 0, (1, 0): 4, (1, 1): 5})))
    check("合計の計算（空きは数えない）", r == {"sum": 10, "n": 3}, r)
    ctx.close()


def test_time(browser, base):
    print("[3] 時間切れ・囲んでいる途中の時間切れ・練習（時間なし）・3・2・1の間")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click("#start")
    a = xy(pg, 3, 3)
    pg.mouse.move(*a); pg.mouse.down(); pg.mouse.move(*xy(pg, 3, 5), steps=3); pg.mouse.up()
    check("3・2・1 の間は 囲めない", st(pg)["sel"] is None and st(pg)["score"] == 0 and not st(pg)["running"])
    pg.evaluate("__tt.skipCountdown()")
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(3, 3): 5, (3, 4): 5})))
    pg.evaluate("__tt.setLeft(8)")
    pg.wait_for_timeout(300)
    check("残り10秒で 時間の帯が しま模様（色以外でも わかる）", "low" in pg.get_attribute("#tt-timebar", "class"))
    pg.evaluate("__tt.setLeft(0.4)")
    pg.mouse.move(*xy(pg, 3, 3)); pg.mouse.down(); pg.mouse.move(*xy(pg, 3, 4), steps=2)
    pg.wait_for_timeout(700)
    check("囲んでいる途中で 時間切れ → 消えない・終わる", st(pg) is None or st(pg)["over"])
    pg.mouse.up()
    wait_result(pg)
    check("時間切れの結果 0個", pg.inner_text("#res-num").startswith("0"))
    pg.click("#res-ready")
    begin(pg, "practice")
    s = st(pg)
    check("練習：3・2・1 なし・時間なし・終了ボタン", s["running"] and pg.is_visible("#tt-end") and s["mode"] == "practice")
    pg.wait_for_timeout(1300)
    check("練習：時間は 増えていく", pg.inner_text("#tt-time") in ("0:01", "0:02"))
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(0, 0): 2, (1, 0): 8})))
    drag(pg, xy(pg, 0, 0), xy(pg, 1, 0))
    pg.click("#tt-end")
    wait_result(pg)
    d = stored(pg)["games"]["ten"]["modes"]
    check("練習の記録は 別（練習 2個・通常 0個）", d["practice"]["best"] == 2 and d["normal"]["best"] == 0)
    ctx.close()


def test_daily(browser, base):
    print("[4] 今日の盤面（日付で同じ）・記録・統計")
    boards = []
    for day in ("2026-12-20", "2026-12-20", "2026-12-21"):
        ctx, pg = new_page(browser, base, storage=json.dumps(QUIET), init="window.HM={_fakeToday:'%s'};" % day)
        pg.goto(base + R)
        begin(pg, "daily")
        boards.append(st(pg)["board"])
        if len(boards) == 1:
            check("今日の盤面：2分・日付を表示", "12/20" in pg.inner_text("#tt-mode") and "2分" in pg.inner_text("#tt-mode"))
            for _ in range(7):
                t = pg.evaluate("__tt.findTen(__tt.state().board)")
                drag(pg, xy(pg, t[0], t[1]), xy(pg, t[2], t[3]))
            pg.evaluate("__tt.setLeft(83)")
            t = pg.evaluate("__tt.findTen(__tt.state().board)")
            drag(pg, xy(pg, t[0], t[1]), xy(pg, t[2], t[3]), lambda: shot(pg, "tashite-ten-play.png"))
            check("今日の盤面で 8回 消せた", st(pg)["clears"] == 8)
            pg.evaluate("__tt.setLeft(0.2)")
            wait_result(pg)
            d = stored(pg)
            check("今日の盤面の記録（モード別）・実績", d["games"]["ten"]["modes"]["daily"]["plays"] == 1 and "daily1" in d["badges"]["ten"])
            pg.click("#res-records")
            check("統計（1分あたり・最高・平均）", all(w in pg.inner_text("#records") for w in ("1分あたり（最高）", "直近10回の平均", "ベスト", "今日の盤面を遊んだ日")))
            pg.click("#records [data-close]")
        ctx.close()
    check("同じ日は 同じ盤面", boards[0] == boards[1])
    check("次の日は 別の盤面", boards[0] != boards[2])
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    begin(pg)
    b1 = st(pg)["board"]
    pg.click("#quit")
    begin(pg)
    check("通常は 毎回 ちがう盤面", st(pg)["board"] != b1)
    ctx.close()


def test_broken_storage(browser, base):
    print("[5] localStorage が空・壊れている・使えない")
    cases = dict(BROKEN)
    cases["空"] = None
    cases["モードが変"] = json.dumps({"games": {"ten": {"extra": {"mode": "zzz", "dailyDays": 5}}}})
    for name, raw in cases.items():
        ctx, pg = new_page(browser, base, storage=raw)
        pg.goto(base + R)
        if pg.is_visible("#tut"):
            pg.click("#tut-skip")
        pg.click("#start")
        pg.evaluate("__tt.skipCountdown()")
        pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(0, 0): 4, (0, 1): 6})))
        drag(pg, xy(pg, 0, 0), xy(pg, 0, 1))
        pg.evaluate("__tt.setLeft(0.2)")
        wait_result(pg)
        d = stored(pg)
        check("記録が %s でも 遊べて 保存できる" % name, pg.inner_text("#res-num").startswith("2") and d["games"]["ten"]["modes"]["normal"]["best"] == 2)
        ctx.close()
    ctx, pg = new_page(browser, base, init=NO_STORAGE)
    pg.goto(base + R)
    pg.click("#tut-skip")
    begin(pg)
    pg.evaluate("__tt.setLeft(0.2)")
    wait_result(pg)
    check("localStorage が使えなくても 遊べる", pg.inner_text("#res-num").startswith("0"))
    ctx.close()


def test_widths(browser, base):
    print("[6] 幅 320 / 390 / 430：はみ出さない・盤面が 画面に おさまる")
    for w, h in ((320, 568), (390, 844), (430, 932)):
        ctx, pg = new_page(browser, base, width=w, height=h, storage=json.dumps(QUIET))
        pg.goto(base + R)
        ok_ready = no_overflow(pg)
        begin(pg)
        bb = pg.locator("#tt-board").bounding_box()
        cs = bb["width"] / COLS
        ok_board = bb["x"] >= 0 and bb["x"] + bb["width"] <= w + 0.5 and bb["y"] + bb["height"] <= h + 0.5
        ok_play = no_overflow(pg)
        pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(16, 9): 1, (16, 8): 9})))
        drag(pg, xy(pg, 16, 8), xy(pg, 16, 9))
        ok_corner = st(pg)["score"] == 2
        pg.evaluate("__tt.setLeft(0.2)")
        wait_result(pg)
        ok_res = no_overflow(pg)
        check("幅 %d：はみ出さない・盤面全体が見える・右下の角も囲める（ます %.0fpx）" % (w, cs),
              ok_ready and ok_play and ok_board and ok_res and ok_corner and cs >= 26, (ok_ready, ok_play, ok_board, ok_res, ok_corner, cs))
        ctx.close()


def test_settings_pwa(browser, base):
    print("[7] 設定・ホーム画面用・テーマ・「ほかのゲーム」の場所")
    ctx, pg = new_page(browser, base, storage=json.dumps({"tutorial": {"ten": True}}),
                      init="window.__vib=[]; navigator.vibrate=function(p){ window.__vib.push(p); return true; };")
    pg.goto(base + R)
    begin(pg)
    pg.wait_for_timeout(100)
    check("BGM が鳴る（設定 ON）", pg.evaluate("HM.sound.isBgmPlaying()"))
    pg.evaluate("__tt.setBoard(%s)" % json.dumps(board_with({(0, 0): 4, (0, 1): 6})))
    drag(pg, xy(pg, 0, 0), xy(pg, 0, 1))
    check("消すと 振動（対応端末）", pg.evaluate("window.__vib.length") >= 1)
    pg.click("#quit")
    check("中断で BGM が止まる", not pg.evaluate("HM.sound.isBgmPlaying()"))
    pg.click("#open-settings")
    for k in ("se", "bgm", "cvd", "vibe"):
        pg.click('[data-setting="%s"]' % k)
    s = stored(pg)["settings"]
    check("設定を保存", s == {"se": False, "bgm": False, "cvd": True, "vibe": False}, s)
    pg.click("#settings [data-close]")
    pg.click("#open-badges")
    check("実績 12個", pg.locator("#badges .badge-item").count() == 12)
    pg.click("#badges [data-close]")
    pwa_checks(pg, R)
    check("テーマは css/theme.css", pg.evaluate("fetch('css/theme.css').then(r=>r.status)") == 200
          and pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sel-ten').trim()") != "")
    check("「ほかのゲーム」の場所（タイトル画面の一番上・キュッポ工房キットの帯）", pg.locator("#scr-ready > #other-games-slot:first-child + .bar").count() == 1)
    ctx.close()


def main():
    srv, base = start_server()
    t0 = time.time()
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    tests = [test_first_play, test_edges, test_time, test_daily, test_broken_storage, test_widths, test_settings_pwa]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for t in tests:
            if only and not any(o in t.__name__ for o in only):
                continue
            t(browser, base)
        browser.close()
    srv.shutdown()
    sys.exit(helpers.summary(t0))


if __name__ == "__main__":
    main()
