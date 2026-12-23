"""脳トレ・数字・ことば 10本 磨き（設定書 v1）の 前後の 写真（390x844）→ <repo>/shots/polish/<name>_<ver>.png ＋ contact_sheet.png
使い方: python3 tools/polish/shots.py [before] [after]
  before：git の 磨きの 前の コミット（POLISH_BASE か HEAD）を git archive で /home/claude/polish_srv_brain/before/<repo> に
  after ：いまの 作業フォルダ（/home/claude/<repo>）
どの リポジトリにも 同じ ファイル（リポジトリの 名前で 場面を えらぶ）"""
import functools, http.server, socketserver, sys, threading, pathlib, subprocess, os
REPO = pathlib.Path(__file__).resolve().parents[2]
NAME = REPO.name
sys.path.insert(0, str(REPO / 'tests'))
import kyuppo_kit_pw as KIT
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont
BEFORE = pathlib.Path('/home/claude/polish_srv_brain/before')
OUT = REPO / 'shots' / 'polish'; OUT.mkdir(parents=True, exist_ok=True)
VERS = sys.argv[1:] or ['before', 'after']
FAMILY_NT = ('nou-tore', 'kioku-no-heya', 'keisan-domino', 'hitofude')
HOOK = {'kioku-no-heya': '__memory', 'keisan-domino': '__domino', 'hitofude': '__hitofude', 'kotoba-tsunagi': '__kotoba',
        'matchbou': '__mb', 'tashite-ten': '__tt', 'suuji-tsunagi': '__sn', 'ten-puzzle': '__tp'}
if 'before' in VERS:
    base = os.environ.get('POLISH_BASE', 'HEAD')
    d = BEFORE / NAME; subprocess.run(['rm', '-rf', str(d)]); d.mkdir(parents=True)
    subprocess.run('git -C %s archive %s | tar -x -C %s' % (REPO, base, d), shell=True, check=True)
    if NAME in FAMILY_NT:   # あたまのたいそうは 4本を 同じ サーバーに ならべる（リンクの ため）
        for o in FAMILY_NT:
            if o != NAME and not (BEFORE / o).exists():
                (BEFORE / o).mkdir(parents=True); subprocess.run('git -C /home/claude/%s archive HEAD | tar -x -C %s' % (o, BEFORE / o), shell=True, check=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
def serve(root):
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(root))); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv.server_address[1]
PORTS = {'before': serve(BEFORE), 'after': serve('/home/claude')}
def snap(pg, name, ver): pg.screenshot(path=str(OUT / ('%s_%s.png' % (name, ver))))
QUIET = "(function(){ var s = (window.NT||window.HM); try { var st = s.store.settings(); st.se = false; st.bgm = false; } catch(e){} })()"
def skip_tut(pg):
    if pg.evaluate("!!document.getElementById('tut') && !document.getElementById('tut').hidden"):
        pg.click('#tut-skip'); pg.wait_for_timeout(300)
def start(pg):
    pg.click('#start'); pg.wait_for_timeout(500)
    if pg.evaluate("!!document.getElementById('tut') && !document.getElementById('tut').hidden"):
        pg.click('#tut-skip'); pg.wait_for_timeout(200); pg.click('#start')
with sync_playwright() as p:
    b = p.chromium.launch()
    for ver in VERS:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, locale='ja-JP', timezone_id='Asia/Tokyo')
        ctx.route(KIT.PATTERN, KIT._sync_handler)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        if NAME == 'nou-tore':
            pg.goto('http://127.0.0.1:%d/nou-tore/index.html' % PORTS[ver]); pg.wait_for_timeout(1200); pg.evaluate(QUIET)
            snap(pg, '1_top', ver)
            pg.goto('http://127.0.0.1:%d/nou-tore/games/stroop.html' % PORTS[ver]); pg.wait_for_timeout(1200); pg.evaluate(QUIET); skip_tut(pg)
            snap(pg, '2_ready', ver)
            pg.clock.install()
            start(pg); pg.clock.run_for(2600); pg.wait_for_timeout(200)
            for i in range(3):
                pg.evaluate("(function(){ var q = __stroop.question(); if(!q) return; var b = document.querySelector('[data-ans=\"'+q.answer+'\"],[data-c=\"'+q.answer+'\"]'); if (b) b.click(); })()"); pg.clock.run_for(400)
            pg.wait_for_timeout(300); snap(pg, '3_play', ver)
            pg.clock.run_for(40000); pg.wait_for_timeout(1200); snap(pg, '4_result', ver)
        else:
            pg.goto('http://127.0.0.1:%d/%s/index.html' % (PORTS[ver], NAME)); pg.wait_for_timeout(1300); pg.evaluate(QUIET); skip_tut(pg)
            snap(pg, '1_ready', ver)
            start(pg); pg.wait_for_timeout(3000); snap(pg, '2_play', ver)
            pg.evaluate("(window.NT||window.HM).sound.play('miss'); (window.NT||window.HM).sound.play('nope')"); pg.wait_for_timeout(250)
            snap(pg, '3_play_oops', ver)
            pg.evaluate("%s.G.finish({ mode: 'normal', rec: { score: 42 }, stats: [], modeTag: 'ふつう' })" % HOOK[NAME]); pg.wait_for_timeout(1500)
            snap(pg, '4_result', ver)
        print(ver, NAME, 'errors', errs); ctx.close()
    b.close()
names = sorted({f.name.rsplit('_', 1)[0] for f in OUT.glob('*_*.png') if not f.name.startswith(('contact', 'faces'))})
TW = 195; TH = 422
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 16)
COLS = 2; cellw = TW * 2 + 24; cellh = TH + 30
rows = (len(names) + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * cellw + 10, rows * cellh + 10), '#20202a'); d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    x0 = 10 + (i % COLS) * cellw; y0 = 10 + (i // COLS) * cellh
    d.text((x0, y0), n + '（左：前／右：後）', fill='#fff', font=font)
    for j, v in enumerate(['before', 'after']):
        f = OUT / ('%s_%s.png' % (n, v))
        if f.exists(): sheet.paste(Image.open(f).convert('RGB').resize((TW, TH)), (x0 + j * (TW + 6), y0 + 24))
sheet.save(OUT / 'contact_sheet.png')
print('sheet', OUT / 'contact_sheet.png')
