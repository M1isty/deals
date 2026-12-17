// 每日好康懶人包 — 前端互動：已結束判斷、搜尋、隱藏已結束、複製代碼、頁籤高亮
(function () {
  var cards = [].slice.call(document.querySelectorAll('.card'));
  var now = new Date();
  var today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

  // 效期 "11/27–11/29" → 結束日早於今天就標「已結束」
  cards.forEach(function (c) {
    var m = (c.dataset.valid || '').match(/[–-]\s*(\d{1,2})\/(\d{1,2})/);
    if (!m) return;
    var y = today.getFullYear(), mo = +m[1] - 1;
    if (mo - today.getMonth() > 6) y -= 1;      // 去年底的活動
    if (today.getMonth() - mo > 6) y += 1;      // 跨年活動
    if (new Date(y, mo, +m[2]) < today) c.classList.add('is-ended');
  });

  var q = document.getElementById('q');
  var hide = document.getElementById('hideEnded');
  try { if (hide && localStorage.getItem('hideEnded') === '1') hide.checked = true; } catch (e) {}
  function apply() {
    var kw = q ? q.value.trim().toLowerCase() : '';
    cards.forEach(function (c) {
      var off = (kw && c.dataset.q.indexOf(kw) < 0) || (hide && hide.checked && c.classList.contains('is-ended'));
      c.classList.toggle('hide', !!off);
    });
  }
  if (q) q.addEventListener('input', apply);
  if (hide) hide.addEventListener('change', function () {
    try { localStorage.setItem('hideEnded', hide.checked ? '1' : '0'); } catch (e) {}
    apply();
  });
  apply();

  // 複製優惠碼
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.code');
    if (!b) return;
    var t = b.dataset.code, label = b.innerHTML;
    function fallback() {  // 部分 App 內建瀏覽器沒有 clipboard API
      var ta = document.createElement('textarea'); ta.value = t; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); var ok = document.execCommand('copy'); ta.remove();
      return ok ? Promise.resolve() : Promise.reject();
    }
    (navigator.clipboard ? navigator.clipboard.writeText(t).catch(fallback) : fallback()).then(function () {
      b.classList.add('ok'); b.innerHTML = b.classList.contains('cpc') ? '<b>' + t + '</b><span>已複製 ✓</span>' : '已複製 ✓';
      setTimeout(function () { b.classList.remove('ok'); b.innerHTML = label; }, 1400);
    }).catch(function () {});
  });

  // 捲動時高亮對應頁籤
  var tabs = {};
  [].forEach.call(document.querySelectorAll('.tab'), function (a) { tabs[a.getAttribute('href').slice(1)] = a; });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) {
        if (!en.isIntersecting) return;
        Object.keys(tabs).forEach(function (k) { tabs[k].classList.toggle('on', k === en.target.id); });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    [].forEach.call(document.querySelectorAll('.sec'), function (s) { io.observe(s); });
  }
})();

// 熱門專題頁：日期頁籤、搜尋、排序、隱藏已結束
(function () {
  var grid = document.getElementById('pgrid');
  if (!grid) return;
  var cards = [].slice.call(grid.children);
  var q = document.getElementById('pq'), sort = document.getElementById('sort'),
      hide = document.getElementById('hideGone'), shown = document.getElementById('shown');
  var day = '', grp = '';
  var today = new Date().toISOString().slice(0, 10);
  cards.forEach(function (c) { if (c.dataset.end && c.dataset.end < today) c.classList.add('gone'); });
  function apply() {
    var kw = q.value.trim().toLowerCase(), n = 0;
    cards.forEach(function (c) {
      var off = (kw && c.dataset.q.indexOf(kw) < 0) || (day && c.dataset.start !== day) ||
                (grp && ('|' + c.dataset.grp + '|').indexOf('|' + grp + '|') < 0) ||
                (hide.checked && c.classList.contains('gone'));
      c.classList.toggle('hide', !!off); if (!off) n++;
    });
    var k = sort.value;
    cards.slice().sort(function (a, b) {
      var A = a.dataset, B = b.dataset;
      if (k === 'low') return A.price - B.price;
      if (k === 'high') return B.price - A.price;
      if (k === 'save') return B.save - A.save;
      return B.pct - A.pct;
    }).forEach(function (c) { grid.appendChild(c); });
    shown.textContent = '　目前顯示 ' + n + ' 項';
  }
  [].forEach.call(document.querySelectorAll('.dt'), function (b) {
    b.addEventListener('click', function () {
      [].forEach.call(document.querySelectorAll('.dt'), function (x) { x.classList.remove('on'); });
      b.classList.add('on'); day = b.dataset.day || ''; grp = b.dataset.grp || ''; apply();
    });
  });
  q.addEventListener('input', apply); sort.addEventListener('change', apply); hide.addEventListener('change', apply);
  apply();
})();

// 中 / En 切換：介面文字用 data-en 即時切換；卡片內容由 Google 翻譯外掛翻成英文
(function () {
  var KEY = 'lang', btn = document.getElementById('lang');
  function get() { try { return localStorage.getItem(KEY) || 'zh'; } catch (e) { return 'zh'; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  function setCookie(v) {
    var exp = v ? '' : ';expires=Thu, 01 Jan 1970 00:00:00 GMT';
    var val = v ? '/zh-TW/en' : '';
    document.cookie = 'googtrans=' + val + ';path=/' + exp;
    document.cookie = 'googtrans=' + val + ';path=/;domain=' + location.hostname + exp;
  }
  function swapUI(en) {
    document.documentElement.lang = en ? 'en' : 'zh-Hant';
    [].forEach.call(document.querySelectorAll('[data-en]'), function (el) {
      if (!el.hasAttribute('data-zh')) el.setAttribute('data-zh', el.textContent);
      el.textContent = en ? el.getAttribute('data-en') : el.getAttribute('data-zh');
    });
    [].forEach.call(document.querySelectorAll('[data-en-ph]'), function (el) {
      if (!el.hasAttribute('data-zh-ph')) el.setAttribute('data-zh-ph', el.placeholder);
      el.placeholder = en ? el.getAttribute('data-en-ph') : el.getAttribute('data-zh-ph');
    });
    if (btn) btn.setAttribute('data-cur', en ? 'en' : 'zh');
  }
  function loadTranslator() {
    if (window.__gtLoaded) return; window.__gtLoaded = true;
    var box = document.createElement('div'); box.id = 'gt'; box.style.display = 'none';
    document.body.appendChild(box);
    window.gtInit = function () {
      /* global google */
      new google.translate.TranslateElement({ pageLanguage: 'zh-TW', includedLanguages: 'en', autoDisplay: false }, 'gt');
      var tries = 0, t = setInterval(function () {
        var sel = document.querySelector('#gt select.goog-te-combo');
        if (sel || ++tries > 40) {
          clearInterval(t);
          if (sel) { sel.value = 'en'; sel.dispatchEvent(new Event('change')); }
        }
      }, 250);
    };
    var s = document.createElement('script');
    s.src = 'https://translate.google.com/translate_a/element.js?cb=gtInit';
    document.body.appendChild(s);
  }
  // 中文介面的按鈕文字（複製）切換也一起處理
  if (get() === 'en') { swapUI(true); setCookie(true); loadTranslator(); }
  else { swapUI(false); }
  if (btn) btn.addEventListener('click', function () {
    if (get() === 'en') { set('zh'); setCookie(false); location.reload(); }
    else { set('en'); swapUI(true); setCookie(true); loadTranslator(); }
  });
})();

// ---- 有 App 的網站：第一次點連結時讓使用者選「App／瀏覽器」，之後記住 ----
(function () {
  var ua = navigator.userAgent, AND = /Android/i.test(ua), IOS = /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  if (!AND && !IOS) return;  // 電腦版直接開網頁
  // host 比對 → App 設定。deep：App 會接手這個網址（App Links / Universal Links）；否則只能開 App 首頁
  var APPS = [
    { id: 'pkcard', name: 'PK雙饗卡', hosts: /(^|\.)(kfcclub|pizzahut|pkcard)\.com\.tw$/, android: 'tw.com.pkcard',
      ios: 'itms-apps://apps.apple.com/app/id1277406216', androidUrl: 'https://www.pkcard.com.tw/' },
    { id: 'costco', name: 'Costco 好市多', hosts: /(^|\.)costco\.com\.tw$/, android: 'tw.com.costco', ios: 'itms-apps://apps.apple.com/app/id1000489499' },
    { id: 'shopee', name: '蝦皮購物', hosts: /(^|\.)(shopee\.tw|shope\.ee)$/, android: 'com.shopee.tw', deep: true, ios: 'same' },
    { id: 'momo', name: 'momo購物', hosts: /(^|\.)momoshop\.com\.tw$/, android: 'com.momo.mobile.shoppingv2' }
  ];
  var KEY = 'openWith:';
  function find(u) { for (var i = 0; i < APPS.length; i++) if (APPS[i].hosts.test(u.hostname)) return APPS[i]; return null; }
  function canApp(a) { return AND ? !!a.android : !!a.ios; }
  function get(a) { try { return localStorage.getItem(KEY + a.id); } catch (e) { return null; } }
  function save(a, v) { try { localStorage.setItem(KEY + a.id, v); } catch (e) {} }
  function toast(t) {
    var d = document.createElement('div'); d.className = 'otoast'; d.textContent = t; document.body.appendChild(d);
    setTimeout(function () { d.remove(); }, 2600);
  }
  function copyLabel(a, label) {
    if (label && !a.deep && navigator.clipboard) { navigator.clipboard.writeText(label).then(function () { toast('已複製「' + label + '」，可在 App 內貼上搜尋'); }, function () {}); }
  }
  function openApp(a, href, label) {
    copyLabel(a, label);
    if (AND) {
      var fb = encodeURIComponent(href), u;
      if (a.deep || a.androidUrl) {
        var t = new URL(a.deep ? href : a.androidUrl);
        u = 'intent://' + t.host + t.pathname + t.search + '#Intent;scheme=https;package=' + a.android + ';S.browser_fallback_url=' + fb + ';end';
      } else {
        u = 'intent:#Intent;action=android.intent.action.MAIN;category=android.intent.category.LAUNCHER;package=' + a.android + ';S.browser_fallback_url=' + fb + ';end';
      }
      setTimeout(function () { location.href = u; }, label && !a.deep ? 350 : 0);
    } else {
      location.href = a.ios === 'same' ? href : a.ios;  // Universal Link：有裝就開 App
    }
  }
  function openWeb(href) { window.open(href, '_blank', 'noopener'); }
  function ask(a, href, label) {
    var m = document.createElement('div'); m.className = 'omodal';
    m.innerHTML = '<div class="obox"><b>要用什麼開啟？</b><p>這個連結可以用「' + a.name + '」App 開啟。</p>' +
      (IOS ? '<a class="oapp" href="' + (a.ios === 'same' ? href : a.ios) + '">📱 用 App 開啟</a>' : '<button class="oapp">📱 用 App 開啟</button>') +
      '<button class="oweb">🌐 用瀏覽器開啟</button>' +
      '<label><input type="checkbox" checked> 記住我的選擇</label><small>之後可在頁尾「重設開啟方式」更改</small></div>';
    document.body.appendChild(m);
    var rem = m.querySelector('input');
    m.addEventListener('click', function (e) {
      if (e.target === m) { m.remove(); return; }
      var app = e.target.closest('.oapp'), web = e.target.closest('.oweb');
      if (!app && !web) return;
      if (rem.checked) save(a, app ? 'app' : 'web');
      if (app && IOS) { copyLabel(a, label); setTimeout(function () { m.remove(); }, 300); return; }  // 讓 <a> 自己導向，iOS 才會交給 App
      m.remove();
      app ? openApp(a, href, label) : openWeb(href);
    });
  }
  document.addEventListener('click', function (e) {
    var el = e.target.closest('a[href]'); if (!el || e.defaultPrevented || el.closest('.omodal')) return;
    var u; try { u = new URL(el.href); } catch (x) { return; }
    var a = find(u); if (!a || !canApp(a)) return;
    var pn = el.querySelector('.pn'), label = pn ? (pn.firstChild.textContent || '').trim() : '';
    var pref = get(a);
    if (!(pref === 'app' && IOS)) e.preventDefault();
    if (pref === 'app' && IOS) {  // 直接改連結再讓瀏覽器照常開啟，才算使用者點擊
      copyLabel(a, label); el.href = a.ios === 'same' ? el.href : a.ios; el.target = '_self'; return;
    }
    if (pref === 'app') openApp(a, el.href, label);
    else if (pref === 'web') openWeb(el.href);
    else ask(a, el.href, label);
  });
  var r = document.getElementById('resetOpen');
  if (r) { r.hidden = false; r.addEventListener('click', function (e) {
    e.preventDefault(); APPS.forEach(function (a) { try { localStorage.removeItem(KEY + a.id); } catch (x) {} }); toast('已重設，下次點連結會再詢問');
  }); }
})();
