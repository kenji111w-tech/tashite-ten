/* テンスクエア（足して10で消す）：盤面・囲む操作・時間・記録 */
(function () {
  'use strict';
  var HM = window.HM, $ = HM.$;
  var GID = 'ten';

  /* ---------- 仮決めの数字 ---------- */
  var C = {
    COLS: 10, ROWS: 17,   // ます目（よこ×たて）
    TIME: 120,            // 秒
    TARGET: 10,
    COUNTDOWN: 3,         // はじまる前の 3・2・1
    LOW_TIME: 10          // のこり この秒数で 時間の帯を しま模様に
  };
  var MODES = [{ id: 'normal', label: '通常' }, { id: 'daily', label: '今日の盤面' }, { id: 'practice', label: '練習' }];

  /* ---------- 盤面（画面なし） ---------- */
  function makeBoard(seed) {
    var r = HM.rng(seed), b = [];
    for (var i = 0; i < C.COLS * C.ROWS; i++) b.push(1 + Math.floor(r() * 9));
    return b;
  }
  function rectInfo(b, r0, c0, r1, c1) {
    var s = 0, n = 0;
    for (var r = r0; r <= r1; r++) for (var c = c0; c <= c1; c++) { var v = b[r * C.COLS + c]; if (v) { s += v; n++; } }
    return { sum: s, n: n };
  }
  /* 消せる組（合計10の四角）が まだあるか。累積和で 全部の四角を しらべる */
  function findTen(b) {
    var W = C.COLS, H = C.ROWS, P = [];
    for (var r = 0; r <= H; r++) { P.push([]); for (var c = 0; c <= W; c++) P[r].push(0); }
    for (r = 1; r <= H; r++) for (c = 1; c <= W; c++) P[r][c] = b[(r - 1) * W + c - 1] + P[r - 1][c] + P[r][c - 1] - P[r - 1][c - 1];
    for (var r0 = 0; r0 < H; r0++) for (var r1 = r0; r1 < H; r1++) for (var c0 = 0; c0 < W; c0++) for (var c1 = c0; c1 < W; c1++) {
      var s = P[r1 + 1][c1 + 1] - P[r0][c1 + 1] - P[r1 + 1][c0] + P[r0][c0];
      if (s === C.TARGET) return [r0, c0, r1, c1];
      if (s > C.TARGET) break; // 右に広げると 増えるだけ
    }
    return null;
  }

  /* ---------- 状態 ---------- */
  var S = null, timerT = 0, cdT = 0;
  function curMode() { var m = HM.store.getExtra(GID, 'mode', 'normal'); return MODES.some(function (x) { return x.id === m; }) ? m : 'normal'; }
  function timed() { return S && S.mode !== 'practice'; }

  /* ---------- 今日の盤面：日本時間の日付で 全員同じ盤面・1日1回（記録が残るのは 最初の1回） ----------
   * 始めた時点で その日の1回は 使ったことになる（とちゅうで やめても）。そのあとは 今日の記録を 見せるだけ。
   * localStorage['tashite-ten.daily'] = {date:'YYYY-MM-DD'(日本時間), started, done, score, perMin, maxGroup, clears}
   * （js/kyu-daily.js の slot と同じ形。日付は HM.today() ＝ 日本時間） */
  var DKEY = 'tashite-ten.daily';
  var dslot = {
    read: function () { try { var v = JSON.parse(localStorage.getItem(DKEY) || 'null'); return v && typeof v === 'object' && !Array.isArray(v) ? v : null; } catch (e) { return null; } },
    write: function (v) { try { localStorage.setItem(DKEY, JSON.stringify(v)); } catch (e) { /* 保存できなくても遊べる */ } },
    today: function () { var r = dslot.read(); return r && r.date === HM.today() ? r : null; },
    start: function (seed) { var r = { date: HM.today(), started: true, done: false, score: 0, seed: seed }; dslot.write(r); return r; },
    finish: function (obj) {
      var r = dslot.read() || {};
      if (r.date !== HM.today()) r = { date: HM.today(), started: true };
      if (r.done) return r;
      r.done = true; for (var k in obj) r[k] = obj[k]; dslot.write(r); return r;
    }
  };
  function dailySeed(date) { return HM.hash('tashite-ten:' + date); }
  function dailyText(dr) {
    return dr.done ? '今日の記録 ' + dr.score + '個' + (typeof dr.perMin === 'number' ? '（1分あたり ' + dr.perMin + '個）' : '') + '・また あした'
      : '今日はもう遊びました・また あした';
  }

  function start() {
    var mode = curMode();
    if (mode === 'daily') {
      var dr = dslot.today();
      if (dr && dr.started) { HM.toast('今日の盤面は 1日1回。' + dailyText(dr)); G.paintReady(); G.show('scr-ready'); return; }
      dslot.start(dailySeed(HM.today()));
    }
    var seed = mode === 'daily' ? dailySeed(HM.today()) : (Date.now() ^ Math.floor(Math.random() * 1e9)) >>> 0;
    if (window.__ttSeed !== undefined && mode !== 'daily') seed = window.__ttSeed; // テスト用
    S = { mode: mode, board: makeBoard(seed), score: 0, clears: 0, maxGroup: 0, sel: null, running: false, over: false,
      t0: 0, left: C.TIME, stuck: false, elapsed: 0, seed: seed };
    G.show('scr-play');
    $('#tt-mode').textContent = MODES.filter(function (m) { return m.id === mode; })[0].label + (mode === 'daily' ? ' ' + HM.shortDate(HM.today()) : '') + (mode === 'practice' ? '' : '・2分');
    $('#tt-bottom').hidden = mode !== 'practice';
    $('.tt-sub').classList.toggle('practice', mode === 'practice');
    $('#tt-msg').hidden = true;
    $('#tt-score').textContent = '0';
    setSum(null);
    buildBoard();
    layoutBoard();
    paintTime();
    countdown();
  }
  function countdown() {
    var el = $('#tt-count'), n = C.COUNTDOWN;
    clearInterval(cdT);
    if (S.mode === 'practice' || n <= 0) { el.hidden = true; go(); return; }
    el.hidden = false;
    el.firstChild.textContent = n;
    HM.sound.play('tick');
    cdT = setInterval(function () {
      n--;
      if (n <= 0) { clearInterval(cdT); el.hidden = true; go(); return; }
      el.firstChild.textContent = n;
      el.firstChild.style.animation = 'none'; void el.offsetWidth; el.firstChild.style.animation = '';
      HM.sound.play('tick');
    }, 700);
  }
  function go() {
    if (!S) return;
    S.running = true;
    S.t0 = performance.now();
    HM.sound.play('go');
    HM.sound.bgmStart();
    clearInterval(timerT);
    timerT = setInterval(tickTime, 100);
    checkStuck();
  }
  function tickTime() {
    if (!S || !S.running) return;
    S.elapsed = (performance.now() - S.t0) / 1000;
    if (timed()) {
      var left = Math.max(0, C.TIME - S.elapsed);
      var prev = Math.ceil(S.left);
      S.left = left;
      if (Math.ceil(left) !== prev && left <= 5 && left > 0) HM.sound.play('tick');
      if (left <= 0) { end('time'); return; }
    }
    paintTime();
  }
  function paintTime() {
    if (!S) return;
    if (S.mode === 'practice') {
      var e = Math.floor(S.elapsed);
      $('#tt-time').textContent = Math.floor(e / 60) + ':' + (e % 60 < 10 ? '0' : '') + e % 60;
      $('#tt-timefill').style.transform = 'scaleX(1)';
      return;
    }
    var l = Math.ceil(S.left);
    $('#tt-time').textContent = Math.floor(l / 60) + ':' + (l % 60 < 10 ? '0' : '') + l % 60;
    $('#tt-timefill').style.transform = 'scaleX(' + (S.left / C.TIME).toFixed(4) + ')';
    $('#tt-timebar').classList.toggle('low', S.left <= C.LOW_TIME);
  }

  /* ---------- 盤面の表示 ---------- */
  var cellEls = [];
  function buildBoard() {
    var h = '';
    for (var i = 0; i < S.board.length; i++) h += '<div class="tt-cell v' + S.board[i] + '" data-i="' + i + '">' + (S.board[i] || '') + '</div>';
    $('#tt-board').innerHTML = h;
    cellEls = Array.prototype.slice.call($('#tt-board').children);
  }
  function layoutBoard() {
    var wrap = $('#tt-boardwrap');
    var W = wrap.clientWidth, H = wrap.clientHeight;
    if (!W || !H) return;
    var cell = Math.floor(Math.min(W / C.COLS, H / C.ROWS));
    var bw = cell * C.COLS, bh = cell * C.ROWS;
    var b = $('#tt-board');
    b.style.width = bw + 'px'; b.style.height = bh + 'px';
    b.style.left = Math.floor((W - bw) / 2) + 'px'; b.style.top = Math.floor((H - bh) / 2) + 'px';
    b.style.setProperty('--cs', cell + 'px');
    if (S && S.sel) paintSel();
  }
  window.addEventListener('resize', function () { if (S) layoutBoard(); });

  function setSum(info) {
    var el = $('#tt-sum');
    el.classList.remove('ten', 'over');
    if (!info) { $('#tt-sum-n').textContent = '—'; return; }
    $('#tt-sum-n').textContent = info.sum;
    if (info.sum === C.TARGET) el.classList.add('ten');
    else if (info.sum > C.TARGET) el.classList.add('over');
  }

  /* ---------- なぞって囲む ---------- */
  function cellAt(cx, cy) {
    var r = $('#tt-board').getBoundingClientRect();
    var cs = r.width / C.COLS;
    var c = Math.floor((cx - r.left) / cs), rr = Math.floor((cy - r.top) / cs);
    return { r: Math.max(0, Math.min(C.ROWS - 1, rr)), c: Math.max(0, Math.min(C.COLS - 1, c)),
      inside: cx >= r.left && cx < r.right && cy >= r.top && cy < r.bottom };
  }
  function selRect() {
    var s = S.sel;
    return { r0: Math.min(s.a.r, s.b.r), r1: Math.max(s.a.r, s.b.r), c0: Math.min(s.a.c, s.b.c), c1: Math.max(s.a.c, s.b.c) };
  }
  function paintSel() {
    var el = $('#tt-sel');
    if (!S.sel) { el.hidden = true; setSum(null); return; }
    var q = selRect(), info = rectInfo(S.board, q.r0, q.c0, q.r1, q.c1);
    S.sel.info = info;
    var b = $('#tt-board'), cs = b.getBoundingClientRect().width / C.COLS;
    el.hidden = false;
    el.style.left = (b.offsetLeft + q.c0 * cs - 2) + 'px';
    el.style.top = (b.offsetTop + q.r0 * cs - 2) + 'px';
    el.style.width = ((q.c1 - q.c0 + 1) * cs + 4) + 'px';
    el.style.height = ((q.r1 - q.r0 + 1) * cs + 4) + 'px';
    el.classList.toggle('ten', info.sum === C.TARGET);
    el.classList.toggle('over', info.sum > C.TARGET);
    $('#tt-bubble').textContent = info.sum === C.TARGET ? '10 ✓' : info.sum > C.TARGET ? info.sum + ' ×' : String(info.sum);
    // 吹き出しは 指で かくれないよう 囲みの上（上が つまっていれば 下）
    $('#tt-bubble').classList.toggle('below', q.r0 < 2);
    setSum(info);
    // 囲んでいる数字を うすく 強調
    var on = {};
    for (var r = q.r0; r <= q.r1; r++) for (var c = q.c0; c <= q.c1; c++) on[r * C.COLS + c] = 1;
    cellEls.forEach(function (e, i) { e.classList.toggle('in', !!on[i]); });
    if (info.sum !== S.sel.lastSum) {
      if (info.sum === C.TARGET) { HM.sound.play('ready10'); HM.vibrate(6); }
      S.sel.lastSum = info.sum;
    }
  }
  function clearSelMarks() { cellEls.forEach(function (e) { e.classList.remove('in'); }); }

  function down(cx, cy) {
    if (!S || !S.running || S.over) return false;
    var p = cellAt(cx, cy);
    S.sel = { a: p, b: p, lastSum: -1 };
    paintSel();
    return true;
  }
  function move(cx, cy) {
    if (!S || !S.sel) return;
    var p = cellAt(cx, cy);
    if (p.r === S.sel.b.r && p.c === S.sel.b.c) return;
    S.sel.b = p;
    paintSel();
  }
  function up() {
    if (!S || !S.sel) return;
    var q = selRect(), info = S.sel.info || rectInfo(S.board, q.r0, q.c0, q.r1, q.c1);
    S.sel = null;
    $('#tt-sel').hidden = true;
    clearSelMarks();
    setSum(null);
    if (!S.running || S.over) return;
    if (info.sum === C.TARGET) erase(q, info.n);
    else if (info.n > 1) HM.sound.play('miss');
  }
  /* ---------- 手ざわり（見た目と音だけ。点数・ルールには さわらない） ---------- */
  var FEEL = { CHAIN_MS: 2500, SHAKE_GROUP: 4, SHAKE_CHAIN: 3 };
  function reducedMotion() { try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }
  // 消えた数字が ふくらんで はじける（数字の かげを 盤面の上に 一瞬だけ）
  function puff(cells, cs) {
    var b = $('#tt-board'), wrap = $('#tt-boardwrap'), rm = reducedMotion();
    cells.forEach(function (o, k) {
      var p = document.createElement('div');
      p.className = 'tt-puff v' + o.v + (rm ? ' still' : '');
      p.textContent = o.v;
      p.style.left = (b.offsetLeft + o.c * cs) + 'px';
      p.style.top = (b.offsetTop + o.r * cs) + 'px';
      p.style.width = p.style.height = cs + 'px';
      p.style.fontSize = Math.round(cs * 0.58) + 'px';
      p.style.animationDelay = rm ? '0s' : (k * 0.025).toFixed(3) + 's';
      wrap.appendChild(p);
      setTimeout(function () { p.remove(); }, 650);
    });
  }
  function shake() {
    if (reducedMotion()) return;
    var b = $('#tt-board');
    b.classList.remove('tt-shake'); void b.offsetWidth; b.classList.add('tt-shake');
    clearTimeout(b.__shT); b.__shT = setTimeout(function () { b.classList.remove('tt-shake'); }, 360);
  }
  function erase(q, n) {
    var cs = $('#tt-board').getBoundingClientRect().width / C.COLS;
    var gone = [];
    for (var r = q.r0; r <= q.r1; r++) for (var c = q.c0; c <= q.c1; c++) {
      var i = r * C.COLS + c;
      if (!S.board[i]) continue;
      gone.push({ r: r, c: c, v: S.board[i] });
      S.board[i] = 0;
      var e = cellEls[i];
      e.className = 'tt-cell v0 pop';
      e.textContent = '';
    }
    puff(gone, cs);
    // れんぞく：前に消してから 2.5秒以内なら つながる（表示だけ）
    var now = performance.now();
    S.chain = (S.lastClearAt && now - S.lastClearAt <= FEEL.CHAIN_MS) ? (S.chain || 1) + 1 : 1;
    S.lastClearAt = now;
    if (n >= FEEL.SHAKE_GROUP || S.chain >= FEEL.SHAKE_CHAIN) shake();
    if (S.chain >= 2) HM.sound.play('chain', S.chain);
    S.score += n; S.clears++;
    if (n > S.maxGroup) S.maxGroup = n;
    $('#tt-score').textContent = S.score;
    var sb = $('.scorebox'); sb.classList.remove('bump'); void sb.offsetWidth; sb.classList.add('bump');
    HM.sound.play('clear', n);
    HM.vibrate(12);
    // ＋n を 囲みの ところに
    var f = document.createElement('div');
    f.className = 'float plus';
    f.textContent = '+' + n;
    if (S.chain >= 2) { var ch = document.createElement('small'); ch.className = 'tt-chain'; ch.textContent = 'れんぞく ' + S.chain; f.appendChild(ch); }
    var b = $('#tt-board');
    f.style.left = (b.offsetLeft + (q.c0 + q.c1 + 1) / 2 * cs) + 'px';
    f.style.top = (b.offsetTop + q.r0 * cs - 10) + 'px';
    $('#tt-boardwrap').appendChild(f);
    setTimeout(function () { f.remove(); }, 900);
    checkStuck();
  }
  function checkStuck() {
    if (!S || S.over) return;
    if (!findTen(S.board)) {
      S.stuck = true;
      var m = $('#tt-msg');
      m.hidden = false;
      m.innerHTML = '<b>消せる組はもうありません</b><span>' + S.score + '個で終了</span>';
      HM.sound.play('stuck');
      S.running = false;
      setTimeout(function () { end('stuck'); }, 1400);
    }
  }

  var activePid = null;
  var wrapEl = $('#tt-boardwrap');
  wrapEl.addEventListener('pointerdown', function (e) {
    if (activePid !== null) return;
    if (down(e.clientX, e.clientY)) { activePid = e.pointerId; e.preventDefault(); try { wrapEl.setPointerCapture(e.pointerId); } catch (x) { /* noop */ } }
  });
  wrapEl.addEventListener('pointermove', function (e) { if (e.pointerId === activePid) { e.preventDefault(); move(e.clientX, e.clientY); } });
  wrapEl.addEventListener('pointerup', function (e) { if (e.pointerId === activePid) { activePid = null; up(); } });
  wrapEl.addEventListener('pointercancel', function (e) {
    if (e.pointerId === activePid) { activePid = null; if (S) { S.sel = null; $('#tt-sel').hidden = true; clearSelMarks(); setSum(null); } }
  });
  $('#scr-play').addEventListener('touchmove', function (e) { e.preventDefault(); }, { passive: false });

  /* ---------- おわり ---------- */
  function end(why) {
    if (!S || S.over) return;
    S.over = true; S.running = false;
    if (S.sel) { S.sel = null; $('#tt-sel').hidden = true; clearSelMarks(); }
    clearInterval(timerT); clearInterval(cdT);
    HM.sound.bgmStop();
    var el = S.mode === 'practice' ? S.elapsed : Math.min(C.TIME, S.elapsed);
    if (why === 'time') { HM.sound.play('timeup'); el = C.TIME; }
    S.why = why;
    var mins = S.mode === 'practice' ? Math.max(el, 1) / 60 : C.TIME / 60;
    var perMin = Math.round(S.score / mins * 10) / 10;
    var st = S;
    setTimeout(function () { finish(st, perMin, el); }, why === 'time' ? 700 : 200);
  }
  function finish(st, perMin, el) {
    var left = st.mode === 'practice' ? 0 : Math.max(0, Math.round(C.TIME - el));
    var rec = { score: st.score, perMin: perMin, maxGroup: st.maxGroup, clears: st.clears, stuck: st.stuck, mode: st.mode, left: left };
    HM.store.addStat(GID, 'total', st.score);
    HM.store.addStat(GID, 'clearsTotal', st.clears);
    HM.store.maxStat(GID, 'maxGroup', st.maxGroup);
    if (st.mode !== 'practice') HM.store.maxStat(GID, 'bestPerMin', perMin);
    if (st.mode === 'daily') {
      dslot.finish({ score: st.score, perMin: perMin, maxGroup: st.maxGroup, clears: st.clears });
      var days = HM.store.getExtra(GID, 'dailyDays', '');
      if (typeof days !== 'string') days = '';
      if (days.indexOf(HM.today()) < 0) { days = (days ? days + ',' : '') + HM.today(); HM.store.setExtra(GID, 'dailyDays', days.split(',').slice(-120).join(',')); }
    }
    var notes = [];
    if (st.stuck) notes.push('消せる組がなくなりました' + (left ? '（残り' + left + '秒）' : ''));
    if (st.mode === 'daily') notes.push('今日の盤面（' + HM.shortDate(HM.today()) + '）は 全員同じ・1日1回。また あした 新しい盤面');
    var remain = st.board.filter(function (v) { return v; }).length;
    var share = [st.score + '個' + (st.mode === 'practice' ? '' : '（1分あたり ' + perMin + '個）') + '・一度に最大 ' + st.maxGroup + '個'];
    if (st.mode === 'daily') share.unshift('今日の盤面 ' + HM.today());
    G.finish({
      rec: rec, mode: st.mode,
      subHTML: '<div class="tt-sub-line" id="res-permin">' + (st.mode === 'practice' ? '時間 ' + fmtSec(el) : '1分あたり ' + perMin + '個') + '</div>',
      stats: [[st.maxGroup + '<small>個</small>', '一度に最大', 'res-maxg'],
        [st.clears + '<small>回</small>', '消した回数', 'res-clears'], [remain + '<small>個</small>', '残った数字', 'res-remain']],
      notes: notes,
      shareLines: share,
      cardLines: [(st.mode === 'practice' ? '時間 ' + fmtSec(el) : '1分あたり ' + perMin + '個'), '一度に最大 ' + st.maxGroup + '個・消した回数 ' + st.clears + '回'],
      afterShow: st.mode === 'daily' ? function (el) {
        // 今日の盤面は 1日1回：「もう一回」は 通常で
        var a = el.querySelector('#again'); if (!a) return;
        var b = a.cloneNode(false); b.textContent = '通常で もう一回'; a.parentNode.replaceChild(b, a);
        b.addEventListener('click', function () { HM.store.setExtra(GID, 'mode', 'normal'); G.start(); });
      } : null
    });
    S = null;
  }
  function fmtSec(s) { s = Math.floor(s); return Math.floor(s / 60) + ':' + (s % 60 < 10 ? '0' : '') + s % 60; }

  function quit() {
    if (!S) return;
    HM.sound.play('tap');
    clearInterval(timerT); clearInterval(cdT);
    HM.sound.bgmStop();
    S = null;
    G.paintReady();
    G.show('scr-ready');
  }
  $('#quit').addEventListener('click', quit);
  $('#tt-end').addEventListener('click', function () { if (S && S.mode === 'practice') { HM.sound.play('tap'); end('end'); } });

  /* ---------- 記録の統計 ---------- */
  function recordsExtra() {
    var st = function (k) { return HM.store.stat(GID, k); };
    var row = function (a, b, u) { return '<tr><th>' + a + '</th><td>' + b + (u ? '<small>' + u + '</small>' : '') + '</td></tr>'; };
    var avgPM = function (m) {
      var h = HM.store.modeStats(GID, m).history.slice(-10);
      if (!h.length) return '—';
      var t = 0; h.forEach(function (r) { t += r.perMin || 0; });
      return Math.round(t / h.length * 10) / 10;
    };
    var days = String(HM.store.getExtra(GID, 'dailyDays', '') || '').split(',').filter(HM.isDate).length;
    return '<div class="panel" id="tt-stats"><h3>通算の統計</h3><table class="stat-table">' +
      row('通算プレイ', HM.store.totalPlays(GID), '回') +
      row('通算で消した数', st('total').toLocaleString('ja-JP'), '個') +
      row('1分あたり（最高）', st('bestPerMin') || '—', st('bestPerMin') ? '個' : '') +
      row('1分あたり（通常・直近10回の平均）', avgPM('normal'), avgPM('normal') === '—' ? '' : '個') +
      row('一度に消した最大', st('maxGroup'), '個') +
      row('今日の盤面を遊んだ日', days, '日') +
      '</table></div>';
  }

  /* ---------- タイトルの絵・お手本 ---------- */
  function heroSVG() {
    var r = HM.rng(7), s = '<svg viewBox="0 0 300 150" aria-hidden="true"><rect width="300" height="150" fill="#12171b"/>';
    var vals = [];
    for (var i = 0; i < 40; i++) vals.push(1 + Math.floor(r() * 9));
    vals[11] = 3; vals[12] = 7; vals[21] = 0; vals[22] = 0; vals[13] = 0; vals[23] = 0;
    for (var k = 0; k < 40; k++) {
      var x = 14 + (k % 10) * 27.5, y = 12 + Math.floor(k / 10) * 32;
      var inSel = (k === 11 || k === 12 || k === 21 || k === 22);
      s += '<rect x="' + x + '" y="' + y + '" width="25" height="29" rx="5" fill="' + (inSel ? '#1d3a35' : '#1a2026') + '"/>';
      if (vals[k]) s += '<text x="' + (x + 12.5) + '" y="' + (y + 21) + '" font-size="17" font-weight="700" text-anchor="middle" fill="' + (inSel ? '#5fc9b0' : '#cdd6da') + '" font-family="sans-serif">' + vals[k] + '</text>';
    }
    s += '<rect x="38.5" y="42" width="58" height="66" rx="6" fill="none" stroke="#5fc9b0" stroke-width="3"/>' +
      '<rect x="100" y="66" width="38" height="18" rx="9" fill="#5fc9b0"/><text x="119" y="79" font-size="12" font-weight="900" text-anchor="middle" fill="#04201a" font-family="sans-serif">10 ✓</text></svg>';
    return s;
  }
  function tutorial(G2, stage) {
    var vals = [2, 5, 1, 7, 3, 6, 4, 9, 8, 1, 3, 2];
    var h = '<div class="tut-grid" id="tut-grid">';
    vals.forEach(function (v, i) { h += '<div class="tt-cell v' + v + '" data-t="' + i + '">' + v + '</div>'; });
    h += '<div class="tt-sel" id="tut-sel" hidden><span class="tt-bubble" id="tut-bub"></span></div></div>';
    stage.innerHTML = h;
    var hand = G2.tutHand();
    var grid = $('#tut-grid'), sel = $('#tut-sel');
    var cs = 0;
    function cellR(i) { var e = grid.children[i]; return { x: e.offsetLeft, y: e.offsetTop, w: e.offsetWidth, h: e.offsetHeight }; }
    function box(a, b, sum) {
      var A = cellR(a), B = cellR(b);
      sel.hidden = false;
      sel.style.left = (A.x - 2) + 'px'; sel.style.top = (A.y - 2) + 'px';
      sel.style.width = (B.x + B.w - A.x + 4) + 'px'; sel.style.height = (B.y + B.h - A.y + 4) + 'px';
      sel.classList.toggle('ten', sum === 10); sel.classList.toggle('over', sum > 10);
      $('#tut-bub').textContent = sum === 10 ? '10 ✓' : sum > 10 ? sum + ' ×' : String(sum);
    }
    function handAt(i) { var R = cellR(i), gr = grid.getBoundingClientRect(), sr = $('#tut-stage').getBoundingClientRect(); G2.moveHand(hand, gr.left - sr.left + R.x + R.w / 2, gr.top - sr.top + R.y + R.h / 2); }
    G2.tutCap('数字を<em>指でなぞって四角く囲む</em>');
    G2.tutAt(500, function () { handAt(0); });
    G2.tutAt(1300, function () { G2.tap(hand); box(0, 0, 2); });
    G2.tutAt(1900, function () { handAt(1); box(0, 1, 7); G2.tutCap('囲んでいる間は <em>合計</em> がずっと見える'); });
    G2.tutAt(2700, function () { handAt(5); box(0, 5, 14); G2.tutCap('10を超えると <em>×</em>。指を戻せば 囲みも戻る'); });
    G2.tutAt(3900, function () { handAt(4); box(4, 4, 3); });
    G2.tutAt(4300, function () { handAt(3); box(3, 4, 10); HM.sound.play('ready10'); G2.tutCap('合計が<em>ちょうど10</em>で 枠が光って ✓'); });
    G2.tutAt(5400, function () {
      sel.hidden = true;
      [3, 4].forEach(function (i) { var e = grid.children[i]; e.className = 'tt-cell v0 pop'; e.textContent = ''; });
      HM.sound.play('clear', 2);
      G2.tutCap('指を離すと消える。<em>2分</em>で 消した数字の数が スコア（空いたますは 0）');
    });
    G2.tutAt(7000, function () { G2.tutDone(); });
  }

  /* ---------- 外まわり ---------- */
  var G = HM.shell({
    id: GID, tag: 'TEN SQUARE', title: 'テンスクエア', unit: '個',
    modes: MODES, mode: curMode,
    catch: '囲んで、足して、ちょうど10。2分で何個消せるか',
    kyuTut: 'ゆびで かこんで、あわせて 10 に しよう',
    kyuResult: function (r) { return r.rec.score > 0 ? 'おつかれさま！ よく 見つけたね' : 'おつかれさま！ 10 の くみあわせ、さがしてみてね'; },
    hero: heroSVG(),
    readyExtra: '<div class="seg seg3" id="mode-seg" role="group" aria-label="モード">' +
      '<button class="seg-btn" data-mode="normal">通常<small>2分</small></button>' +
      '<button class="seg-btn" data-mode="daily">今日の盤面<small id="daily-date"></small></button>' +
      '<button class="seg-btn" data-mode="practice">練習<small>時間なし</small></button></div>' +
      '<p class="daily-note" id="daily-note" hidden></p>',
    onPaintReady: function () {
      var m = curMode();
      document.querySelectorAll('#mode-seg .seg-btn').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-mode') === m ? 'true' : 'false'); });
      $('#daily-date').textContent = HM.shortDate(HM.today()) + '・2分';
      var dr = dslot.today(), used = m === 'daily' && !!(dr && dr.started);
      var sb = $('#start');
      sb.classList.toggle('done', used);
      sb.textContent = used ? (dr.done ? '今日の記録 ' + dr.score + '個' : '今日は遊びました') : 'プレイ';
      var note = $('#daily-note');
      note.hidden = m !== 'daily';
      note.textContent = used ? dailyText(dr) : '今日の盤面は 全員同じ。2分・1日1回（始めたら その日の1回）';
    },
    recordsExtra: recordsExtra,
    tutorial: tutorial,
    onStart: start,
    badgeOK: function (id, rec) {
      var timedRec = rec.mode !== 'practice';
      switch (id) {
        case 's40': return timedRec && rec.score >= 40;
        case 's70': return timedRec && rec.score >= 70;
        case 's100': return timedRec && rec.score >= 100;
        case 's130': return timedRec && rec.score >= 130;
        case 'g4': return rec.maxGroup >= 4;
        case 'g6': return rec.maxGroup >= 6;
        case 'pace60': return timedRec && rec.score >= 120;
        case 'daily1': return rec.mode === 'daily';
        case 'daily5': return String(HM.store.getExtra(GID, 'dailyDays', '') || '').split(',').filter(HM.isDate).length >= 5;
        case 'clean': return rec.stuck === true;
        case 'plays10': return HM.store.totalPlays(GID) >= 10;
        case 'total1000': return HM.store.stat(GID, 'total') >= 1000;
      }
      return false;
    }
  });
  document.querySelectorAll('#mode-seg .seg-btn').forEach(function (b) {
    b.addEventListener('click', function () { HM.sound.play('tap'); HM.store.setExtra(GID, 'mode', b.getAttribute('data-mode')); G.paintReady(); });
  });
  HM.sound.addSE({
    ready10: function (t, a, tone) { tone(988, t, 0.06, 'sine', 0.07); tone(1319, t + 0.05, 0.1, 'sine', 0.06); },
    clear: function (t, n, tone, noise) {
      noise(t, 0.05, 0.08, 3200, 1);
      var f = 520 + Math.min(8, n || 2) * 40;
      tone(f, t, 0.12, 'triangle', 0.15, null, f * 1.5);
      tone(f * 2, t + 0.04, 0.1, 'sine', 0.04);
    },
    chain: function (t, k, tone) {
      var f = 660 * Math.pow(2, Math.min(7, (k || 2) - 2) / 12 * 2);
      tone(f, t + 0.06, 0.08, 'sine', 0.05); tone(f * 1.25, t + 0.12, 0.12, 'sine', 0.05);
    },
    miss: function (t, a, tone) { tone(200, t, 0.06, 'sine', 0.05); },
    stuck: function (t, a, tone) { tone(392, t, 0.2, 'triangle', 0.08); tone(330, t + 0.18, 0.3, 'triangle', 0.08); },
    timeup: function (t, a, tone) { tone(880, t, 0.15, 'square', 0.05); tone(660, t + 0.15, 0.3, 'square', 0.05); }
  });
  HM.sound.setBgm({ bpm: 104, vol: 0.014, chords: [[261.63, 329.63, 392.0], [220.0, 277.18, 329.63], [246.94, 293.66, 369.99], [196.0, 246.94, 293.66]], pattern: [0, 1, 2, 1, 0, 2, 1, 2] });

  /* ---------- テスト用の窓口（遊びには使わない） ---------- */
  window.__tt = {
    G: G, C: C,
    state: function () {
      if (!S) return null;
      return { score: S.score, clears: S.clears, maxGroup: S.maxGroup, running: S.running, over: S.over, left: S.left, mode: S.mode,
        board: S.board.slice(), sel: S.sel ? Object.assign(selRect(), { sum: S.sel.info ? S.sel.info.sum : null }) : null, stuck: S.stuck, seed: S.seed };
    },
    skipCountdown: function () { if (S && !S.running && !S.over) { clearInterval(cdT); $('#tt-count').hidden = true; go(); } },
    setBoard: function (b) { if (!S) return; S.board = b.slice(); buildBoard(); layoutBoard(); },
    setLeft: function (sec) { if (S && S.running) S.t0 = performance.now() - (C.TIME - sec) * 1000; },
    cellXY: function (r, c) { var b = $('#tt-board').getBoundingClientRect(), cs = b.width / C.COLS; return { x: b.left + (c + 0.5) * cs, y: b.top + (r + 0.5) * cs, cs: cs }; },
    makeBoard: makeBoard, findTen: findTen, rectInfo: rectInfo, dailySeed: dailySeed, dailyKey: DKEY, dailyToday: function () { return dslot.today(); },
    checkStuck: checkStuck, FEEL: FEEL
  };

  G.firstTutorial();
})();
