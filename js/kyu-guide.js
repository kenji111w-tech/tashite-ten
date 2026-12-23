/* KYUPPO WORKS 脳トレ・数字・ことば 共通：小さな 案内役キュッポ  kyu-guide.js v1（設定書 kyuppo-bible.md 1章・2-5）
   - 顔は 共通リグ（js/kyuppo-rig.js）の SVG を <img src="data:…"> で（番号の「1」が 文字に まざらない）
   - はじめる前＝ふつう（ふわふわ・3.8 秒ごとに まばたき）／遊ぶ 間＝しゅうちゅう
     よい（正解・できた）＝うれしい／大きく よい（とけた・クリア）＝わくわく＋よろこび
     こまる（まちがい・時間切れ）＝こまった＋びくっ → すこし たつと しゅうちゅうに もどる／ヒント＝ウインク
     結果＝ベスト更新は えっへん・ほかは うれしい（まちがいの すぐ あとは ウインク）＋よろこび
   - 表情は 音が OFF でも 変わる（効果音の 名前を 合図に 使う。音を 鳴らすかは sound.js の まま）
   - 動きを減らす（prefers-reduced-motion）では ポーズを 止めて 顔だけ 変える
   - ゲームの 中身（ルール・点数・記録）には さわらない。見た目だけ */
(function () {
  'use strict';
  var NS = window.NT || window.HM, R = window.KyuppoRig;
  if (!NS || !R || !NS.sound) return;
  var GOOD = { pon: 1, combo: 1, chain: 1, nice: 1, make: 1, chime: 1, place: 0, step: 0, clack: 0 };
  var GREAT = { solve: 1, clear: 1, sparkle: 1, win: 1, clean: 1, streak: 1, fanfare: 1, fall: 1 };
  var BAD = { miss: 1, nope: 1, lose: 1, stuck: 1, timeup: 1, give: 1 };
  ((document.documentElement.getAttribute('data-kg-bad') || '').split(/\s+/)).forEach(function (k) { if (k) BAD[k] = 1; });   // ゲームごとの「こまる」音（例：しりとりの undo）
  var cache = {}, imgs = {}, back = null, blinkT = null, lastBad = 0;
  function src(m) { return cache[m] || (cache[m] = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(R.svg(m, { size: 120 }))); }
  function reduced() { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }
  function $(s) { return document.querySelector(s); }
  function mk(id, cls) {
    var i = document.getElementById(id);
    if (i) return i;
    i = document.createElement('img'); i.id = id; i.className = 'kg-kyu ' + cls; i.alt = ''; i.draggable = false;
    i.setAttribute('aria-hidden', 'true'); i.width = 120; i.height = 113; set(i, 'normal');
    i.addEventListener('animationend', function (e) { if (e.animationName !== 'kg-idle') i.classList.remove('kg-cheer', 'kg-flinch'); });
    return i;
  }
  function set(img, mood, pose) {
    if (!img) return;
    if (img.dataset.mood !== mood) { img.dataset.mood = mood; img.src = src(mood); }
    if (pose && !reduced()) { img.classList.remove('kg-cheer', 'kg-flinch'); void img.offsetWidth; img.classList.add('kg-' + pose); }
  }
  function visible(id) { var s = document.getElementById(id); return !!(s && !s.hidden); }
  /* ---------- 置く 場所 ---------- */
  function place() {
    var gear = $('#scr-ready .bar .title-logo') && $('#scr-ready .bar #open-settings');   // 数字・ことば：タイトルの 列（設定の 左）
    if (gear && !(imgs.ready && gear.parentNode.contains(imgs.ready))) { imgs.ready = imgs.ready || mk('kg-ready', 'kg-bar'); gear.parentNode.insertBefore(imgs.ready, gear); }
    var hero = !gear && ($('#scr-ready #hero') || $('#scr-ready .hero')), h1 = !gear && !hero && $('#scr-ready .bar h1');
    if (hero && !(imgs.ready && hero.contains(imgs.ready))) { imgs.ready = imgs.ready || mk('kg-ready', 'kg-ready'); hero.classList.add('kg-host'); hero.appendChild(imgs.ready); }
    if (h1 && !(imgs.ready && h1.contains(imgs.ready))) { imgs.ready = imgs.ready || mk('kg-ready', 'kg-top'); h1.appendChild(imgs.ready); }
    var top = $('.top-head ~ .section-title');
    if (top && !imgs.top) { imgs.top = mk('kg-top', 'kg-top'); top.appendChild(imgs.top); }
    var quit = $('#scr-play #quit');
    if (quit && !imgs.play) { imgs.play = mk('kg-play', 'kg-play'); quit.parentNode.insertBefore(imgs.play, quit.nextSibling); set(imgs.play, 'focused'); }
  }
  function onResult() {
    var box = $('#scr-result #res-score');
    if (!box) return;
    if (imgs.res && imgs.res.parentNode === box) return;   // もう 出して ある
    var i = imgs.res || mk('kg-res', 'kg-res'); box.classList.add('kg-host'); box.appendChild(i);
    imgs.res = i;
    var t = box.textContent || '';
    var best = /ベスト\s*こうしん|ベスト更新|自己ベスト|新記録/.test(t);
    set(i, best ? 'proud' : (Date.now() - lastBad < 3500 ? 'wink' : 'happy'), 'cheer');
  }
  /* ---------- まばたき（はじめる前・トップ） ---------- */
  function blink() {
    clearTimeout(blinkT);
    blinkT = setTimeout(function () {
      [imgs.ready, imgs.top].forEach(function (i) {
        if (i && i.dataset.mood === 'normal') { set(i, 'blink'); setTimeout(function () { if (i.dataset.mood === 'blink') set(i, 'normal'); }, 140); }
      });
      blink();
    }, 3800);
  }
  /* ---------- できごと → 表情 ---------- */
  function react(name, arg) {
    var i = imgs.play;
    if (!i || !visible('scr-play')) return;
    var mood = null, pose = null, hold = 0;
    if (BAD[name]) { mood = 'worried'; pose = 'flinch'; hold = 1800; lastBad = Date.now(); }
    else if (name === 'streak' && arg >= 10) { mood = 'proud'; pose = 'cheer'; hold = 1800; }   // 10 連続〜＝えっへん
    else if (GREAT[name]) { mood = 'excited'; pose = 'cheer'; hold = 1500; }
    else if (GOOD[name]) { mood = 'happy'; pose = 'cheer'; hold = 1000; }
    else if (name === 'hint') { mood = 'wink'; hold = 1600; }
    else if (name === 'think') { mood = 'focused'; }
    if (!mood) return;
    set(i, mood, pose);
    clearTimeout(back);
    if (hold) back = setTimeout(function () { set(i, 'focused'); }, hold);
  }
  var play0 = NS.sound.play;
  NS.sound.play = function (name, arg) { try { react(name, arg); } catch (e) {} return play0.apply(this, arguments); };
  /* ---------- 画面の 切りかえ ---------- */
  function onScreens() {
    place();
    if (visible('scr-play') && imgs.play && !/worried|happy|excited|wink/.test(imgs.play.dataset.mood)) set(imgs.play, 'focused');
    if (visible('scr-result')) onResult(); else if (imgs.res && imgs.res.parentNode) imgs.res.parentNode.removeChild(imgs.res);
    if (visible('scr-ready') && imgs.ready) set(imgs.ready, 'normal');
  }
  function watch() {
    ['scr-ready', 'scr-play', 'scr-result'].forEach(function (id) {
      var s = document.getElementById(id);
      if (s) new MutationObserver(onScreens).observe(s, { attributes: true, attributeFilter: ['hidden'], childList: id !== 'scr-play', subtree: id !== 'scr-play' });
    });
    onScreens(); blink();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watch); else watch();
  window.KyuGuide = { set: function (k, mood, pose) { set(imgs[k], mood, pose); }, mood: function (k) { return imgs[k] ? imgs[k].dataset.mood : null; }, react: react };
})();
