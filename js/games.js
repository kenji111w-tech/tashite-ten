/* このゲームの情報・実績（バッジ）の一覧。このゲームだけで完結する。 */
(function () {
  'use strict';
  var HM = (window.HM = window.HM || {});

  HM.TITLE = 'テンスクエア';
  HM.GAMES = [
    { id: 'ten', no: '', title: 'テンスクエア', repo: 'tashite-ten', unit: '個',
      modes: [{ id: 'normal', label: '通常' }, { id: 'daily', label: '今日の盤面' }, { id: 'practice', label: '練習' }] }
  ];

  /* 実績。mark は色にたよらない しるし（文字） */
  HM.BADGES = {
    ten: [
      { id: 's40', mark: '40', name: '40個', desc: '2分で40個消す' },
      { id: 's70', mark: '70', name: '70個', desc: '2分で70個消す' },
      { id: 's100', mark: '100', name: '100個', desc: '2分で100個消す' },
      { id: 's130', mark: '130', name: '130個', desc: '2分で130個消す' },
      { id: 'g4', mark: '4', name: '四つ組', desc: '一度に4個以上まとめて消す' },
      { id: 'g6', mark: '6', name: '大きな囲み', desc: '一度に6個以上まとめて消す' },
      { id: 'pace60', mark: '速', name: '1分60個ペース', desc: '2分で120個（1分あたり60個）' },
      { id: 'daily1', mark: '日', name: '今日の盤面', desc: '今日の盤面を遊ぶ' },
      { id: 'daily5', mark: '5', name: '日課', desc: '今日の盤面を5日遊ぶ' },
      { id: 'clean', mark: '尽', name: '消し尽くし', desc: '消せる組がなくなるまで消す' },
      { id: 'plays10', mark: '回', name: '常連', desc: '通算10回プレイ' },
      { id: 'total1000', mark: '千', name: '通算1000個', desc: '通算で1000個消す' }
    ]
  };
  HM.badgeTotal = function (id) {
    var n = 0;
    for (var g in HM.BADGES) if (!id || g === id) n += HM.BADGES[g].length;
    return n;
  };
  HM.badgeGot = function (id) {
    var n = 0;
    for (var g in HM.BADGES) {
      if (id && g !== id) continue;
      var got = HM.store.badges(g);
      HM.BADGES[g].forEach(function (b) { if (got[b.id]) n++; });
    }
    return n;
  };
  HM.modesOf = function (g) { return g.modes || [{ id: 'normal', label: '' }]; };
  HM.gameById = function (id) {
    for (var i = 0; i < HM.GAMES.length; i++) if (HM.GAMES[i].id === id) return HM.GAMES[i];
    return null;
  };
})();
