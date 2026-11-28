// 這筆刷哪張（卡省風格）：搜尋商家 → 最佳選擇＋回饋明細
(function () {
  var D = window.CARD_DATA; if (!D) return;
  var $ = function (id) { return document.getElementById(id); };
  var q = $('mq'), list = $('mlist'), amt = $('amt'), lv2 = $('lv2'), out = $('result'), chips = $('chips');
  var cards = {}; D.cards.forEach(function (c) { cards[c.id] = c; });
  var cats = {}; D.categories.forEach(function (c) { cats[c.id] = c; });
  var pay = 'card', merchant = D.merchants[0];
  function fmt(n) { return Math.floor(n).toLocaleString('zh-TW'); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function suggest() {
    var k = q.value.trim().toLowerCase();
    var hits = D.merchants.filter(function (m) { return !k || m.n.toLowerCase().indexOf(k) >= 0 || cats[m.c].name.toLowerCase().indexOf(k) >= 0; }).slice(0, 8);
    list.innerHTML = hits.map(function (m, i) {
      return '<button type="button" class="mi" data-i="' + D.merchants.indexOf(m) + '"><span>' + cats[m.c].icon + '</span><b>' + esc(m.n) + '</b><small>' + esc(cats[m.c].name) + '</small></button>';
    }).join('') || '<p class="empty">找不到這個商家，試試輸入類別，例如「網購」「百貨」</p>';
    list.hidden = false;
  }
  function pick(i) { merchant = D.merchants[i]; q.value = merchant.n; list.hidden = true; calc(); }

  function rows() {
    var catId = pay === 'linepay' ? 'linepay' : merchant.c, c = cats[catId], hi = lv2.checked, a = Math.max(0, +amt.value || 0), r = [];
    ['cube', 'richart'].forEach(function (id) {
      var x = c.rates[id], rate = hi ? x.l2 : x.l1, base = 0.3, bonus = Math.max(0, rate - base);
      r.push({ id: id, name: cards[id].name, plan: x.plan, rate: rate, pts: a * rate / 100,
        cap: '無上限', parts: [['一般消費', base], [x.plan + ' 加碼', bonus]] });
    });
    var u = c.rates.unicard, b = hi ? 1 : 0.3;
    if (u.bonus) {
      [['UP選', 3.5, 5000], ['簡單選', 2, 1000]].forEach(function (p) {
        var bonusPts = Math.min(a * p[1] / 100, p[2]);
        r.push({ id: 'unicard', name: cards.unicard.name + '（' + p[0] + '）', plan: u.plan, rate: b + p[1], pts: a * b / 100 + bonusPts,
          cap: '加碼月上限 ' + fmt(p[2]) + ' 點', capped: a * p[1] / 100 > p[2],
          parts: [['基本回饋', b], [p[0] + ' 加碼', p[1]]], note: p[0] === 'UP選' ? '需達任務或每月 149 點訂閱' : '' });
      });
    } else {
      r.push({ id: 'unicard', name: cards.unicard.name, plan: u.plan, rate: b, pts: a * b / 100, cap: '無上限', parts: [['基本回饋', b]] });
    }
    r.sort(function (x, y) { return y.pts - x.pts || y.rate - x.rate; });
    return { list: r, cat: c, amount: a };
  }

  function card(r, best, i) {
    var col = cards[r.id].color;
    var detail = r.parts.map(function (p) { return '<div class="bd-row"><span>' + esc(p[0]) + '</span><b>' + (+p[1].toFixed(2)) + '%</b></div>'; }).join('') +
      '<div class="bd-row tot"><span>合計</span><b>' + (+r.rate.toFixed(2)) + '%</b></div>' +
      '<div class="bd-row"><span>要切換的方案</span><b>' + esc(r.plan) + '</b></div>' +
      (r.note ? '<div class="bd-row"><span>條件</span><b>' + esc(r.note) + '</b></div>' : '');
    return '<div class="kc' + (best ? ' best' : '') + '">' +
      (best ? '<span class="kbadge">☆ 最佳選擇</span>' : '') +
      '<div class="khead"><i class="sw" style="background:' + col + '"></i><b>' + esc(r.name) + '</b>' +
      (best ? '' : '<span class="kr-mini">' + (+r.rate.toFixed(2)) + '%</span>') + '</div>' +
      (best ? '<div class="kpay"><span>' + (pay === 'linepay' ? 'LINE Pay' : 'Apple Pay') + '</span><span>實體卡</span></div>' : '') +
      '<div class="kmain"><span class="kpct">' + (+r.rate.toFixed(2)) + '%</span><div><b>點數</b><small>' + esc(r.cap) + (r.capped ? '（已達上限）' : '') + '</small></div>' +
      '<span class="kpts">約 ' + fmt(r.pts) + ' 點</span></div>' +
      '<details' + (best ? ' open' : '') + '><summary>回饋明細</summary>' + detail + '</details></div>';
  }

  function calc() {
    var R = rows();
    $('mtitle').textContent = merchant.n;
    $('msub').textContent = R.cat.icon + ' ' + (pay === 'linepay' ? 'LINE Pay 付款' : R.cat.name) + (R.amount ? '・消費 $' + fmt(R.amount) : '');
    out.innerHTML = R.list.map(function (r, i) { return card(r, i === 0, i); }).join('');
  }

  q.addEventListener('input', suggest); q.addEventListener('focus', suggest);
  list.addEventListener('click', function (e) { var b = e.target.closest('.mi'); if (b) pick(+b.dataset.i); });
  document.addEventListener('click', function (e) { if (!e.target.closest('.msearch')) list.hidden = true; });
  chips.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    [].forEach.call(chips.children, function (x) { x.classList.toggle('on', x === b); });
    pay = b.dataset.p; calc();
  });
  [amt, lv2].forEach(function (el) { el.addEventListener('input', calc); el.addEventListener('change', calc); });
  pick(0);
})();
