/* KYUPPO WORKS 共通：音楽（BGM）エンジン  kyu-music.js v1
   - 曲は m4a（AAC）。Web Audio の AudioBufferSourceNode で 切れ目なく ループ
   - 画面の切りかえで クロスフェード。止めている間（ポーズ）は 音量を下げる（duck）
   - 最初のタップ（iOS の音の許可）より後に鳴らす。iOS で電話などで止まった（interrupted）ら 次のタップで戻す
   - タブが裏に回ったら止める・戻ったら再開
   - AAC の先頭の余白（エンコーダの遅れ）は m4a の elst を読んで loopStart / loopEnd で除く
   - 曲は「ほしいとき」に読む（全部を最初に読まない）。読めないとき（file:// など）は 音楽なしで遊べる
   使い方：var M = KyuMusic.create({ tracks: { name: { url, len, intro } }, vol: 0.22, ctx: function(){ return 既存の AudioContext } });
           M.setTrack('name' | null); M.setEnabled(bool); M.duck(bool); M.info()   */
(function () {
  'use strict';

  // ---- m4a の箱を読む：曲の長さ（elst の区間）と 先頭の余白（elst の media_time） ----
  function parseM4A(ab) {
    try {
      var v = new DataView(ab);
      var type = function (p) { return String.fromCharCode(v.getUint8(p + 4), v.getUint8(p + 5), v.getUint8(p + 6), v.getUint8(p + 7)); };
      var child = function (from, to, name) {
        for (var p = from; p + 8 <= to;) {
          var size = v.getUint32(p);
          if (size === 1) size = v.getUint32(p + 8) * 4294967296 + v.getUint32(p + 12); else if (size === 0) size = to - p;
          if (size < 8) return -1;
          if (type(p) === name) return p;
          p += size;
        }
        return -1;
      };
      var end = function (p) { return p + v.getUint32(p); };
      var moov = child(0, ab.byteLength, 'moov'); if (moov < 0) return null;
      var mvhd = child(moov + 8, end(moov), 'mvhd'), trak = child(moov + 8, end(moov), 'trak');
      if (mvhd < 0 || trak < 0) return null;
      var edts = child(trak + 8, end(trak), 'edts'), mdia = child(trak + 8, end(trak), 'mdia');
      if (edts < 0 || mdia < 0) return null;
      var elst = child(edts + 8, end(edts), 'elst'), mdhd = child(mdia + 8, end(mdia), 'mdhd');
      if (elst < 0 || mdhd < 0) return null;
      var ts = function (p) { return v.getUint8(p + 8) === 1 ? v.getUint32(p + 8 + 4 + 16) : v.getUint32(p + 8 + 4 + 8); };
      var movieTS = ts(mvhd), mediaTS = ts(mdhd), ver = v.getUint8(elst + 8);
      if (v.getUint32(elst + 12) < 1) return null;
      var segDur, mediaTime;
      if (ver === 1) { segDur = v.getUint32(elst + 16) * 4294967296 + v.getUint32(elst + 20); mediaTime = v.getInt32(elst + 28); }
      else { segDur = v.getUint32(elst + 16); mediaTime = v.getInt32(elst + 20); }
      if (!movieTS || !mediaTS || segDur <= 0 || mediaTime < 0) return null;
      return { len: segDur / movieTS, priming: mediaTime / mediaTS };
    } catch (e) { return null; }
  }

  // ---- ループの区間（デコード後に 先頭の余白が 残るブラウザ・残らないブラウザ の両方に合わせる） ----
  function loopRegion(buf, meta, expected) {
    var sr = buf.sampleRate, D = buf.length / sr;
    var E = meta && meta.len ? meta.len : expected;
    var cands = meta && meta.priming != null ? [meta.priming] : [2112 / 44100, 1024 / 44100];
    var start = 0, extra = D - E;
    for (var c = 0; c < cands.length; c++) {
      var p = cands[c];
      if (p <= 0 || extra < p - 0.0005) continue;
      var nS = Math.floor(p * sr) - 16, peak = 0;
      for (var ch = 0; ch < buf.numberOfChannels; ch++) {
        var d = buf.getChannelData(ch);
        for (var i = 0; i < nS; i++) { var a = Math.abs(d[i]); if (a > peak) peak = a; }
      }
      if (peak < 0.05) { start = p; break; }
    }
    return { start: start, end: Math.min(D, start + E), decoded: D, expected: E, priming: meta ? meta.priming : null };
  }

  function create(opt) {
    var TRACKS = opt.tracks, VOL = opt.vol == null ? 0.22 : opt.vol, DUCK = opt.duckLevel == null ? 0.35 : opt.duckLevel;
    var FADE = opt.fade == null ? 0.6 : opt.fade;
    var ac = null, out = null, unlocked = false, enabled = true, ducked = false, want = null, cur = null;
    var bufs = {}, metas = {}, loading = {}, failed = {};

    function ensureCtx() {
      if (ac) return ac;
      try {
        ac = opt.ctx ? opt.ctx() : null;
        if (!ac) { var AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null; ac = new AC(); }
        out = ac.createGain(); out.gain.value = 1; out.connect(opt.dest ? opt.dest() : ac.destination);
      } catch (e) { ac = null; }
      return ac;
    }
    function load(name) {
      if (!TRACKS[name] || bufs[name] || loading[name] || failed[name] || !ac) return;
      var t = TRACKS[name];
      loading[name] = fetch(t.url).then(function (r) { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(function (ab) {
        metas[name] = parseM4A(ab);
        return new Promise(function (res, rej) { var p = ac.decodeAudioData(ab, res, rej); if (p && p.then) p.then(res, rej); });
      }).then(function (buf) {
        bufs[name] = { buf: buf, region: loopRegion(buf, metas[name], t.len) };
        loading[name] = null; apply();
      }).catch(function () { loading[name] = null; failed[name] = true; });
    }
    function level() { return enabled ? VOL * (ducked ? DUCK : 1) : 0; }
    function ramp(g, to, sec) {
      var t = ac.currentTime;
      g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(to, t + sec);
    }
    function apply() {
      if (!ac || !unlocked) return;
      var name = enabled ? want : null;
      if (cur && cur.name === name) { ramp(cur.gain, level(), FADE * 0.6); return; }
      if (cur) stopCur();
      if (!name) return;
      if (!bufs[name]) { load(name); return; }   // 読めたら apply() が もう一度 よばれる
      var b = bufs[name], src = ac.createBufferSource(), g = ac.createGain();
      src.buffer = b.buf; src.loop = true;
      src.loopStart = b.region.start + (TRACKS[name].intro || 0); src.loopEnd = b.region.end;
      g.gain.value = 0; src.connect(g); g.connect(out);
      var t = ac.currentTime;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level(), t + FADE);
      src.start(t, b.region.start);
      cur = { name: name, src: src, gain: g };
      (opt.preload && opt.preload[name] || []).forEach(load);   // 次に要りそうな曲を 先に読む
    }
    function stopCur() {
      var c = cur; cur = null;
      ramp(c.gain, 0, FADE);
      try { c.src.stop(ac.currentTime + FADE + 0.05); } catch (e) {}
    }
    function unlock() {
      if (!ensureCtx()) return;
      if (ac.state !== 'running' && !document.hidden) { try { ac.resume(); } catch (e) {} }   // suspended / interrupted（iOS）
      if (!unlocked) {
        unlocked = true;
        try { var s = ac.createBufferSource(); s.buffer = ac.createBuffer(1, 1, 22050); s.connect(ac.destination); s.start(0); } catch (e) {}
        apply();
      }
    }
    ['pointerdown', 'touchend', 'click', 'keydown'].forEach(function (ev) { window.addEventListener(ev, unlock, { capture: true, passive: true }); });
    document.addEventListener('visibilitychange', function () {
      if (!ac) return;
      if (document.hidden) { if (ac.state === 'running') { try { ac.suspend(); } catch (e) {} } }
      else if (unlocked && ac.state !== 'running') { try { ac.resume(); } catch (e) {} }
    });
    return {
      setTrack: function (name) { name = name || null; if (want === name) return; want = name; apply(); },
      setEnabled: function (on) { on = !!on; if (enabled === on) return; enabled = on; apply(); },
      duck: function (on) { on = !!on; if (ducked === on) return; ducked = on; apply(); },
      unlock: unlock,
      info: function () {
        return { unlocked: unlocked, enabled: enabled, ducked: ducked, want: want, playing: cur ? cur.name : null, state: ac ? ac.state : 'none',
          gain: cur ? cur.gain.gain.value : 0, target: level(), loaded: Object.keys(bufs), failed: Object.keys(failed),
          loop: cur ? { start: cur.src.loopStart, end: cur.src.loopEnd, loop: cur.src.loop } : null,
          regions: Object.keys(bufs).reduce(function (o, k) { o[k] = bufs[k].region; return o; }, {}) };
      }
    };
  }
  window.KyuMusic = { create: create, parseM4A: parseM4A, loopRegion: loopRegion, version: 1 };
})();
