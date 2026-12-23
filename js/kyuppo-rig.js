/* KYUPPO WORKS キュッポの「共通リグ」 kyuppo-rig.js v1（キャラクター設定書 kyuppo-bible.md の 2章）
 * 1つの部品セット（耳・フード・顔・番号の丸・ほっぺ・ひげ）＋ 10の表情（目・まゆ・口・おまけ）＋ 3つのポーズ。
 * 表情の形は「顔の座標」（目と目のまん中が 0,0・目は x=±20・下が +y）の SVG パスで1回だけ書いてある：
 *   - SVG で使う：KyuppoRig.svg('happy', { size: 120, pose: 'idle' })  → <svg>…</svg> の文字
 *   - Canvas で使う：KyuppoRig.face(ctx, 'happy', { x, y, s })         （Path2D に同じパスを渡す。ゲームの中の顔もこれと同じ形）
 * 外部ライブラリなし・ブラウザでも node でも動く。色は KyuppoRig.C（ブランドの黄色 #F5C21B）。 */
(function (root) {
  'use strict';
  var C = {
    yellow: '#F5C21B', yellowHi: '#FFE9A6', yellowLo: '#E0A90E', face: '#FFFBF2', line: '#5A3E2B', ink: '#3A2630',
    cheek: '#F7A9B5', nose: '#FF8AA0', mouth: '#E8606E', mouthIn: '#B8404E', tongue: '#FF9AAE', tear: '#7FD0FF', sweat: '#8FD8FF',
    badge: '#FFFFFF', badgeInk: '#3A2A1E', spark: '#FFD23F'
  };
  function E(cx, cy, rx, ry) { return 'M' + (cx - rx) + ',' + cy + 'a' + rx + ',' + ry + ' 0 1,0 ' + (2 * rx) + ',0a' + rx + ',' + ry + ' 0 1,0 ' + (-2 * rx) + ',0Z'; }
  function both(f) { return [f(-1), f(1)]; }
  function eyeDot(rx, ry, dy, hl) {   // 黒目＋光2つ（ゲームの顔）
    var out = [];
    both(function (k) {
      var x = k * 20;
      out.push([E(x, dy || 0, rx, ry), C.ink]);
      if (hl !== false) { out.push([E(x + rx * 0.3, (dy || 0) - ry * 0.42, rx * 0.42, rx * 0.42), '#fff']); out.push([E(x - rx * 0.4, (dy || 0) + ry * 0.42, rx * 0.18, rx * 0.18), '#fff']); }
    });
    return out;
  }
  function stroke(d, w, col) { return [d, null, col || C.ink, w || 4]; }
  var MOUTH_W = 'M-8,17Q-4,23 0,17Q4,23 8,17';                  // ω
  var NOSE = ['M-3,12L3,12L0,15Z', C.nose];
  // 表情：[d, fill, stroke, width]。順に描く。extra は顔の外（汗・涙・キラキラ・Zzz）
  var X = {
    normal:    { eyes: eyeDot(10, 12), mouth: [stroke(MOUTH_W, 3)] },
    happy:     { eyes: both(function (k) { return stroke('M' + (k * 20 - 10) + ',4Q' + (k * 20) + ',-12 ' + (k * 20 + 10) + ',4', 4.2); }),
                 mouth: [['M-10,17Q0,34 10,17Z', C.mouth, C.ink, 3]] },
    excited:   { eyes: [].concat(eyeDot(11, 13, 0, false), both(function (k) { var x = k * 20 + 3, y = -4; return ['M' + x + ',' + (y - 7) + 'Q' + (x + 1) + ',' + (y - 1) + ' ' + (x + 7) + ',' + y + 'Q' + (x + 1) + ',' + (y + 1) + ' ' + x + ',' + (y + 7) + 'Q' + (x - 1) + ',' + (y + 1) + ' ' + (x - 7) + ',' + y + 'Q' + (x - 1) + ',' + (y - 1) + ' ' + x + ',' + (y - 7) + 'Z', '#fff']; })),
                 mouth: [['M-11,16Q0,16 11,16Q10,33 0,33Q-10,33 -11,16Z', C.mouthIn, C.ink, 3], [E(0, 28, 6, 3.5), C.tongue]],
                 extra: [['M-62,-44l4,10l10,4l-10,4l-4,10l-4,-10l-10,-4l10,-4Z', C.spark, C.line, 1.8], ['M60,-52l3,8l8,3l-8,3l-3,8l-3,-8l-8,-3l8,-3Z', C.spark, C.line, 1.8]] },
    worried:   { eyes: [].concat(eyeDot(8.5, 10, 2), both(function (k) { return stroke('M' + (k * 30) + ',-12L' + (k * 11) + ',-19', 3.2); })),
                 mouth: [stroke('M-10,21q2.5,-4 5,0q2.5,4 5,0q2.5,-4 5,0q2.5,4 5,0', 3)],
                 extra: [['M40,-26q-7,10 0,13q7,-3 0,-13Z', C.sweat, C.line, 1.6]] },
    sad:       { eyes: [].concat(eyeDot(8, 9, 3), both(function (k) { return stroke('M' + (k * 32) + ',-7L' + (k * 14) + ',-14', 3.2); })),
                 mouth: [stroke('M-8,24Q0,16 8,24', 3)],
                 extra: [['M24,13Q31,25 24,27Q17,25 24,13Z', C.tear]] },
    surprised: { eyes: [].concat(eyeDot(7.5, 9.5, -1), both(function (k) { return stroke('M' + (k * 29) + ',-17Q' + (k * 20) + ',-26 ' + (k * 11) + ',-17', 3); })),
                 mouth: [[E(0, 22, 5, 6.5), C.mouthIn, C.ink, 3]],
                 extra: [['M58,-60l7,0l-2,22l-3,0Z', C.mouth, C.line, 1.4], [E(61.5, -30, 3.2, 3.2), C.mouth, C.line, 1.4]] },
    focused:   { eyes: [].concat(both(function (k) { var x = k * 20; return ['M' + (x - 10) + ',-1A10,10 0 0,0 ' + (x + 10) + ',-1Z', C.ink]; }),
                         both(function (k) { var x = k * 20; return [E(x + 3, 2, 2.6, 2.6), '#fff']; }),
                         both(function (k) { return stroke('M' + (k * 31) + ',-13L' + (k * 10) + ',-7', 3.6); })),
                 mouth: [stroke('M-6,20L6,20', 3)] },
    proud:     { eyes: [].concat(both(function (k) { return stroke('M' + (k * 20 - 9) + ',2Q' + (k * 20) + ',-6 ' + (k * 20 + 9) + ',2', 4); }),
                         both(function (k) { return stroke('M' + (k * 29) + ',-15Q' + (k * 20) + ',-19 ' + (k * 11) + ',-15', 2.6); })),
                 mouth: [['M-9,16Q1,27 10,14Q2,20 -9,16Z', C.mouth, C.ink, 2.6]],
                 extra: [['M-62,-30l3,8l8,3l-8,3l-3,8l-3,-8l-8,-3l8,-3Z', C.spark, C.line, 1.8]] },
    sleepy:    { eyes: both(function (k) { return stroke('M' + (k * 20 - 9) + ',3Q' + (k * 20) + ',8 ' + (k * 20 + 9) + ',3', 3.6); }),
                 mouth: [[E(0, 21, 3.5, 4), C.mouthIn, C.ink, 2.4]],
                 extra: [['M50,-46h12l-12,13h12', null, C.line, 3], ['M66,-64h8l-8,9h8', null, C.line, 2.4]] },
    blink:     { eyes: both(function (k) { return stroke('M' + (k * 20 - 9) + ',2Q' + (k * 20) + ',6 ' + (k * 20 + 9) + ',2', 4); }), mouth: [stroke(MOUTH_W, 3)] },   // まばたき（表情の数には入れない・ふつうの間に 0.14 秒）
    wink:      { eyes: [].concat(eyeDot(10, 12).slice(0, 3), [stroke('M11,2Q20,-6 29,2', 4.2)]),
                 mouth: [['M-9,16Q0,29 9,16Z', C.mouth, C.ink, 3]] }
  };
  var ORDER = ['normal', 'happy', 'excited', 'worried', 'sad', 'surprised', 'focused', 'proud', 'sleepy', 'wink'];
  var NAME_JA = { normal: 'ふつう', happy: 'うれしい', excited: 'わくわく', worried: 'こまった', sad: 'かなしい', surprised: 'びっくり', focused: 'しゅうちゅう', proud: 'えっへん', sleepy: 'ねむい', wink: 'ウインク' };
  // ポーズ（時間・動き）：SVG は CSS、Canvas は pose(t) で y・回転・つぶれ を返す
  var POSE = {
    idle:   { dur: 2.4, ease: 'ease-in-out', css: '@keyframes kr-idle{0%,100%{transform:translateY(0) scale(1,1)}50%{transform:translateY(-4%) scale(.985,1.015)}}' },
    cheer:  { dur: 0.7, ease: 'cubic-bezier(.3,1.6,.5,1)', css: '@keyframes kr-cheer{0%{transform:translateY(0) scale(1.06,.92)}40%{transform:translateY(-16%) scale(.95,1.06) rotate(-4deg)}70%{transform:translateY(-6%) rotate(3deg)}100%{transform:translateY(0) scale(1,1)}}' },
    flinch: { dur: 0.45, ease: 'ease-out', css: '@keyframes kr-flinch{0%{transform:translateX(0) scale(1,1)}20%{transform:translateX(-5%) scale(1.08,.9) rotate(-6deg)}45%{transform:translateX(4%) rotate(4deg)}70%{transform:translateX(-2%) rotate(-2deg)}100%{transform:translateX(0) scale(1,1)}}' }
  };
  function pose(name, t) {   // t 秒 → { dy, rot, sx, sy }（半径に対する割合）
    var p = POSE[name]; if (!p) return { dy: 0, rot: 0, sx: 1, sy: 1 };
    var u = (t % p.dur) / p.dur;
    if (name === 'idle') { var w = Math.sin(u * Math.PI * 2 - Math.PI / 2) * 0.5 + 0.5; return { dy: -0.04 * w, rot: 0, sx: 1 - 0.015 * w, sy: 1 + 0.015 * w }; }
    if (name === 'cheer') { var j = Math.sin(Math.min(1, u / 0.7) * Math.PI); return { dy: -0.16 * j, rot: -0.07 * Math.sin(u * Math.PI * 2), sx: 1 - 0.05 * j, sy: 1 + 0.06 * j }; }
    var d = Math.exp(-u * 4); return { dy: 0, rot: -0.1 * Math.sin(u * 18) * d, sx: 1 + 0.08 * d, sy: 1 - 0.1 * d, dx: -0.05 * Math.sin(u * 18) * d };
  }
  function partsSvg(list) {
    return list.map(function (o) {
      return '<path d="' + o[0] + '" fill="' + (o[1] || 'none') + '"' + (o[2] ? ' stroke="' + o[2] + '" stroke-width="' + (o[3] || 3) + '" stroke-linecap="round" stroke-linejoin="round"' : '') + '/>';
    }).join('');
  }
  // 体（どの表情でも同じ部品）。120×120 の箱。顔の座標の原点は (60,74)、0.68 倍
  var FS = 0.68, FX = 60, FY = 74;
  function body(opt) {
    var ear = opt.earUp ? -4 : 0, L = C.line;
    return '<g stroke="' + L + '" stroke-width="3.2" stroke-linejoin="round">' +
      '<path d="M22 54 L16 ' + (12 + ear) + ' L50 30Z" fill="' + C.yellow + '"/><path d="M98 54 L104 ' + (12 + ear) + ' L70 30Z" fill="' + C.yellow + '"/>' +
      '<path d="M26 43 L23 ' + (21 + ear) + ' L42 31Z" fill="' + C.yellowHi + '" stroke="none"/><path d="M94 43 L97 ' + (21 + ear) + ' L78 31Z" fill="' + C.yellowHi + '" stroke="none"/>' +
      '<circle cx="60" cy="67" r="45" fill="' + C.yellow + '"/>' +
      '<ellipse cx="60" cy="76" rx="38" ry="32" fill="' + C.face + '"/>' +
      '<circle cx="60" cy="30" r="8.5" fill="' + C.badge + '"/></g>' +
      '<text x="60" y="34.2" font-family="Arial,Helvetica,sans-serif" font-weight="900" font-size="12" text-anchor="middle" fill="' + C.badgeInk + '">1</text>' +
      '<ellipse cx="32" cy="44" rx="8" ry="4.5" fill="#fff" opacity=".55" transform="rotate(-38 32 44)"/>' +
      '<ellipse cx="60" cy="99" rx="30" ry="7" fill="#E9E2D4" opacity=".5"/>' +
      '<ellipse cx="34" cy="85" rx="7" ry="4.2" fill="' + C.cheek + '"/><ellipse cx="86" cy="85" rx="7" ry="4.2" fill="' + C.cheek + '"/>' +
      '<g stroke="' + L + '" stroke-width="1.8" stroke-linecap="round"><path d="M14 78 L29 80"/><path d="M14 86 L29 85"/><path d="M106 78 L91 80"/><path d="M106 86 L91 85"/></g>';
  }
  function svg(name, opt) {
    opt = opt || {};
    var x = X[name] || X.normal, size = opt.size || 120, p = opt.pose && POSE[opt.pose];
    var anim = p ? '<style>' + p.css + '.kr-' + opt.pose + '{transform-box:fill-box;transform-origin:50% 100%;animation:kr-' + opt.pose + ' ' + p.dur + 's ' + p.ease + ' infinite}@media (prefers-reduced-motion:reduce){.kr-' + opt.pose + '{animation:none}}</style>' : '';
    var face = '<g transform="translate(' + FX + ' ' + FY + ') scale(' + FS + ')">' + partsSvg([NOSE]) + partsSvg(x.eyes) + partsSvg(x.mouth) + partsSvg(x.extra || []) + '</g>';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -6 132 124" width="' + size + '" height="' + Math.round(size * 124 / 132) + '" role="img" aria-label="キュッポ（' + (NAME_JA[name] || name) + '）">' + anim +
      '<g class="' + (p ? 'kr-' + opt.pose : '') + '">' + body({ earUp: name === 'excited' || name === 'surprised' || opt.pose === 'cheer' }) + face + '</g></svg>';
  }
  var P2 = {};
  function face(ctx, name, o) {   // Canvas：顔のパーツだけ（体はゲームがそれぞれ描く）。o = { x, y, s, ink, skipExtra }
    var x = X[name] || X.normal, list = [NOSE].concat(x.eyes, x.mouth, o && o.skipExtra ? [] : (x.extra || []));
    ctx.save(); ctx.translate(o.x || 0, o.y || 0); ctx.scale(o.s || 1, o.s || 1); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (var i = 0; i < list.length; i++) {
      var it = list[i], p = P2[it[0]] || (P2[it[0]] = new Path2D(it[0]));
      if (it[1]) { ctx.fillStyle = it[1]; ctx.fill(p); }
      if (it[2]) { ctx.strokeStyle = it[2] === C.ink && o.ink ? o.ink : it[2]; ctx.lineWidth = it[3] || 3; ctx.stroke(p); }
    }
    ctx.restore();
  }
  var api = { version: 1, C: C, X: X, ORDER: ORDER, NAME_JA: NAME_JA, POSE: POSE, pose: pose, svg: svg, face: face };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.KyuppoRig = api;
})(this);
