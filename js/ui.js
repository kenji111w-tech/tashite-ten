/* 共通の画面部品：モーダル・設定・グラフ・スタンプカード・共有・図形アイコン */
(function () {
  'use strict';
  var HM = (window.HM = window.HM || {});

  HM.$ = function (sel, root) { return (root || document).querySelector(sel); };
  HM.esc = function (s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };

  /* ---------- 図形（色のしるし） ---------- */
  var SHAPES = {
    circle: '<circle cx="50" cy="50" r="38"/>',
    square: '<rect x="15" y="15" width="70" height="70" rx="6"/>',
    triangle: '<path d="M50 10 L91 84 L9 84 Z"/>',
    diamond: '<path d="M50 6 L94 50 L50 94 L6 50 Z"/>',
    star: '<path d="M50 6 L61.8 37.6 L95.6 38.9 L69 59.7 L78.2 92.1 L50 73.5 L21.8 92.1 L31 59.7 L4.4 38.9 L38.2 37.6 Z"/>',
    cross: '<path d="M36 8 H64 V36 H92 V64 H64 V92 H36 V64 H8 V36 H36 Z"/>'
  };
  HM.shapeSVG = function (shape, cls) {
    return '<svg class="shape ' + (cls || '') + '" viewBox="0 0 100 100" aria-hidden="true">' + (SHAPES[shape] || '') + '</svg>';
  };

  /* お題アイコン（自前の図）：ひらいた本／パレット */
  HM.icon = {
    book: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M6 14c9-4 18-4 26 2v38c-8-6-17-6-26-2z" fill="#fff" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/><path d="M58 14c-9-4-18-4-26 2v38c8-6 17-6 26-2z" fill="#fff" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/><path d="M12 24h13M12 32h13M12 40h10M39 24h13M39 32h13M39 40h10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>',
    palette: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M32 6C16 6 5 17 5 31c0 14 11 26 25 26 5 0 6-3 5-6-1-4 1-7 5-7h6c8 0 13-5 13-12C59 17 47 6 32 6z" fill="#fff" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/><circle cx="18" cy="28" r="5" fill="#D55E00"/><circle cx="27" cy="17" r="5" fill="#F0E442" stroke="#555" stroke-width="1"/><circle cx="40" cy="17" r="5" fill="#009E73"/><circle cx="48" cy="29" r="5" fill="#0072B2"/></svg>',
    gear: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path fill="currentColor" d="M27 4h10l2 8 6 3 7-4 7 7-4 7 3 6 8 2v10l-8 2-3 6 4 7-7 7-7-4-6 3-2 8H27l-2-8-6-3-7 4-7-7 4-7-3-6-8-2V27l8-2 3-6-4-7 7-7 7 4 6-3z"/><circle cx="32" cy="32" r="10" style="fill:var(--card)"/></svg>',
    stamp: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><rect x="8" y="8" width="48" height="48" rx="10" fill="none" stroke="currentColor" stroke-width="4"/><path d="M8 24h48M24 8v48" stroke="currentColor" stroke-width="4"/><circle cx="40" cy="40" r="9" fill="currentColor"/></svg>',
    graph: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M8 8v48h48" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"/><path d="M14 44l12-14 10 8 16-20" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="52" cy="18" r="5" fill="currentColor"/></svg>',
    back: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M40 12L20 32l20 20" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    speaker: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M8 24h12l16-12v40L20 40H8z" fill="currentColor"/><path d="M44 22c5 5 5 15 0 20M50 16c9 9 9 23 0 32" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>',
    medal: '<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><path d="M18 4h12l4 16H22zM46 4H34l-4 16h12z" fill="currentColor"/><circle cx="32" cy="40" r="18" fill="none" stroke="currentColor" stroke-width="5"/><path d="M32 30l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z" fill="currentColor"/></svg>',
    hand: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M24 34V10a5 5 0 0110 0v18l14 3c5 1 8 5 7 10l-3 13c-1 4-4 6-8 6H30c-3 0-5-1-7-4l-10-14c-2-3-1-6 2-7 2-1 5 0 6 2z" fill="#fff" stroke="#222" stroke-width="3.5" stroke-linejoin="round"/></svg>'
  };

  /* ---------- モーダル ---------- */
  HM.openModal = function (id) {
    var m = document.getElementById(id);
    if (!m) return;
    m.hidden = false;
    m.classList.add('open');
    m._openedAt = Date.now();
    var f = m.querySelector('[data-close]');
    if (f) f.focus({ preventScroll: true });
  };
  HM.closeModal = function (id) {
    var m = document.getElementById(id);
    if (!m) return;
    m.classList.remove('open');
    m.hidden = true;
  };
  document.addEventListener('click', function (e) {
    var c = e.target.closest && e.target.closest('[data-close]');
    if (c) { var m = c.closest('.modal'); if (m) HM.closeModal(m.id); }
    // まわりの タップで とじる。ただし ひらいた 直後（0.6秒）は とじない（④で うまれた ときの「なまえ」など、連打で すぐ きえないように）
    else if (e.target.classList && e.target.classList.contains('modal') && !(Date.now() - (e.target._openedAt || 0) < 600)) HM.closeModal(e.target.id);
  });

  /* ---------- 設定（効果音・BGM・色の見分けサポート・振動） ---------- */
  HM.settingsHTML = function (opts) {
    opts = opts || {};
    return '' +
      '<div class="modal" id="settings" hidden role="dialog" aria-modal="true" aria-labelledby="settings-title">' +
      '<div class="sheet">' +
      '<h2 id="settings-title">設定</h2>' +
      '<div class="setting-row"><span>効果音</span><button class="switch" data-setting="se" role="switch"></button></div>' +
      '<div class="setting-row"><span>BGM</span><button class="switch" data-setting="bgm" role="switch"></button></div>' +
      '<div class="setting-row"><span>色覚サポート<small class="setting-note">色に模様・文字を添える</small></span><button class="switch" data-setting="cvd" role="switch"></button></div>' +
      '<div class="setting-row"><span>振動<small class="setting-note">対応端末のみ</small></span><button class="switch" data-setting="vibe" role="switch"></button></div>' +
      (opts.extra || '') +
      '<button class="btn wide" data-close>閉じる</button>' +
      '</div></div>';
  };
  HM.bindSettings = function (root) {
    var btns = (root || document).querySelectorAll('[data-setting]');
    function paint() {
      var s = HM.store.settings();
      btns.forEach(function (b) {
        var on = !!s[b.getAttribute('data-setting')];
        b.setAttribute('aria-checked', on ? 'true' : 'false');
        b.classList.toggle('on', on);
        b.textContent = on ? 'ON' : 'OFF';
      });
    }
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-setting');
        HM.store.setSetting(k, !HM.store.settings()[k]);
        paint();
        HM.applyPrefs();
        HM.sound.refresh();
        HM.sound.play('tap');
      });
    });
    paint();
    return paint;
  };

  /* 設定を画面に反映（色の見分けサポートは <html class="cvd">） */
  HM.applyPrefs = function () {
    var s = HM.store.settings();
    document.documentElement.classList.toggle('cvd', !!s.cvd);
    if (typeof HM.onPrefs === 'function') HM.onPrefs(s);
  };
  HM.applyPrefs();

  /* ---------- 記録（ベスト・前回・14日グラフ）のモーダル ---------- */
  HM.recordsHTML = function () {
    return '<div class="modal" id="records" hidden role="dialog" aria-modal="true" aria-labelledby="records-title">' +
      '<div class="sheet"><h2 id="records-title">記録</h2><div id="records-body"></div>' +
      '<button class="btn wide" data-close>閉じる</button></div></div>';
  };
  function avgOf(hist, f) {
    var a = hist.slice(-10);
    if (!a.length) return '—';
    var t = 0; a.forEach(function (r) { t += r.score; });
    return HM.esc(f(Math.round(t / a.length * 10) / 10));
  }
  /* modes: [{id:'normal', label:'ふつう', unit:'点'}] */
  HM.paintRecords = function (gameId, modes, extraHTML) {
    var h = '';
    modes.forEach(function (m) {
      var st = HM.store.modeStats(gameId, m.id);
      var f = m.fmt || String;
      h += '<div class="panel rec-panel" data-mode="' + m.id + '"><h3>' + HM.esc(m.label) + '</h3>' +
        '<div class="rec-nums"><div><span>ベスト</span><b>' + (st.best === null ? '—' : HM.esc(f(st.best)) + '<small>' + m.unit + '</small>') + '</b></div>' +
        '<div><span>前回</span><b>' + (st.last ? HM.esc(f(st.last.score)) + '<small>' + m.unit + '</small>' : '—') + '</b></div>' +
        '<div><span>プレイ回数</span><b>' + st.plays + '<small>回</small></b></div>' +
        '<div><span>直近10回の平均</span><b>' + avgOf(st.history, f) + '</b></div></div>' +
        HM.sparkline(HM.store.dailySeries(gameId, m.id, 14), { label: m.label + 'の直近14日' }) + '</div>';
    });
    HM.$('#records-body').innerHTML = h + (extraHTML || '');
  };

  /* ---------- 小さな折れ線グラフ（直近 n 日） ---------- */
  HM.sparkline = function (series, opts) {
    opts = opts || {};
    var W = 320, H = 120, padL = 10, padR = 10, padT = 22, padB = 24;
    var vals = series.map(function (p) { return p.v; }).filter(function (v) { return v !== null; });
    var n = series.length;
    var x = function (i) { return padL + (W - padL - padR) * (n === 1 ? 0.5 : i / (n - 1)); };
    var svg = '<svg class="spark" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + HM.esc(opts.label || '直近の記録') + '">';
    // 目盛り（日付）
    svg += '<line x1="' + padL + '" y1="' + (H - padB) + '" x2="' + (W - padR) + '" y2="' + (H - padB) + '" class="axis"/>';
    series.forEach(function (p, i) {
      var tick = (i === 0 || i === n - 1 || i === Math.floor((n - 1) / 2));
      svg += '<circle cx="' + x(i) + '" cy="' + (H - padB) + '" r="1.6" class="dot0"/>';
      if (tick) svg += '<text x="' + x(i) + '" y="' + (H - 6) + '" class="lbl" text-anchor="' + (i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle') + '">' + (i === n - 1 ? '今日' : HM.shortDate(p.d)) + '</text>';
    });
    if (!vals.length) {
      svg += '<text x="' + W / 2 + '" y="' + (H / 2) + '" class="lbl" text-anchor="middle">まだ記録がありません</text></svg>';
      return svg;
    }
    var max = Math.max.apply(null, vals), min = Math.min.apply(null, vals);
    if (max === min) { max += 1; min = Math.max(0, min - 1); }
    var y = function (v) { return padT + (H - padT - padB - 6) * (1 - (v - min) / (max - min)); };
    var pts = [];
    series.forEach(function (p, i) { if (p.v !== null) pts.push([x(i), y(p.v), p.v, i]); });
    if (pts.length > 1) {
      svg += '<polyline class="line" points="' + pts.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') + '"/>';
    }
    pts.forEach(function (p, k) {
      var last = p[3] === n - 1;
      svg += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="' + (last ? 5.5 : 4) + '" class="' + (last ? 'pt now' : 'pt') + '"/>';
      if (last || k === pts.length - 1 || p[2] === Math.max.apply(null, vals)) {
        var anchor = p[0] > W - 40 ? 'end' : p[0] < 40 ? 'start' : 'middle';
        var tx = anchor === 'end' ? Math.min(W - 2, p[0] + 6) : anchor === 'start' ? Math.max(2, p[0] - 6) : p[0];
        svg += '<text x="' + tx.toFixed(1) + '" y="' + (p[1] - 9).toFixed(1) + '" class="val" text-anchor="' + anchor + '">' + p[2] + '</text>';
      }
    });
    svg += '</svg>';
    return svg;
  };

  /* ---------- スタンプカード（月のカレンダー） ---------- */
  HM.stampSVG = function (k) {
    // オリジナルの丸いはんこ：花びら＋まる
    var rot = (k * 37) % 30 - 15;
    return '<svg class="stamp-mark" viewBox="0 0 60 60" aria-hidden="true" style="transform:rotate(' + rot + 'deg)">' +
      '<circle cx="30" cy="30" r="25" fill="none" stroke="currentColor" stroke-width="3.5"/>' +
      '<circle cx="30" cy="30" r="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="3 3"/>' +
      '<path d="M30 17c3 6 3 6 9 5-3 5-3 5 2 9-6 1-6 1-6 7-4-4-4-4-9 0 0-6 0-6-6-7 5-4 5-4 2-9 6 1 6 1 8-5z" fill="currentColor"/>' +
      '</svg>';
  };
  HM.renderCalendar = function (el, y, m) {
    var stamps = HM.store.stamps();
    var today = HM.today();
    var first = new Date(Date.UTC(y, m - 1, 1)).getUTCDay();
    var days = new Date(Date.UTC(y, m, 0)).getUTCDate();
    var count = 0;
    var h = '<div class="cal-head">' + ['日', '月', '火', '水', '木', '金', '土'].map(function (w, i) {
      return '<span class="' + (i === 0 ? 'sun' : i === 6 ? 'sat' : '') + '">' + w + '</span>';
    }).join('') + '</div><div class="cal-grid">';
    for (var i = 0; i < first; i++) h += '<span class="cal-cell empty"></span>';
    for (var d = 1; d <= days; d++) {
      var key = HM.ymd(y, m, d);
      var has = stamps[key] && stamps[key].length;
      if (has) count++;
      h += '<span class="cal-cell' + (has ? ' stamped' : '') + (key === today ? ' today' : '') + '" data-date="' + key + '">' +
        '<b>' + d + '</b>' + (has ? HM.stampSVG(d) : '') + '</span>';
    }
    h += '</div>';
    el.innerHTML = h;
    return count;
  };
  HM.stampCardHTML = function () {
    return '<div class="modal" id="stampcard" hidden role="dialog" aria-modal="true" aria-labelledby="stamp-title">' +
      '<div class="sheet">' +
      '<h2 id="stamp-title">スタンプ</h2>' +
      '<div class="cal-nav"><button class="btn small" id="cal-prev" aria-label="前の月">‹</button><span id="cal-title"></span><button class="btn small" id="cal-next" aria-label="次の月">›</button></div>' +
      '<div id="cal"></div>' +
      '<p class="cal-sum" id="cal-sum"></p>' +
      '<button class="btn wide" data-close>閉じる</button>' +
      '</div></div>';
  };
  HM.bindStampCard = function () {
    var t = HM.parseDate(HM.today());
    var cur = { y: t.y, m: t.m };
    function paint() {
      var n = HM.renderCalendar(HM.$('#cal'), cur.y, cur.m);
      HM.$('#cal-title').textContent = cur.y + '年 ' + cur.m + '月';
      HM.$('#cal-sum').innerHTML = '今月 <b>' + n + '</b>日　連続 <b>' + HM.store.streak() + '</b>日';
      var tt = HM.parseDate(HM.today());
      HM.$('#cal-next').disabled = (cur.y > tt.y || (cur.y === tt.y && cur.m >= tt.m));
    }
    HM.$('#cal-prev').addEventListener('click', function () { cur.m--; if (cur.m < 1) { cur.m = 12; cur.y--; } paint(); });
    HM.$('#cal-next').addEventListener('click', function () { cur.m++; if (cur.m > 12) { cur.m = 1; cur.y++; } paint(); });
    return function () { var tt = HM.parseDate(HM.today()); cur = { y: tt.y, m: tt.m }; paint(); };
  };

  /* ---------- 共有（絵文字・LINE・コピー） ---------- */
  HM.bar = function (ratio, n) {
    n = n || 10;
    var k = Math.max(0, Math.min(n, Math.round(ratio * n)));
    return new Array(k + 1).join('🟩') + new Array(n - k + 1).join('⬜');
  };
  HM.shareURL = function () {
    if (/^https?:/.test(location.protocol)) {
      return location.href.replace(/games\/[^/?#]*(\?[^#]*)?(#.*)?$/, '').replace(/index\.html(\?.*)?$/, '').replace(/[?#].*$/, '');
    }
    return '';
  };
  HM.lineURL = function (text) {
    return 'https://line.me/R/share?text=' + encodeURIComponent(text);
  };
  HM.copyText = function (text) {
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.top = '-1000px';
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      return Promise.resolve(ok);
    }
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }, fallback);
    }
    return fallback();
  };
  HM.toast = function (msg) {
    var t = document.getElementById('toast');
    if (!t) { t = document.createElement('div'); t.id = 'toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.textContent = msg;
    t.classList.remove('show'); void t.offsetWidth; t.classList.add('show');
    clearTimeout(HM._toastT);
    HM._toastT = setTimeout(function () { t.classList.remove('show'); }, 1800);
  };
  /* 共有ボタンのまとまり。text はその時点の文字列 */
  HM.shareBlockHTML = function (text) {
    return '<div class="share">' +
      '<pre class="share-text" id="share-text">' + HM.esc(text) + '</pre>' +
      '<div class="share-btns">' +
      '<a class="btn line" id="share-line" href="' + HM.esc(HM.lineURL(text)) + '" target="_blank" rel="noopener">LINEで送る</a>' +
      '<button class="btn" id="share-copy">コピー</button>' +
      '</div></div>';
  };
  HM.bindShare = function (text) {
    var b = document.getElementById('share-copy');
    if (b) b.addEventListener('click', function () {
      HM.copyText(text).then(function (ok) { HM.toast(ok ? 'コピーしました' : 'コピーできませんでした'); });
    });
  };
  /* このゲームの URL（問い合わせ部分なし） */
  HM.selfURL = function () {
    if (!/^https?:/.test(location.protocol)) return '';
    return location.href.replace(/[?#].*$/, '').replace(/index\.html$/, '');
  };
  /* ---------- 実績（バッジ） ---------- */
  HM.badgeSVG = function (got) {
    return '<svg class="medal" viewBox="0 0 60 60" aria-hidden="true">' +
      '<path d="M30 4l22 12v24L30 56 8 40V16z" fill="' + (got ? 'var(--accent)' : 'none') + '" stroke="' + (got ? 'var(--accent)' : '#4a525d') + '" stroke-width="3"' + (got ? '' : ' stroke-dasharray="4 3"') + '/>' +
      '</svg>';
  };
  HM.badgeItemHTML = function (b, got, fresh) {
    return '<li class="badge-item' + (got ? ' got' : '') + (fresh ? ' fresh' : '') + '" data-badge="' + b.id + '">' +
      '<span class="medal-wrap">' + HM.badgeSVG(got) + '<b>' + HM.esc(got ? b.mark : '？') + '</b></span>' +
      '<span class="b-text"><b>' + HM.esc(b.name) + (got ? ' <small class="b-ok">解除</small>' : '') + '</b><small>' + HM.esc(b.desc) + '</small></span></li>';
  };
  HM.badgesHTML = function () {
    return '<div class="modal" id="badges" hidden role="dialog" aria-modal="true" aria-labelledby="badges-title">' +
      '<div class="sheet"><h2 id="badges-title">実績</h2><div id="badges-body"></div>' +
      '<button class="btn wide" data-close>閉じる</button></div></div>';
  };
  /* ids: 表示するゲームの id の配列 */
  HM.paintBadges = function (ids) {
    var h = '';
    ids.forEach(function (id) {
      var list = HM.BADGES[id] || [];
      if (!list.length) return;
      var got = HM.store.badges(id);
      h += '<div class="panel badge-panel" data-game="' + id + '"><h3>解除 ' + HM.badgeGot(id) + ' / ' + list.length + '</h3><ul class="badge-list">' +
        list.map(function (b) { return HM.badgeItemHTML(b, !!got[b.id]); }).join('') + '</ul></div>';
    });
    HM.$('#badges-body').innerHTML = h;
  };
})();
