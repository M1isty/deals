// 這筆刷哪張（卡省風格）：搜尋商家 → 最佳選擇＋回饋明細
(function () {
  var D = window.CARD_DATA; if (!D) return;
  var $ = function (id) { return document.getElementById(id); };
  var q = $('mq'), list = $('mlist'), amt = $('amt'), lv2 = $('lv2'), out = $('result'), chips = $('chips');
  var cards = {}; D.cards.forEach(function (c) { cards[c.id] = c; });
  var cats = {}; D.categories.forEach(function (c) { cats[c.id] = c; });
  var pay = 'mobile', merchant = D.merchants[0], kind = 'all';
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

  var MINE = 'mycards', mine = null;
  try { mine = JSON.parse(localStorage.getItem(MINE) || 'null'); } catch (e) {}
  function owned(id) { return !mine || mine.indexOf(id) >= 0; }

  function rows() {
    var catId = pay === 'linepay' ? 'linepay' : merchant.c, c = cats[catId], hi = lv2.checked, a = Math.max(0, +amt.value || 0), r = [];
    D.cards.forEach(function (cd) {
      if (!owned(cd.id)) return;
      if (kind !== 'all' && cd.type !== kind) return;
      var x = cd.rates[catId];
      if (pay === 'mobile' && cd.mobile) { var ab = catId === 'japan' || catId === 'overseas'; x = cd.mobile[catId] || cd.mobile[ab ? '*abroad' : '*dom'] || x; }
      if (!x) return;
      var base = hi ? x.l2 : x.l1;
      if (cd.bonus && cd.bonus.cats.indexOf(catId) >= 0) {
        cd.bonus.plans.forEach(function (p) {
          var bonusPts = Math.min(a * p[1] / 100, p[2]);
          r.push({ id: cd.id, type: cd.type, unit: cd.unit, name: cd.name + '（' + p[0] + '）', plan: x.plan, rate: base + p[1], pts: a * base / 100 + bonusPts,
            cap: '加碼月上限 ' + fmt(p[2]) + ' 點', capped: a * p[1] / 100 > p[2],
            parts: [['基本回饋', base], [p[0] + ' 加碼', p[1]]], note: [p[3], cd.cond].filter(Boolean).join('；') });
        });
        return;
      }
      var gen = cd.rates.general ? (hi ? cd.rates.general.l2 : cd.rates.general.l1) : 0;
      var parts = (gen && gen < base && catId !== 'general') ? [['一般消費', gen], [x.plan + ' 加碼', +(base - gen).toFixed(2)]] : [[x.plan, base]];
      r.push({ id: cd.id, type: cd.type, unit: cd.unit, name: cd.name, plan: x.plan, rate: base, pts: a * base / 100, cap: '上限依銀行公告',
        parts: parts, note: [x.note, cd.how, cd.cond].filter(Boolean).join('；') });
    });
    r.sort(function (x, y) { return y.pts - x.pts || y.rate - x.rate; });
    return { list: r, cat: c, amount: a };
  }

  function card(r, best, i) {
    var col = cards[r.id].color;
    var detail = r.parts.map(function (p) { return '<div class="bd-row"><span>' + esc(p[0]) + '</span><b>' + (+p[1].toFixed(2)) + '%</b></div>'; }).join('') +
      '<div class="bd-row tot"><span>合計</span><b>' + (+r.rate.toFixed(2)) + '%</b></div>' +
      '<div class="bd-row"><span>適用方案</span><b>' + esc(r.plan) + '</b></div>' +
      (r.note ? '<div class="bd-note">' + esc(r.note) + '</div>' : '');
    return '<div class="kc' + (best ? ' best' : '') + '">' +
      (best ? '<span class="kbadge">☆ 最佳選擇</span>' : '') +
      '<div class="khead"><i class="sw" style="background:' + col + '"></i><b>' + esc(r.name) + '</b>' +
      (best ? '' : '<span class="kr-mini">' + (+r.rate.toFixed(2)) + '%</span>') + '</div>' +
      (best ? '<div class="kpay"><span>' + (pay === 'linepay' ? 'LINE Pay' : pay === 'mobile' ? 'Apple Pay／Google Pay' : '實體卡') + '</span></div>' : '') +
      '<div class="kmain"><span class="kpct">' + (+r.rate.toFixed(2)) + '%</span><div><b>' + esc(r.unit) + '</b><small>' + esc(r.cap) + (r.capped ? '（已達上限）' : '') + '</small></div>' +
      '<span class="kpts">約 ' + (r.type === '現金' ? '$' + fmt(r.pts) : fmt(r.pts) + ' 點') + '</span></div>' +
      '<details' + (best ? ' open' : '') + '><summary>回饋明細</summary>' + detail + '</details></div>';
  }

  function calc() {
    var R = rows();
    $('mtitle').textContent = merchant.n;
    $('mwarn').textContent = merchant.warn || ''; $('mwarn').hidden = !merchant.warn;
    $('msub').textContent = R.cat.icon + ' ' + (pay === 'linepay' ? 'LINE Pay 付款' : R.cat.name + (pay === 'mobile' ? '・行動支付' : '・實體卡')) + (R.amount ? '・消費 $' + fmt(R.amount) : '');
    out.innerHTML = R.list.length ? R.list.map(function (r, i) { return card(r, i === 0, i); }).join('')
      : '<p class="empty">你勾選的卡在這類消費都沒有確認過的回饋資料。</p>';
    $('mycount').textContent = mine ? mine.length + ' 張' : '全部 ' + D.cards.length + ' 張';
  }

  q.addEventListener('input', suggest); q.addEventListener('focus', suggest);
  list.addEventListener('click', function (e) { var b = e.target.closest('.mi'); if (b) pick(+b.dataset.i); });
  document.addEventListener('click', function (e) { if (!e.target.closest('.msearch')) list.hidden = true; });
  chips.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    [].forEach.call(chips.children, function (x) { x.classList.toggle('on', x === b); });
    pay = b.dataset.p; calc();
  });
  // 現金回饋／點數
  $('kinds').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    [].forEach.call($('kinds').children, function (x) { x.classList.toggle('on', x === b); });
    kind = b.dataset.k; calc();
  });
  // 我的卡
  var box = $('mybox');
  box.innerHTML = D.cards.map(function (c) {
    return '<label><input type="checkbox" value="' + c.id + '"' + (owned(c.id) ? ' checked' : '') + '><i class="sw" style="background:' + c.color + '"></i>' + esc(c.name) + '</label>';
  }).join('');
  box.addEventListener('change', function () {
    var v = [].map.call(box.querySelectorAll('input:checked'), function (x) { return x.value; });
    mine = v.length === D.cards.length ? null : v;
    try { mine ? localStorage.setItem(MINE, JSON.stringify(mine)) : localStorage.removeItem(MINE); } catch (e) {}
    calc();
  });
  [amt, lv2].forEach(function (el) { el.addEventListener('input', calc); el.addEventListener('change', calc); });
  pick(0);
})();
