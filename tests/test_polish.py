#!/usr/bin/env python3
"""磨き（KYUPPO WORKS 設定書 v1：脳トレ・数字・ことば）の テスト。 python3 tests/test_polish.py
リグの 写しが brand と 同じ・色の 家族・案内役キュッポの 表情（はじめる前／遊ぶ 間／まちがい／よい／結果）・曲と BGM の スイッチ・
効果音 master 0.45・iOS の interrupted・動きを減らす。どの リポジトリにも 同じ ファイル（リポジトリの 名前で 設定を えらぶ）"""
import functools, http.server, json, os, re, socketserver, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw
kyuppo_kit_pw.install()
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NAME = os.path.basename(REPO)
BRAND = '/home/claude/brand/bible/'
CONF = {   # 曲・音量・色・ゲームの 入口・テスト用の フック
    'nou-tore': ('focus', 0.16, 'paper', 'games/stroop.html', None),
    'kioku-no-heya': ('kioku', 0.14, 'paper', 'index.html', '__memory'),
    'keisan-domino': ('domino', 0.22, 'paper', 'index.html', '__domino'),
    'hitofude': ('hitofude', 0.16, 'paper', 'index.html', '__hitofude'),
    'kotoba-tsunagi': ('kotoba', 0.15, 'adult', 'index.html', '__kotoba'),
    'matchbou': ('numa', 0.21, 'night', 'index.html', '__mb'),
    'ten-puzzle': ('numa', 0.21, 'night', 'index.html', '__tp'),
    'tashite-ten': ('numb', 0.15, 'night', 'index.html', '__tt'),
    'suuji-tsunagi': ('numb', 0.15, 'night', 'index.html', '__sn'),
}
TRACK, VOL, KP, PAGE, HOOK = CONF[NAME]
res = []
def ok(c, name, d=''):
    res.append(bool(c)); print(('  OK  ' if c else '  NG  ') + name + (('  … ' + str(d)) if d and not c else ''), flush=True)
for f in ('kyuppo-rig.js', 'kyu-guide.js'):
    if os.path.exists(BRAND + f):
        ok(open(BRAND + f).read() == open(os.path.join(REPO, 'js', f)).read(), 'js/%s が brand と 同じ' % f)
m4a = os.path.join(REPO, 'audio', TRACK + '.m4a')
ok(os.path.exists(m4a) and 250000 < os.path.getsize(m4a) < 600000, '曲 audio/%s.m4a（0.25〜0.6MB）' % TRACK)
snd = open(os.path.join(REPO, 'js/sound.js')).read()
ok("c.state !== 'running'" in snd and "c.state === 'suspended'" not in snd, 'iOS：interrupted でも つぎの タップで resume')
ok('master.gain.value = 0.45' in snd and 'BAD_SE' in snd and 'duck()' in snd, '効果音：master 0.45・こまる 音・ファンファーレで 曲を 小さく')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=os.path.dirname(REPO))); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/%s/%s' % (srv.server_address[1], NAME, PAGE)
NS = "(window.NT||window.HM)"
mood = lambda pg, i: pg.evaluate("(document.getElementById(%s)||{dataset:{}}).dataset.mood || null" % json.dumps(i))
def skip_tut(pg):
    if pg.evaluate("!!document.getElementById('tut') && !document.getElementById('tut').hidden"):
        pg.click('#tut-skip'); pg.wait_for_timeout(200)
def start(pg):
    pg.click('#start'); pg.wait_for_timeout(300)
    if pg.evaluate("!!document.getElementById('tut') && !document.getElementById('tut').hidden"):
        pg.click('#tut-skip'); pg.wait_for_timeout(200); pg.click('#start')
    pg.wait_for_selector('#scr-play:not([hidden])', timeout=8000)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for rm in ('no-preference', 'reduce'):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, reduced_motion=rm, locale='ja-JP', timezone_id='Asia/Tokyo')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(900); skip_tut(pg)
        if rm == 'reduce':
            ok(pg.evaluate("getComputedStyle(document.getElementById('kg-ready')).animationName") == 'none', '動きを減らす：キュッポは 動かない')
            start(pg); pg.evaluate(NS + ".store.settings().se = false; " + NS + ".sound.play('miss')")
            ok(mood(pg, 'kg-play') == 'worried' and pg.evaluate("getComputedStyle(document.getElementById('kg-play')).animationName") == 'none', '動きを減らす：まちがい＝こまった 顔だけ')
            ctx.close(); continue
        ok(pg.evaluate("document.documentElement.dataset.kp") == KP, '色の 家族：' + KP)
        ok(mood(pg, 'kg-ready') == 'normal' and pg.evaluate("document.getElementById('kg-ready').naturalWidth > 0"), 'はじめる前：キュッポ（リグ・ふつう）')
        ok(pg.evaluate("(function(i){ return i.tagName === 'IMG' && i.alt === '' && i.getAttribute('aria-hidden') === 'true'; })(document.getElementById('kg-ready'))"), 'キュッポは <img>（番号の「1」が 文字に まざらない・読み上げない）')
        # 曲（BGM ON）
        start(pg)
        try: pg.wait_for_function("(()=>{const i=%s.sound.music(); return i && i.playing===%s})()" % (NS, json.dumps(TRACK)), timeout=15000)
        except Exception: pass
        info = pg.evaluate(NS + ".sound.music()")
        ok(info and info.get('playing') == TRACK and abs(info.get('target', 0) - VOL) < 1e-6, '遊ぶ 間：曲「%s」（音量 %.2f）' % (TRACK, VOL), info)
        ok(mood(pg, 'kg-play') == 'focused', '遊ぶ 間＝しゅうちゅう')
        pg.evaluate(NS + ".store.settings().se = false")   # 音 OFF でも 表情は 変わる
        pg.evaluate(NS + ".sound.play('miss'); " + NS + ".sound.play('nope')"); ok(mood(pg, 'kg-play') == 'worried', 'まちがい＝こまった（音 OFF でも）')
        pg.wait_for_timeout(2000); ok(mood(pg, 'kg-play') == 'focused', 'すこし たつと しゅうちゅうに もどる')
        pg.evaluate(NS + ".sound.play('pon'); " + NS + ".sound.play('chime')"); ok(mood(pg, 'kg-play') == 'happy', '正解＝うれしい')
        pg.evaluate(NS + ".sound.play('solve')"); ok(mood(pg, 'kg-play') == 'excited', 'とけた＝わくわく')
        pg.evaluate(NS + ".sound.play('hint')"); ok(mood(pg, 'kg-play') == 'wink', 'ヒント＝ウインク')
        if HOOK:
            pg.evaluate("%s.G.finish({ mode: 'normal', rec: { score: 3 }, stats: [], modeTag: 'ふつう' })" % HOOK); pg.wait_for_timeout(300)
            ok(mood(pg, 'kg-res') in ('happy', 'wink', 'proud'), '結果：キュッポ（うれしい／ウインク／えっへん）', mood(pg, 'kg-res'))
        ok(pg.evaluate("document.documentElement.scrollWidth <= innerWidth + .5"), 'はみ出さない')
        # BGM OFF：曲は 鳴らない
        pg.goto(URL); pg.wait_for_timeout(700); skip_tut(pg)
        pg.evaluate(NS + ".store.settings().bgm = false")
        start(pg); pg.wait_for_timeout(1500)
        info = pg.evaluate(NS + ".sound.music()")
        ok(not info or not info.get('want'), 'BGM OFF：曲は 鳴らない（効果音は 別）', info)
        ctx.close()
    for w, h in ((320, 568),):
        ctx = b.new_context(viewport={'width': w, 'height': h}, has_touch=True)
        pg = ctx.new_page(); pg.goto(URL); pg.wait_for_timeout(700); skip_tut(pg)
        ok(pg.evaluate("document.documentElement.scrollWidth <= innerWidth + .5"), '%dx%d：はじめる前が はみ出さない' % (w, h))
        start(pg); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.documentElement.scrollWidth <= innerWidth + .5"), '%dx%d：遊ぶ 画面が はみ出さない' % (w, h))
        ctx.close()
    b.close()
ok(not errs, 'ページエラー 0', errs)
res = [r for r in res]
print('%d 件中 %d 件 OK' % (len(res), sum(res)))
sys.exit(0 if all(res) else 1)
