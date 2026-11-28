// 蝦皮推廣連結轉換器
(function () {
  var C = window.SHOPEE_CFG; if (!C) return;
  var src = document.getElementById('src'), sub = document.getElementById('sub'),
      go = document.getElementById('go'), out = document.getElementById('out');
  function clean(u) {
    u = u.trim(); if (!u) return null;
    if (!/^https?:\/\//.test(u)) u = 'https://' + u;
    var x; try { x = new URL(u); } catch (e) { return { err: '不是有效網址' }; }
    if (!/(^|\.)shopee\.tw$/.test(x.hostname) || x.hostname === 's.shopee.tw') {
      if (/shp\.ee|s\.shopee\.tw/.test(x.hostname)) return { err: '短網址請先打開，再貼完整網址' };
      return { err: '不是蝦皮網址' };
    }
    return { url: x.origin + x.pathname };
  }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  go.addEventListener('click', function () {
    var lines = src.value.split(/\s+/).filter(Boolean).slice(0, 20);
    var s = (sub.value || '').replace(/[^\w-]/g, '').slice(0, 50);
    out.innerHTML = lines.map(function (l) {
      var c = clean(l); if (!c) return '';
      if (c.err) return '<div class="rrow"><div class="rc"><b>' + esc(l) + '</b><small class="rn">' + c.err + '</small></div></div>';
      var link = 'https://s.shopee.tw/an_redir?origin_link=' + encodeURIComponent(c.url) +
                 '&affiliate_id=' + C.affiliate_id + (s ? '&sub_id=' + s : '');
      return '<div class="rrow"><div class="rc" style="min-width:0"><small>' + esc(c.url) + '</small>' +
             '<b style="word-break:break-all;font-size:.85rem">' + esc(link) + '</b></div>' +
             '<span class="codebox"><button class="code" data-code="' + esc(link) + '">複製</button></span></div>';
    }).join('') || '<p class="empty">請貼上蝦皮連結</p>';
  });
})();

// 旅行 Pass 試算
(function () {
  var D = window.PASS_DATA; if (!D) return;
  var ps = document.getElementById('ps'), fx = document.getElementById('fx'), tr = document.getElementById('tr'),
      trw = document.getElementById('trw'), att = document.getElementById('att'), res = document.getElementById('pres'),
      note = document.getElementById('pnote');
  function cur() { return D.passes.filter(function (p) { return p.id === ps.value; })[0]; }
  function list(p) { return typeof p.attractions === 'string' ? D.sets[p.attractions] : p.attractions; }
  function sym(p) { return p.currency === 'JPY' ? '¥' : '₩'; }
  function n(v) { return Math.round(v).toLocaleString('zh-TW'); }
  function draw() {
    var p = cur(); fx.value = p.rate; note.textContent = p.note;
    trw.style.display = p.transport ? '' : 'none';
    att.innerHTML = p.transportOnly ? '<p class="note">這張是交通票，輸入不買票的話這段期間地鐵要花多少，就能算划不划算。</p>' : list(p).map(function (a, i) {
      return '<label class="ai"><input type="checkbox" data-i="' + i + '"><span>' + a.n +
        (a.z ? ' <em class="z z' + a.z + '">' + a.z + ' 區</em>' : '') + '</span><b>' + sym(p) + n(a.p) + '</b></label>';
    }).join('');
    calc();
  }
  function calc() {
    var p = cur(), L = list(p), rate = +fx.value || 0, picked = [];
    [].forEach.call(att.querySelectorAll('input:checked'), function (c) { picked.push(L[+c.dataset.i]); });
    var used = picked;
    if (p.type === 'pick') {
      var A = picked.filter(function (a) { return a.z === 'A'; }).sort(function (x, y) { return y.p - x.p; }).slice(0, p.pickA);
      var B = picked.filter(function (a) { return a.z === 'B'; }).sort(function (x, y) { return y.p - x.p; }).slice(0, p.pickB);
      used = A.concat(B);
    }
    var total = used.reduce(function (s, a) { return s + a.p; }, 0) + (p.transport ? (+tr.value || 0) : 0);
    var diff = total - p.price, s = sym(p);
    var verdict = diff > 0 ? '<span class="good">省下 ' + s + n(diff) + '（約 NT$' + n(diff * rate) + '）</span>'
                : diff < 0 ? '<span class="bad">多花 ' + s + n(-diff) + '（約 NT$' + n(-diff * rate) + '），不如單買</span>'
                : '<span>剛好打平</span>';
    var extra = (p.type === 'pick' && picked.length > used.length) ?
      '<small>已勾選 ' + picked.length + ' 個，這張票只能用 ' + (p.pickA + p.pickB) + ' 個（A 區 ' + p.pickA + '、B 區 ' + p.pickB + '），只計原價最高的組合。</small>' : '';
    res.innerHTML = '<div class="prow"><span>原價合計' + (p.transport ? '（含交通）' : '') + '</span><b>' + s + n(total) + '</b></div>' +
      '<div class="prow"><span>票券價格</span><b>' + s + n(p.price) + '</b></div>' +
      '<div class="verdict">' + (picked.length || p.transportOnly ? verdict : '勾選你要去的景點') + '</div>' + extra;
  }
  ps.addEventListener('change', draw); att.addEventListener('change', calc);
  [fx, tr].forEach(function (el) { el.addEventListener('input', calc); });
  draw();
})();
