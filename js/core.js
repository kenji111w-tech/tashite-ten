/* 共通の土台（日付・乱数・記録の保存）。すべて window.HM にぶら下げる。外部ライブラリなし。 */
(function () {
  'use strict';
  var HM = (window.HM = window.HM || {});

  /* ---------- 日付（JST 固定） ---------- */
  function jstParts(d) {
    var t = new Date((d ? d.getTime() : Date.now()) + 9 * 3600 * 1000);
    return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate(), wd: t.getUTCDay() };
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(y, m, d) { return y + '-' + pad(m) + '-' + pad(d); }
  HM.today = function () {
    if (HM._fakeToday) return HM._fakeToday; // テスト用（URL ?today= では変えない）
    var p = jstParts();
    return ymd(p.y, p.m, p.d);
  };
  HM.ymd = ymd;
  HM.parseDate = function (s) {
    var a = String(s).split('-');
    return { y: +a[0], m: +a[1], d: +a[2] };
  };
  // s から n 日ずらした日付文字列
  HM.addDays = function (s, n) {
    var p = HM.parseDate(s);
    var t = new Date(Date.UTC(p.y, p.m - 1, p.d) + n * 86400000);
    return ymd(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate());
  };
  HM.shortDate = function (s) {
    var p = HM.parseDate(s);
    return p.m + '/' + p.d;
  };
  HM.isDate = function (s) { return typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s); };

  /* ---------- シード付き乱数 ---------- */
  HM.hash = function (str) {
    var h = 2166136261 >>> 0;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  };
  HM.rng = function (seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };

  /* ---------- 記録の保存 ---------- */
  /* ゲームごとに別のキー（index.html の HM_APP で指定）。
   * legacyKey を指定したときだけ、古い記録から このゲームの分を 1回だけ 引き継ぐ。 */
  var APP = window.HM_APP || { id: 'game', key: 'game.v1' };
  var KEY = APP.key;
  var LEGACY_KEY = APP.legacyKey || null;
  var HISTORY_MAX = 60;   // 直近のプレイ記録
  var DAILY_DAYS = 120;   // 日ごとの記録を残す日数

  function isObj(o) { return !!o && typeof o === 'object' && !Array.isArray(o); }
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }

  function defaults() {
    return { v: 2, from: '', settings: { se: true, bgm: true, cvd: false, vibe: true }, tutorial: {}, games: {}, stamps: {}, badges: {} };
  }
  function cleanRecord(r) {
    if (!isObj(r) || num(r.score) === null) return null;
    var o = {};
    for (var k in r) {
      if (!Object.prototype.hasOwnProperty.call(r, k)) continue;
      var v = r[k];
      if (typeof v === 'number' && isFinite(v)) o[k] = v;
      else if (typeof v === 'string' && v.length < 40) o[k] = v;
      else if (typeof v === 'boolean') o[k] = v;
    }
    return o;
  }
  function cleanMode(m) {
    var o = { best: null, last: null, plays: 0, daily: {}, history: [] };
    if (!isObj(m)) return o;
    o.best = num(m.best);
    o.last = cleanRecord(m.last);
    o.plays = Math.max(0, Math.floor(num(m.plays) || 0));
    if (isObj(m.daily)) {
      for (var d in m.daily) if (HM.isDate(d) && num(m.daily[d]) !== null) o.daily[d] = m.daily[d];
    }
    if (Array.isArray(m.history)) {
      o.history = m.history.map(cleanRecord).filter(Boolean).slice(-HISTORY_MAX);
    }
    return o;
  }
  function cleanGame(g) {
    var o = { modes: {}, extra: {} };
    if (!isObj(g)) return o;
    if (isObj(g.modes)) for (var k in g.modes) o.modes[k] = cleanMode(g.modes[k]);
    if (isObj(g.extra)) {
      for (var e in g.extra) {
        var v = g.extra[e];
        if (typeof v === 'number' && isFinite(v)) o.extra[e] = v;
        else if (typeof v === 'boolean' || typeof v === 'string') o.extra[e] = v;
      }
    }
    return o;
  }
  function sanitize(d) {
    var out = defaults();
    if (!isObj(d)) { return out; }
    if (typeof d.from === 'string') out.from = d.from.slice(0, 20);
    if (isObj(d.settings)) {
      out.settings.se = d.settings.se !== false;
      out.settings.bgm = d.settings.bgm !== false;
      out.settings.cvd = d.settings.cvd === true; // 色の見分けサポート（初期オフ）
      out.settings.vibe = d.settings.vibe !== false; // 振動（対応端末だけ）
    }
    if (isObj(d.tutorial)) for (var t in d.tutorial) out.tutorial[t] = !!d.tutorial[t];
    if (isObj(d.games)) for (var id in d.games) out.games[id] = cleanGame(d.games[id]);
    if (isObj(d.stamps)) {
      for (var s in d.stamps) {
        if (HM.isDate(s) && Array.isArray(d.stamps[s])) {
          out.stamps[s] = d.stamps[s].filter(function (x) { return typeof x === 'string'; });
        }
      }
    }
    if (isObj(d.badges)) {
      for (var gid in d.badges) {
        var b = d.badges[gid];
        if (!isObj(b)) continue;
        out.badges[gid] = {};
        for (var bid in b) if (HM.isDate(b[bid])) out.badges[gid][bid] = b[bid];
      }
    }
    return out;
  }

  var data = null;
  var lsOK = true;
  function readJSON(k) {
    var raw = null;
    try { raw = window.localStorage.getItem(k); } catch (e) { lsOK = false; return null; }
    if (!raw) return null;
    try { return JSON.parse(raw); } catch (e) { return null; }
  }
  /* hima.v1（4本共通）から このゲームの 分だけ 取り出す */
  function fromLegacy(old) {
    var all = sanitize(old), out = defaults(), id = APP.id;
    out.settings = all.settings;
    if (all.tutorial[id]) out.tutorial[id] = true;
    if (all.games[id]) out.games[id] = all.games[id];
    if (all.badges[id]) out.badges[id] = all.badges[id];
    for (var s in all.stamps) if (all.stamps[s].indexOf(id) >= 0) out.stamps[s] = [id];
    out.from = LEGACY_KEY;
    return out;
  }
  function load() {
    var raw = null, has = false;
    try { raw = window.localStorage.getItem(KEY); has = raw !== null; } catch (e) { lsOK = false; }
    var parsed = null;
    if (raw) {
      try { parsed = JSON.parse(raw); } catch (e) { parsed = null; }
    }
    if (!has && lsOK && LEGACY_KEY) {
      var old = readJSON(LEGACY_KEY);
      if (isObj(old)) { data = fromLegacy(old); save(); return; }
    }
    data = sanitize(parsed);
  }
  function save() {
    if (!lsOK) return false;
    try { window.localStorage.setItem(KEY, JSON.stringify(data)); return true; }
    catch (e) { return false; }
  }
  load();
  /* もどるボタンで ページが キャッシュから もどったとき・ほかの タブで 書きかわったときは 読みなおす
   * （古い 記録で 上書きして、ほかの ゲームの 記録を けさないように） */
  window.addEventListener('pageshow', function (e) { if (e.persisted) load(); });
  window.addEventListener('storage', function (e) { if (e.key === KEY || e.key === null) load(); });

  function game(id) {
    if (!data.games[id]) data.games[id] = cleanGame(null);
    return data.games[id];
  }
  function mode(id, m) {
    var g = game(id);
    if (!g.modes[m]) g.modes[m] = cleanMode(null);
    return g.modes[m];
  }

  HM.store = {
    reload: load,
    save: save,
    available: function () { return lsOK; },
    settings: function () { return data.settings; },
    setSetting: function (k, v) { data.settings[k] = !!v; save(); },
    tutorialSeen: function (id) { return !!data.tutorial[id]; },
    setTutorialSeen: function (id, v) { data.tutorial[id] = v !== false; save(); },
    resetTutorials: function () { data.tutorial = {}; save(); },
    getExtra: function (id, k, def) {
      var v = game(id).extra[k];
      return v === undefined ? def : v;
    },
    setExtra: function (id, k, v) { game(id).extra[k] = v; save(); },
    modeStats: function (id, m) { return mode(id, m); },
    /* 1プレイぶんを記録。比較のため記録前のベスト・前回を返す */
    recordPlay: function (id, m, rec) {
      var st = mode(id, m);
      var today = HM.today();
      var r = cleanRecord(Object.assign({ d: today }, rec));
      var before = { best: st.best, last: st.last };
      st.plays += 1;
      st.last = r;
      var isBest = st.best === null || r.score > st.best;
      if (isBest) st.best = r.score;
      if (st.daily[today] === undefined || r.score > st.daily[today]) st.daily[today] = r.score;
      st.history.push(r);
      if (st.history.length > HISTORY_MAX) st.history = st.history.slice(-HISTORY_MAX);
      var cutoff = HM.addDays(today, -DAILY_DAYS);
      for (var d in st.daily) if (d < cutoff) delete st.daily[d];
      HM.store.stamp(id, true);
      save();
      return { prevBest: before.best, prevLast: before.last, isBest: isBest && before.best !== null, firstTime: before.best === null };
    },
    /* 直近 n 日ぶんの日ごとの最高点（遊んでいない日は null） */
    dailySeries: function (id, m, n) {
      var st = mode(id, m);
      var today = HM.today();
      var out = [];
      for (var i = n - 1; i >= 0; i--) {
        var d = HM.addDays(today, -i);
        out.push({ d: d, v: st.daily[d] === undefined ? null : st.daily[d] });
      }
      return out;
    },
    stamp: function (id, noSave) {
      var t = HM.today();
      if (!data.stamps[t]) data.stamps[t] = [];
      if (data.stamps[t].indexOf(id) < 0) data.stamps[t].push(id);
      if (!noSave) save();
    },
    stamps: function () { return data.stamps; },
    streak: function () {
      var d = HM.today(), n = 0;
      if (!data.stamps[d]) d = HM.addDays(d, -1); // 今日まだでも昨日まで続いていれば数える
      while (data.stamps[d] && data.stamps[d].length) { n++; d = HM.addDays(d, -1); }
      return n;
    },
    /* 実績（バッジ）：取った日を残す。新しく取れたら true */
    badges: function (id) { return data.badges[id] || {}; },
    giveBadge: function (id, bid) {
      if (!data.badges[id]) data.badges[id] = {};
      if (data.badges[id][bid]) return false;
      data.badges[id][bid] = HM.today();
      save();
      return true;
    },
    badgeCount: function (id) {
      var n = 0, b = data.badges;
      for (var g in b) if (!id || g === id) for (var k in b[g]) n++;
      return n;
    },
    clearAll: function () {
      data = defaults();
      try { window.localStorage.removeItem(KEY); } catch (e) { /* noop */ }
      save();
    },
    key: KEY,
    migratedFrom: function () { return data.from; },
    /* このゲームの全モードの合計プレイ回数 */
    totalPlays: function (id) {
      var g = game(id), n = 0;
      for (var k in g.modes) n += g.modes[k].plays;
      return n;
    },
    /* 数値の統計（extra に 足し込む／最大を残す） */
    addStat: function (id, k, v) { var e = game(id).extra; e[k] = (typeof e[k] === 'number' ? e[k] : 0) + v; },
    maxStat: function (id, k, v) { var e = game(id).extra; if (typeof e[k] !== 'number' || v > e[k]) e[k] = v; },
    stat: function (id, k) { var v = game(id).extra[k]; return typeof v === 'number' ? v : 0; },
    _raw: function () { return data; }
  };
})();
