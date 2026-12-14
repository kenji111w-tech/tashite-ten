/* ゲームの「外まわり」（タイトル画面・遊び方・結果画面・記録・実績）。
 * ゲームの中身は各ゲームの js が持つ。このゲームだけで完結する（ほかのページへのリンクはない）。 */
(function () {
  'use strict';
  var HM = window.HM;
  var $ = HM.$;

  /* キュッポ工房キット（https://kenji111w-tech.github.io/kit/）。読めなくても何もしないだけ */
  function kyuSay(t) { try { var k = window.KyuppoBrand; if (k && k.say && t) k.say(t); } catch (e) {} }

  HM.shell = function (cfg) {
    var G = {};
    var tutTimers = [];
    /* 記録の種類（モード）。ふつうは 1種類。③は むずかしさ別（cfg.modes・cfg.mode()） */
    var MODES = cfg.modes || [{ id: 'normal', label: cfg.title }];
    function curMode() {
      var m = cfg.mode ? cfg.mode() : MODES[0].id;
      return MODES.some(function (x) { return x.id === m; }) ? m : MODES[0].id;
    }
    function modeLabel(id) { for (var i = 0; i < MODES.length; i++) if (MODES[i].id === id) return MODES[i].label; return ''; }
    var multi = MODES.length > 1;
    G.curMode = curMode;

    /* ---------- 今日の1回（cfg.daily があるゲームだけ）・結果を画像で保存 ----------
     * js/kyu-daily.js（このゲームの中だけで完結）を使う。cfg.daily = { key: 保存キー, seed: 乱数の名前, desc: 説明, mode: 記録のモード }
     * 今日の1回は 日本時間の日付で 決まる乱数（G.rand()）で遊ぶ。どの端末でも 同じ日は 同じ並び。
     * 始めた時点で その日の1回は 使ったことになる（とちゅうで やめても）。記録は ふつうの記録にも 入る（同じルールなので） */
    var KD = window.KyuDaily;
    var DAILY = cfg.daily && KD ? cfg.daily : null;
    var dslot = DAILY ? KD.slot(DAILY.key) : null;
    G.daily = null;   // 今日の1回を 遊んでいる間だけ { date, rng }
    G.rand = function () { return G.daily ? G.daily.rng() : Math.random(); };
    G.dailySeed = function (date) { return KD.hash(DAILY.seed + '-daily-' + date); };
    G.dailyToday = function () { return dslot ? dslot.today() : null; };
    var pendingDaily = false;

    /* ---------- はじめる前の画面 ---------- */
    var ready = $('#scr-ready');
    ready.innerHTML =
      '<div class="other-games-slot" id="other-games-slot"></div>' +
      '<div class="bar"><h1 class="title-logo"><small>' + HM.esc(cfg.tag || '') + '</small>' + HM.esc(cfg.title) + '</h1>' +
      '<button class="iconbtn" id="open-settings" aria-label="設定">' + HM.icon.gear + '</button></div>' +
      '<div class="hero" id="hero">' + (cfg.hero || '') + '<p>' + HM.esc(cfg.catch || '') + '</p></div>' +
      '<div class="info-line"><div id="best-label"></div><div id="last-label"></div><div id="plays-label"></div></div>' +
      (cfg.readyExtra || '') +
      '<div class="ready-actions' + (DAILY ? ' has-daily' : '') + '"><button class="btn primary wide" id="start">' + HM.esc(cfg.startLabel || 'プレイ') + '</button>' +
      (DAILY ? '<button class="btn wide daily-btn" id="daily-start"><span class="d-main">今日の1回</span><small id="daily-sub">日替わり・1日1回</small></button>' : '') + '</div>' +
      '<div class="sub-actions">' +
      '<button class="btn" id="show-tut">' + HM.icon.hand.replace('<svg ', '<svg class="ico" ') + '遊び方</button>' +
      '<button class="btn" id="open-records">' + HM.icon.graph + '記録</button>' +
      '<button class="btn" id="open-stamps">' + HM.icon.stamp + 'スタンプ</button>' +
      '<button class="btn" id="open-badges">' + HM.icon.medal + '実績<small id="badge-mini"></small></button></div>';

    $('#modals').innerHTML = HM.settingsHTML() + HM.stampCardHTML() + HM.recordsHTML() + HM.badgesHTML();
    HM.bindSettings();
    var paintCal = HM.bindStampCard();
    G.openStamps = function () { HM.sound.play('tap'); paintCal(); HM.openModal('stampcard'); };
    G.openRecords = function () { HM.sound.play('tap'); HM.paintRecords(cfg.id, MODES.map(function (m) { return { id: m.id, label: m.label, unit: cfg.unit, fmt: G.fmt }; }), cfg.recordsExtra ? cfg.recordsExtra() : ''); HM.openModal('records'); };
    G.openBadges = function () { HM.sound.play('tap'); HM.paintBadges([cfg.id]); HM.openModal('badges'); };
    $('#open-settings').addEventListener('click', function () { HM.sound.play('tap'); HM.openModal('settings'); });
    $('#open-stamps').addEventListener('click', G.openStamps);
    $('#open-records').addEventListener('click', G.openRecords);
    $('#open-badges').addEventListener('click', G.openBadges);

    G.fmt = cfg.fmt || function (v) { return String(v); };
    G.paintReady = function () {
      var st = HM.store.modeStats(cfg.id, curMode());
      $('#best-label').innerHTML = '<span>' + (multi ? HM.esc(modeLabel(curMode())) + '・' : '') + 'ベスト</span><b>' + (st.best === null ? '—' : HM.esc(G.fmt(st.best)) + '<small>' + cfg.unit + '</small>') + '</b>';
      $('#last-label').innerHTML = '<span>前回</span><b>' + (st.last ? HM.esc(G.fmt(st.last.score)) + '<small>' + cfg.unit + '</small>' : '—') + '</b>';
      $('#plays-label').innerHTML = '<span>プレイ</span><b>' + HM.store.totalPlays(cfg.id) + '<small>回</small></b>';
      $('#badge-mini').textContent = HM.badgeGot(cfg.id) + '/' + HM.badgeTotal(cfg.id);
      if (DAILY) {
        var dr = dslot.today(), db = $('#daily-start');
        db.classList.toggle('done', !!(dr && dr.started));
        $('#daily-sub').textContent = dr && dr.done ? '今日の記録 ' + G.fmt(dr.score) + cfg.unit + '・あしたまた' : dr && dr.started ? '今日はもう遊んだ・あしたまた' : (DAILY.desc || '日替わり・1日1回');
      }
      if (cfg.onPaintReady) cfg.onPaintReady(G);
    };

    G.show = function (id) {
      ['scr-ready', 'scr-play', 'scr-result'].forEach(function (s) { $('#' + s).hidden = s !== id; });
      document.body.setAttribute('data-screen', id);
      window.scrollTo(0, 0);
    };

    /* ---------- お手本（最初の1回は自動で出る） ---------- */
    var tut = document.createElement('div');
    tut.className = 'tut'; tut.id = 'tut'; tut.hidden = true;
    tut.setAttribute('role', 'dialog'); tut.setAttribute('aria-modal', 'true');
    tut.innerHTML = '<div class="tut-box"><div class="tut-head"><h2>遊び方</h2><button class="btn small" id="tut-skip">閉じる</button></div>' +
      '<p class="tut-cap" id="tut-cap"></p><div class="tut-stage" id="tut-stage"></div>' +
      '<div class="tut-actions" id="tut-actions" hidden><button class="btn" id="tut-again">もう一度見る</button><button class="btn primary" id="tut-start">プレイ</button></div></div>';
    document.body.appendChild(tut);
    G.tutAt = function (ms, fn) { tutTimers.push(setTimeout(fn, ms)); };
    function tutClear() { tutTimers.forEach(clearTimeout); tutTimers = []; if (cfg.onTutorialStop) cfg.onTutorialStop(); }
    G.tutHand = function () {
      var h = document.createElement('div');
      h.className = 'tut-hand'; h.id = 'tut-hand'; h.innerHTML = HM.icon.hand;
      $('#tut-stage').appendChild(h);
      return h;
    };
    G.moveHand = function (hand, x, y) { hand.style.left = (x - 10) + 'px'; hand.style.top = (y - 8) + 'px'; };
    G.handTo = function (hand, el) {
      var sr = $('#tut-stage').getBoundingClientRect(), r = el.getBoundingClientRect();
      G.moveHand(hand, r.left - sr.left + r.width / 2, r.top - sr.top + r.height / 2);
    };
    G.tap = function (hand) { hand.classList.add('tap'); setTimeout(function () { hand.classList.remove('tap'); }, 180); };
    G.tutCap = function (html) { $('#tut-cap').innerHTML = html; };
    G.tutDone = function () { $('#tut-actions').hidden = false; };
    function runTut() {
      tutClear();
      $('#tut-actions').hidden = true;
      $('#tut-stage').innerHTML = '';
      cfg.tutorial(G, $('#tut-stage'));
    }
    G.openTutorial = function () { tut.hidden = false; runTut(); kyuSay(cfg.kyuTut); };
    function closeTut() { tutClear(); tut.hidden = true; HM.store.setTutorialSeen(cfg.id, true); }
    $('#tut-again').addEventListener('click', runTut);
    $('#tut-skip').addEventListener('click', closeTut);
    $('#tut-start').addEventListener('click', function () { closeTut(); if (pendingDaily) { pendingDaily = false; G.startDaily(); } else G.start(); });
    $('#show-tut').addEventListener('click', function () { HM.sound.play('tap'); G.openTutorial(); });

    G.start = function () {
      G.daily = null;
      HM.sound.play('tap');
      cfg.onStart();
    };
    G.startDaily = function () {
      if (!DAILY) return;
      var dr = dslot.today();
      if (dr && dr.started) { HM.toast(dr.done ? '今日の1回は ' + G.fmt(dr.score) + cfg.unit + '。また あした' : '今日の1回は もう遊びました。また あした'); G.paintReady(); return; }
      var date = KD.jstDate();
      dslot.start({ seed: G.dailySeed(date) });
      G.daily = { date: date, rng: KD.rng(G.dailySeed(date)) };
      HM.sound.play('tap');
      cfg.onStart(G.daily);
    };
    if (DAILY) $('#daily-start').addEventListener('click', function () {
      var dr = dslot.today();
      if (!(dr && dr.started) && !HM.store.tutorialSeen(cfg.id)) { pendingDaily = true; G.openTutorial(); return; }
      G.startDaily();
    });
    $('#start').addEventListener('click', function () {
      if (!HM.store.tutorialSeen(cfg.id)) { G.openTutorial(); return; }
      G.start();
    });

    /* ---------- 結果 ---------- */
    function diffHTML(now, before) {
      if (before === null || before === undefined) return '<b>—</b><em>初記録</em>';
      var d = now - before;
      var cls = d > 0 ? 'up' : d < 0 ? 'down' : '';
      var arrow = d > 0 ? '▲+' + G.fmt(d) : d < 0 ? '▼' + G.fmt(d) : '±0';
      return '<b>' + HM.esc(G.fmt(before)) + '</b><em class="' + cls + '">' + arrow + '</em>';
    }
    /* r = { rec:{score,…}, badgeCheck:{…}, stats:[[値HTML, 説明, id]], notes:[], shareLines:[], extraHTML, afterShow(el) } */
    G.finish = function (r) {
      var D = G.daily;
      G.daily = null;
      if (D && dslot) dslot.finish({ score: r.rec.score });
      var MODE = r.mode || curMode();
      var hadStamp = !!(HM.store.stamps()[HM.today()] || []).length;
      var cmp = HM.store.recordPlay(cfg.id, MODE, r.rec);
      var plays = HM.store.modeStats(cfg.id, MODE).plays;
      // 実績
      var fresh = [];
      (HM.BADGES[cfg.id] || []).forEach(function (b) {
        if (cfg.badgeOK && cfg.badgeOK(b.id, r.rec, plays, r) && HM.store.giveBadge(cfg.id, b.id)) fresh.push(b);
      });
      // 「やめる」で ぬけたときは 記録だけ（画面は かえない）
      if (r.silent) return { cmp: cmp, fresh: fresh };
      var el = $('#scr-result');
      var series = HM.store.dailySeries(cfg.id, MODE, 14);
      var h = '<div class="bar"><h1>結果</h1><button class="iconbtn" id="res-settings" aria-label="設定">' + HM.icon.gear + '</button></div>';
      h += '<div class="res-score" id="res-score"><div class="modetag">' + HM.esc(cfg.title) + (D ? '・今日の1回 ' + HM.esc(HM.shortDate(D.date)) : multi ? '・' + HM.esc(modeLabel(MODE)) : '') + '</div>' +
        '<div class="num" id="res-num">' + HM.esc(G.fmt(r.rec.score)) + '<small>' + cfg.unit + '</small></div>' +
        (r.subHTML || '') +
        (cmp.isBest ? '<span class="newbest">自己ベスト更新</span>' : cmp.firstTime ? '<span class="newbest">初記録</span>' : '') + '</div>';
      if (r.extraHTML) h += r.extraHTML;
      if (r.stats && r.stats.length) {
        h += '<div class="stats">' + r.stats.map(function (s) {
          return '<div><b' + (s[2] ? ' id="' + s[2] + '"' : '') + '>' + s[0] + '</b><span>' + s[1] + '</span></div>';
        }).join('') + '</div>';
      }
      h += '<div class="cmp" id="res-cmp">' +
        '<div><span>これまでのベスト</span>' + diffHTML(r.rec.score, cmp.prevBest) + '</div>' +
        '<div><span>前回</span>' + diffHTML(r.rec.score, cmp.prevLast ? cmp.prevLast.score : null) + '</div></div>';
      (r.notes || []).forEach(function (n) { h += '<div class="notice">' + HM.esc(n) + '</div>'; });
      if (fresh.length) {
        h += '<div class="panel new-badges" id="new-badges"><h3>実績を解除</h3><ul class="badge-list">' +
          fresh.map(function (b) { return HM.badgeItemHTML(b, true, true); }).join('') + '</ul></div>';
      }
      h += '<div class="panel"><h3>直近14日（日ごとのベスト' + (multi ? '・' + HM.esc(modeLabel(MODE)) : '') + '）</h3><div id="res-graph">' + HM.sparkline(series, { label: '直近14日の記録' }) + '</div></div>';
      var newStamp = !hadStamp;
      h += '<div class="panel stamp-row"><span class="stamp-big' + (newStamp ? ' anim' : '') + '">' + HM.stampSVG(HM.parseDate(HM.today()).d) + '</span>' +
        '<div><p>' + (newStamp ? '今日のスタンプを押しました' : '今日のスタンプは押してあります') + '</p>' +
        '<p class="muted">連続 ' + HM.store.streak() + '日・実績 ' + HM.badgeGot(cfg.id) + '/' + HM.badgeTotal(cfg.id) + '</p>' +
        '<div class="row-btns"><button class="btn small" id="res-stamps">スタンプ</button><button class="btn small" id="res-badges">実績</button></div></div></div>';
      var lines = [cfg.title + (D ? '（今日の1回 ' + D.date + '）' : multi ? '（' + modeLabel(MODE) + '）' : '')].concat(r.shareLines || []);
      if (cmp.isBest) lines.push('自己ベスト更新' + (multi ? '（' + modeLabel(MODE) + '）' : ''));
      var u = HM.selfURL(); if (u) lines.push(u);
      var shareText = lines.join('\n');
      h += '<div class="panel"><h3>結果を共有</h3>' + HM.shareBlockHTML(shareText) +
        '<button class="btn wide card-btn" id="res-card">結果を画像で保存</button></div>';
      h += '<div class="res-links"><button class="btn" id="res-ready">タイトルへ</button>' +
        '<button class="btn" id="res-records">記録</button></div>';
      h += '<div class="again-bar"><button class="btn primary wide" id="again">' + (D ? 'ふつうに もう一回' : 'もう一回') + '</button></div>';
      el.innerHTML = h;
      resAt = Date.now();
      HM.bindShare(shareText);
      var cardInfo = {
        game: cfg.title, mode: D ? '今日の1回' : multi ? modeLabel(MODE) : '', date: D ? D.date : HM.today(),
        score: r.cardScore != null ? r.cardScore : G.fmt(r.rec.score), unit: r.cardUnit != null ? r.cardUnit : cfg.unit, lines: r.cardLines || r.shareLines || [], lineMax: r.lineMax, rank: r.cardRank || null,
        stars: r.cardStars, starMax: r.cardStarMax, newBest: !!(cmp.isBest && !cmp.firstTime), art: r.cardArt,
        theme: cfg.cardTheme || (document.documentElement.getAttribute('data-kyu-theme') === 'dark' ? { bg: '#15171C', line: '#1E2128', ink: '#EDEEF0', sub: '#979DA9', panel: '#1C1F26' } : null)
      };
      G.makeCard = function () { return KD ? KD.card(cardInfo) : null; };
      $('#res-card').hidden = !KD;
      $('#res-card').addEventListener('click', function () {
        var c = G.makeCard(); if (!c) return;
        HM.sound.play('tap');
        KD.save(c, ((HM.gameById && HM.gameById(cfg.id) || {}).repo || cfg.id) + '-' + cardInfo.date + '-' + r.rec.score + '.png', cfg.title, cfg.title + ' ' + cardInfo.score + cfg.unit);
      });
      $('#res-stamps').addEventListener('click', G.openStamps);
      $('#res-badges').addEventListener('click', G.openBadges);
      $('#res-records').addEventListener('click', G.openRecords);
      $('#res-settings').addEventListener('click', function () { HM.openModal('settings'); });
      $('#again').addEventListener('click', function () { G.start(); });
      $('#res-ready').addEventListener('click', function () { G.paintReady(); G.show('scr-ready'); });
      G.show('scr-result');
      kyuSay(cmp.isBest && !cmp.firstTime ? (cfg.kyuBest || '自己ベスト こうしん！ すごい！') : (typeof cfg.kyuResult === 'function' ? cfg.kyuResult(r, cmp) : cfg.kyuResult));
      if (r.afterShow) r.afterShow(el);
      if (fresh.length) setTimeout(function () { HM.sound.play('badge'); HM.vibrate([20, 40, 20]); }, 700);
      if (newStamp) setTimeout(function () { HM.sound.play('stamp'); }, 350);
      return { cmp: cmp, fresh: fresh };
    };

    /* 結果が 出た 直後の タップは むし（プレイ中の 連打で「もう一回」や LINE を おしてしまわないように） */
    var resAt = 0;
    G.RESULT_GUARD_MS = 500;
    $('#scr-result').addEventListener('click', function (e) {
      if (Date.now() - resAt < G.RESULT_GUARD_MS) { e.preventDefault(); e.stopPropagation(); }
    }, true);
    /* もどるボタンで もどってきたとき（ページの キャッシュ）・ほかの タブで 記録が かわったとき */
    window.addEventListener('pageshow', function (e) { if (e.persisted && !$('#scr-ready').hidden) G.paintReady(); });
    window.addEventListener('storage', function () { if (!$('#scr-ready').hidden) G.paintReady(); });

    G.paintReady();
    G.show('scr-ready');
    G.firstTutorial = function () { if (!HM.store.tutorialSeen(cfg.id)) G.openTutorial(); };
    /* 一覧の「▶ チュートリアル」（?tutorial=1）から来たら、最初に 遊び方 */
    var KB = window.KyuppoBrand = window.KyuppoBrand || {};
    KB.onTutorial = function () { if (tut.hidden) G.openTutorial(); };
    if (/[?&]tutorial=1(&|$)/.test(location.search)) window.addEventListener('load', function () { if (!KB.ready && tut.hidden) G.openTutorial(); });
    return G;
  };
})();
