/* 効果音とBGM（Web Audio で合成。音声ファイルなし） */
(function () {
  'use strict';
  var HM = (window.HM = window.HM || {});
  var ctx = null, master = null, bgmGain = null;
  var bgmTimer = null, bgmStep = 0, bgmNext = 0, bgmWanted = false;
  // 曲（設定書 v1）：audio/numb.m4a を kyu-music.js で 切れ目なく ループ。読めない とき（file:// など）は 下の 合成の BGM
  var AUDIO = (function () { try { return new URL('../audio/', document.currentScript.src).href; } catch (e) { return 'audio/'; } })();
  var MUS = null;
  function music() {
    if (!MUS && window.KyuMusic && ensure()) {
      MUS = window.KyuMusic.create({ tracks: { numb: { url: AUDIO + 'numb.m4a', len: 60.0 } }, vol: 0.15, fade: 0.5, duckLevel: 0.3,
        ctx: function () { return ctx; }, dest: function () { return bgmGain; } });
      MUS.unlock();
    }
    return MUS;
  }
  function musicOk() { var m = music(); return !!(m && m.info().failed.indexOf('numb') < 0); }

  function ensure() {
    if (ctx) return ctx;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try {
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0.45;   // 設定書 v1：効果音 master 0.45（tone/noise は ×SEV で 前と ほぼ 同じ 大きさ）
      master.connect(ctx.destination);
      bgmGain = ctx.createGain();
      bgmGain.gain.value = 0.0;
      bgmGain.connect(ctx.destination);   // 曲は 効果音の master を 通さない
    } catch (e) { ctx = null; }
    return ctx;
  }
  // iOS はユーザー操作の中で resume が必要
  function unlock() {
    var c = ensure();
    if (c && c.state !== 'running') { try { c.resume(); } catch (e) { /* noop */ } }   // suspended / interrupted（iOS の電話など）
  }
  ['pointerdown', 'touchend', 'keydown'].forEach(function (ev) {
    window.addEventListener(ev, unlock, { passive: true });
  });

  var SEV = 1.8;
  // 設定書 v1 の 効果音の 家族：③こまる＝低い 1音＋ノイズ（「ドン」）／④大きな ほめ＝曲を 30%% に 2.3 秒
  var BAD_SE = { miss: 1, nope: 1, lose: 1, stuck: 1, timeup: 1 }, BIG_SE = { end: 1, fanfare: 1, win: 1, best: 1, solve: 1, clear: 1 };
  var duckT = null;
  function thud(t) {
    try {
      var n = Math.floor(ctx.sampleRate * 0.16), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
      for (var i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (n * 0.22));
      var s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      s.buffer = b; f.type = 'lowpass'; f.frequency.value = 420; g.gain.value = 0.11 * SEV;
      s.connect(f); f.connect(g); g.connect(master); s.start(t);
    } catch (e) { /* noop */ }
  }
  function duck() {
    if (!MUS) return;
    MUS.duck(true); clearTimeout(duckT);
    duckT = setTimeout(function () { MUS.duck(false); }, 2300);
  }
  function seOn() { return HM.store ? HM.store.settings().se : true; }
  function bgmOn() { return HM.store ? HM.store.settings().bgm : true; }

  function tone(freq, start, dur, type, vol, dest, slideTo) {
    if (!dest) vol *= SEV;
    var o = ctx.createOscillator();
    var g = ctx.createGain();
    o.type = type || 'sine';
    o.frequency.setValueAtTime(freq, start);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, start + dur);
    g.gain.setValueAtTime(0.0001, start);
    g.gain.exponentialRampToValueAtTime(vol, start + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
    o.connect(g); g.connect(dest || master);
    o.start(start); o.stop(start + dur + 0.02);
  }

  /* ノイズ（ガサッ・ドスン用） */
  var noiseBuf = null;
  function noise(start, dur, vol, freq, q, dest) {
    if (!dest) vol *= SEV;
    if (!noiseBuf) {
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 0.5, ctx.sampleRate);
      var ch = noiseBuf.getChannelData(0);
      for (var i = 0; i < ch.length; i++) ch[i] = Math.random() * 2 - 1;
    }
    var s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf;
    f.type = 'bandpass'; f.frequency.value = freq || 1200; f.Q.value = q || 1;
    g.gain.setValueAtTime(vol, start);
    g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
    s.connect(f); f.connect(g); g.connect(dest || master);
    s.start(start); s.stop(start + dur + 0.02);
  }
  var SCALE = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28, 31, 33, 36]; // ペンタトニック
  function semi(base, k) { return base * Math.pow(2, k / 12); }

  var SE = {
    tap: function (t) { tone(520, t, 0.05, 'sine', 0.08); },
    tick: function (t) { tone(880, t, 0.08, 'sine', 0.12); },
    go: function (t) { tone(1320, t, 0.2, 'sine', 0.16); },
    /* ① タワー */
    place: function (t) { // ずれて置いた：コトン
      tone(240, t, 0.09, 'triangle', 0.22, null, 150);
      noise(t, 0.06, 0.12, 900, 2);
    },
    perfect: function (t, n) { // パーフェクト：続くほど音が上がる
      var k = SCALE[Math.min(Math.max((n || 1) - 1, 0), SCALE.length - 1)];
      var f = semi(523.25, k);
      tone(f, t, 0.22, 'triangle', 0.2);
      tone(f * 2, t + 0.01, 0.16, 'sine', 0.07);
      tone(f * 1.5, t + 0.07, 0.2, 'sine', 0.06);
    },
    grow: function (t) { // 幅が回復
      [0, 4, 7, 12].forEach(function (k, i) { tone(semi(784, k), t + i * 0.06, 0.16, 'sine', 0.1); });
    },
    cut: function (t) { noise(t, 0.12, 0.1, 2400, 0.8); },
    crash: function (t) {
      tone(140, t, 0.4, 'sine', 0.3, null, 50);
      noise(t, 0.35, 0.2, 400, 0.7);
    },
    milestone: function (t) {
      [523, 659, 784, 1047].forEach(function (f, i) { tone(f, t + i * 0.08, 0.22, 'triangle', 0.1); });
    },
    best: function (t) {
      [784, 988, 1175, 1568].forEach(function (f, i) { tone(f, t + i * 0.07, 0.25, 'triangle', 0.11); });
      tone(392, t, 0.5, 'sine', 0.08);
    },
    /* ② ショップ */
    item: function (t, n) { // 袋に入れる：ポン（ガサッ）
      var f = 620 + ((n || 0) % 5) * 40;
      tone(f, t, 0.07, 'sine', 0.16, null, f * 1.25);
      noise(t, 0.05, 0.05, 3000, 1.5);
    },
    undo: function (t) { tone(600, t, 0.08, 'sine', 0.1, null, 380); },
    register: function (t) { // レジ：ピッ・チーン
      tone(1760, t, 0.06, 'square', 0.05);
      tone(2093, t + 0.12, 0.5, 'sine', 0.16);
      tone(2637, t + 0.12, 0.35, 'sine', 0.06);
      tone(4186, t + 0.13, 0.2, 'sine', 0.03);
      noise(t + 0.1, 0.06, 0.06, 5000, 3);
    },
    bonus: function (t) {
      [1047, 1319, 1568, 2093].forEach(function (f, i) { tone(f, t + i * 0.05, 0.14, 'triangle', 0.08); });
    },
    wrong: function (t) {
      tone(220, t, 0.18, 'square', 0.07, null, 150);
      tone(185, t + 0.16, 0.24, 'square', 0.07, null, 120);
    },
    leave: function (t) { tone(440, t, 0.3, 'triangle', 0.1, null, 220); },
    door: function (t) { tone(1319, t, 0.12, 'sine', 0.09); tone(1047, t + 0.1, 0.18, 'sine', 0.09); },
    /* 共通 */
    end: function (t) {
      [523, 659, 784, 1047].forEach(function (f, i) { tone(f, t + i * 0.09, 0.3, 'triangle', 0.12); });
    },
    badge: function (t) {
      [1568, 2093, 2637, 3136].forEach(function (f, i) { tone(f, t + i * 0.07, 0.2, 'sine', 0.07); });
    },
    chime: function (t, n) { // ③ 正解：キンコン（つづくほど 少し高く）
      var b = semi(784, Math.min(n || 0, 8));
      tone(b, t, 0.18, 'sine', 0.12); tone(b * 1.26, t + 0.12, 0.3, 'sine', 0.11);
    },
    choo: function (t) { tone(660, t, 0.12, 'square', 0.035); tone(554, t + 0.13, 0.2, 'square', 0.035); }, // ③ 電車：ポッポー
    think: function (t) { tone(700, t, 0.06, 'sine', 0.06); tone(760, t + 0.18, 0.06, 'sine', 0.06); tone(820, t + 0.36, 0.06, 'sine', 0.06); },
    lose: function (t) { [523, 466, 392, 311].forEach(function (f, i) { tone(f, t + i * 0.14, 0.22, 'triangle', 0.1); }); },
    win: function (t) { [523, 659, 784, 1047, 784, 1047, 1319].forEach(function (f, i) { tone(f, t + i * 0.08, 0.22, 'triangle', 0.1); }); },
    puni: function (t, n) { // ④ ぷにっ
      var f = 380 + ((n || 0) % 5) * 30;
      tone(f, t, 0.09, 'sine', 0.16, null, f * 1.9);
    },
    hatch: function (t) { noise(t, 0.08, 0.12, 3000, 1); [659, 784, 988, 1319].forEach(function (f, i) { tone(f, t + 0.1 + i * 0.07, 0.2, 'triangle', 0.1); }); },
    coin: function (t) { tone(988, t, 0.07, 'square', 0.05); tone(1319, t + 0.07, 0.18, 'square', 0.05); },
    yum: function (t) { tone(500, t, 0.08, 'sine', 0.12, null, 700); tone(520, t + 0.14, 0.08, 'sine', 0.12, null, 760); },
    snore: function (t) { tone(180, t, 0.5, 'sine', 0.07, null, 140); },
    stamp: function (t) {
      tone(220, t, 0.12, 'sine', 0.25, null, 110);
      tone(1568, t + 0.1, 0.25, 'sine', 0.06);
    }
  };

  HM.sound = {
    play: function (name, arg) {
      if (!seOn()) return;
      var c = ensure();
      if (!c || !SE[name]) return;
      try { SE[name](c.currentTime + 0.005, arg); } catch (e) { /* noop */ }
      if (BAD_SE[name]) thud(c.currentTime + 0.01);
      if (BIG_SE[name]) duck();
    },
    bgmStart: function () {
      bgmWanted = true;
      if (!bgmOn()) return;
      var c = ensure();
      if (!c || bgmTimer) return;
      if (musicOk()) {   // オリジナル曲（読めて いなければ 読んでから 鳴る）
        bgmGain.gain.cancelScheduledValues(c.currentTime);
        bgmGain.gain.setValueAtTime(1, c.currentTime);
        MUS.setTrack('numb');
        return;
      }
      bgmStep = 0;
      bgmNext = c.currentTime + 0.1;
      bgmGain.gain.cancelScheduledValues(c.currentTime);
      bgmGain.gain.setValueAtTime(0.0001, c.currentTime);
      bgmGain.gain.exponentialRampToValueAtTime(1, c.currentTime + 0.6);
      bgmTimer = setInterval(schedule, 60);
      schedule();
    },
    bgmStop: function (keepWanted) {
      if (!keepWanted) bgmWanted = false;
      if (MUS) MUS.setTrack(null);
      if (bgmTimer) { clearInterval(bgmTimer); bgmTimer = null; }
      if (ctx && bgmGain) {
        bgmGain.gain.cancelScheduledValues(ctx.currentTime);
        bgmGain.gain.setValueAtTime(bgmGain.gain.value || 0.0001, ctx.currentTime);
        bgmGain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.25);
      }
    },
    // 設定を変えたとき鳴っている BGM に反映
    refresh: function () {
      if (!bgmOn()) HM.sound.bgmStop(true);
      else if (bgmWanted && !bgmTimer && !(MUS && MUS.info().want)) HM.sound.bgmStart();
    },
    isBgmPlaying: function () { return !!bgmTimer || !!(MUS && MUS.info().want); },
    music: function () { return MUS ? MUS.info() : null; },
    /* ゲームごとの効果音を足す：fn(t, arg, tone, noise) */
    addSE: function (o) { Object.keys(o).forEach(function (k) { SE[k] = function (t, a) { o[k](t, a, tone, noise, semi); }; }); },
    /* opts: { bpm, chords:[[f,f,f]…], pattern:[…], vol } */
    setBgm: function (opts) {
      if (opts.bpm) STEP = 60 / opts.bpm / 2;
      if (opts.chords) CHORDS = opts.chords;
      if (opts.pattern) PATTERN = opts.pattern;
      if (opts.vol) BGM_VOL = opts.vol;
    }
  };
  /* 軽い振動（対応端末だけ。iPhone などは何もしない） */
  HM.vibrate = function (ms) {
    if (!HM.store || !HM.store.settings().vibe) return;
    if (navigator.userActivation && !navigator.userActivation.hasBeenActive) return; // まだ さわっていない ページでは ふるわせない
    if (navigator.vibrate) { try { navigator.vibrate(ms); } catch (e) { /* noop */ } }
  };
  /* BGM：控えめな短いループ（ゲームごとに HM.sound.setBgm で 速さと和音を変えられる） */
  var STEP = 60 / 112 / 2; // 8分音符
  var BGM_VOL = 0.024;
  var CHORDS = [
    [261.63, 329.63, 392.0],  // C
    [220.0, 261.63, 329.63],  // Am
    [174.61, 220.0, 261.63],  // F
    [196.0, 246.94, 293.66]   // G
  ];
  var PATTERN = [0, 1, 2, 1, 2, 1, 0, 2];
  function schedule() {
    if (!ctx) return;
    while (bgmNext < ctx.currentTime + 0.25) {
      var bar = Math.floor(bgmStep / 8) % CHORDS.length;
      var s = bgmStep % 8;
      var ch = CHORDS[bar];
      var f = ch[PATTERN[s]] * 2;
      tone(f, bgmNext, STEP * 0.9, 'triangle', BGM_VOL, bgmGain);
      if (s === 0 || s === 4) tone(ch[0] / 2, bgmNext, STEP * 3.6, 'sine', 0.05, bgmGain);
      bgmNext += STEP;
      bgmStep = (bgmStep + 1) % (8 * CHORDS.length);
    }
  }
  document.addEventListener('visibilitychange', function () {
    if (!ctx) return;
    if (document.hidden) { try { ctx.suspend(); } catch (e) { /* noop */ } }
    else { try { ctx.resume(); } catch (e) { /* noop */ } }
  });
})();
