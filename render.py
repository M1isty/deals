"""把 docs/data/*.json 產生成靜態網頁。

網址結構（GitHub Pages /docs）：
    /                    最新一期
    /2026-11-27/         指定日期
    /calendar/           月曆總覽
    /feed.xml            RSS
"""
from __future__ import annotations

import calendar
import datetime as dt
import html
import json
import os
import pathlib
import re
import hashlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
DOCS = ROOT / "docs"
DATA = DOCS / "data"
SITE_NAME = os.environ.get("SITE_NAME", "每日好康懶人包")
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
WEEK = "一二三四五六日"


def _ver() -> str:
    h = hashlib.md5()
    for f in ("style.css", "app.js", "tools.js"):
        p = DOCS / f
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:8]


V = _ver()
SECTIONS = [
    ("picks", "💥", "今日超值精選", "推文最熱烈的好康"),
    ("coupons", "🧧", "優惠券情報", "折價券、優惠碼、點數回饋"),
    ("sales", "🛍️", "限時特價", "網購、賣場、餐飲特價"),
    ("draws", "🎟️", "每日抽獎區", "抽獎、轉盤、填問卷送"),
]
TAB_NAMES = {"picks": "精選", "coupons": "優惠券", "sales": "限時特價", "draws": "每日抽獎"}
EN = {
    "picks": ("Picks", "Today's Top Picks", "Hottest deals of the day"),
    "coupons": ("Coupons", "Coupons & Cashback", "Coupons, promo codes, points"),
    "sales": ("Flash Sales", "Limited-Time Sales", "Online, retail and dining deals"),
    "draws": ("Daily Draws", "Daily Draws", "Lucky draws, spins, surveys"),
}
e = html.escape

PIG = """<svg class="pig" viewBox="0 0 120 100" aria-hidden="true">
<ellipse cx="60" cy="58" rx="44" ry="34" fill="#ffb4c1" stroke="#7a3b2e" stroke-width="3"/>
<path d="M30 30 L26 12 L44 24 Z" fill="#ff9fb1" stroke="#7a3b2e" stroke-width="3" stroke-linejoin="round"/>
<path d="M70 26 L84 12 L86 32 Z" fill="#ff9fb1" stroke="#7a3b2e" stroke-width="3" stroke-linejoin="round"/>
<rect x="48" y="26" width="24" height="5" rx="2.5" fill="#7a3b2e"/>
<ellipse cx="92" cy="62" rx="12" ry="10" fill="#ff9fb1" stroke="#7a3b2e" stroke-width="3"/>
<circle cx="88" cy="62" r="2" fill="#7a3b2e"/><circle cx="96" cy="62" r="2" fill="#7a3b2e"/>
<circle cx="72" cy="48" r="3.2" fill="#7a3b2e"/>
<path d="M36 88 v8 M56 90 v8 M74 90 v8" stroke="#7a3b2e" stroke-width="5" stroke-linecap="round"/>
<circle cx="60" cy="8" r="7" fill="#ffd43b" stroke="#7a3b2e" stroke-width="2.5"/>
<text x="60" y="11.5" font-size="9" text-anchor="middle" fill="#7a3b2e" font-weight="700">$</text>
</svg>"""


def T(zh: str, en: str) -> str:
    """雙語文字：預設中文，切到 En 時由 app.js 換成英文。"""
    return f'<span class="notranslate" data-en="{e(en)}">{zh}</span>'


def load_all() -> list[dict]:
    eds = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(DATA.glob("*.json"))]
    return sorted(eds, key=lambda d: d["date"])


def md(d: str) -> str:
    x = dt.date.fromisoformat(d)
    return f"{x.month}/{x.day}"


def head(title: str, rel: str, desc: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc or SITE_NAME)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc or SITE_NAME)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Huninn&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}style.css?v={V}">
<link rel="icon" type="image/png" href="{rel}favicon-64.png">
<link rel="apple-touch-icon" href="{rel}apple-touch-icon.png">
<link rel="manifest" href="{rel}manifest.webmanifest">
<meta name="theme-color" content="#ff7a45">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="好康懶人包">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="alternate" type="application/rss+xml" title="{e(SITE_NAME)}" href="{rel}feed.xml">
</head><body>
<header class="site"><div class="wrap">
<a class="brand" href="{rel or './'}">{PIG}<span class="notranslate" data-en="Daily Deals Digest">{e(SITE_NAME)}</span></a>
<nav><a href="{rel or './'}">{T("每日好康", "Today")}</a><a href="{rel}tools/">{T("省錢工具", "Tools")}</a><a href="{rel}travel/">{T("旅遊攻略", "Travel")}</a><a href="{rel}calendar/">{T("月曆總覽", "Calendar")}</a><a href="{rel}feed.xml">RSS</a>
<button id="lang" class="lang notranslate" type="button" aria-label="切換語言 / Switch language"><b data-l="zh">中</b>/<b data-l="en">En</b></button></nav>
</div></header>
<main class="wrap">"""


def foot(rel: str) -> str:
    return f"""</main>
<footer class="site"><div class="wrap">
<p>🐷 資料每天台北時間 17:00 自動整理自 PTT 省錢、電子優惠券、超商、行動支付等看板的網友分享，以及各大賣場／通路的活動新聞。</p>
<p>價格、數量與活動條款隨時可能變動，請以各店家官方公告為準。本站與各品牌、PTT、新聞媒體皆無關聯。</p>
<p class="fl"><a href="{rel or './'}">{T("最新一期", "Latest")}</a><a href="{rel}calendar/">{T("月曆總覽", "Calendar")}</a><a href="{rel}feed.xml">{T("RSS 訂閱", "RSS")}</a><a href="#" id="resetOpen" hidden>重設開啟方式</a></p>
</div></footer>
<script src="{rel}app.js?v={V}"></script>
</body></html>"""


def pager(prev: str | None, nxt: str | None, rel: str, cur: str) -> str:
    p = (f'<a class="pg" href="{rel}{prev}/">‹ {T("前一期", "Previous")} <small>{md(prev)}</small></a>' if prev
         else f'<span class="pg off">‹ {T("前一期", "Previous")}</span>')
    n = (f'<a class="pg" href="{rel}{nxt}/">{T("下一期", "Next")} <small>{md(nxt)}</small> ›</a>' if nxt
         else f'<span class="pg off">{T("下一期", "Next")} ›</span>')
    return f'<nav class="pager">{p}<a class="cal-btn" href="{rel}calendar/#m{cur[:7]}">📅 {T("月曆總覽", "Calendar")}</a>{n}</nav>'


HL_RULES = [
    (r"滿\s*\$?\s*([\d,]+)\s*(?:元)?\s*折\s*\$?\s*([\d,]+)", lambda m: f"滿 ${m[1]} 折 ${m[2]}"),
    (r"買\s*(\d+)\s*送\s*(\d+)", lambda m: f"買 {m[1]} 送 {m[2]}"),
    (r"(\d+)\s*個月\s*(\d+(?:\.\d)?)\s*折", lambda m: f"{m[1]} 個月 {m[2]} 折"),
    (r"最高\s*(\d+(?:\.\d+)?)\s*%", lambda m: f"最高 {m[1]}%"),
    (r"\$\s*([\d,]+)\s*(?:元)?\s*券", lambda m: f"${m[1]} 券"),
    (r"(\d+(?:\.\d+)?)\s*%\s*(?:回饋|蝦幣|LINE POINTS)", lambda m: f"回饋 {m[1]}%"),
    (r"(?<![\d.])(\d(?:\.\d)?)\s*折", lambda m: f"{m[1]} 折"),
    (r"第二(?:件|杯)\s*(半價|\d+元)", lambda m: f"第二件{m[1]}"),
    (r"半價", lambda m: "半價"),
    (r"免費|0元|\$0\b", lambda m: "免費"),
]


def headline(it: dict) -> str:
    """標題右邊的大字重點：有價格優先顯示價格（含原價），否則抓「買1送1」「最高7%」等。"""
    def match(rules):
        for pat, fmt in rules:
            m = re.search(pat, it["title"])
            if m:
                return fmt(m)
        return ""
    strong = match(HL_RULES[:5])          # 滿折、買送、N個月折、最高%、$券
    if strong:
        return strong
    if it.get("price"):
        return it["price"] + (f"（原價 {it['orig']}）" if it.get("orig") else "")
    return match(HL_RULES[5:])


def _links(it: dict) -> str:
    links = []
    if it.get("link"):
        lab = T("原連結", "Source") if it.get("ptt") else (T("官網優惠券頁", "Official") if it.get("official") else T("活動新聞", "News"))
        links.append(f'<a href="{e(it["link"])}" target="_blank" rel="noopener nofollow">{lab} ↗</a>')
    if it.get("ptt"):
        links.append(f'<a href="{e(it["ptt"])}" target="_blank" rel="noopener">PTT {e(it.get("board", ""))} ↗</a>')
    if not links:
        links.append(f'<span class="nolink">{T("現場／App 活動，未提供網址。", "In-store / in-app offer, no link.")}</span>')
    return "".join(links)


def card(it: dict, big: bool = False, row: bool = False) -> str:
    notes = [n for n in it.get("notes", []) if not n.startswith("來源：")]
    if it.get("ai_reason"):
        notes = ["🤖 " + it["ai_reason"]] + notes
    desc = f'<p class="desc">{e(notes[0])}</p>' if notes else ""
    more = "".join(f'<p class="more">{e(n)}</p>' for n in notes[1:])
    if it.get("rows"):  # 官方優惠代碼：一列一張券（代碼｜內容｜價格），點代碼就複製
        def _li(c):
            return (
            f'<li><button class="code cpc notranslate" data-code="{e(c["code"])}" title="複製 {e(c["code"])}"><b>{e(c["code"])}</b><span>複製</span></button>'
            f'<span class="cpn">{e(c["name"])}</span>'
            f'<span class="cpp notranslate">{("$" + e(str(c["price"]))) if c.get("price") else ""}{("<s>$" + e(str(c["orig"])) + "</s>") if c.get("orig") else ""}</span></li>')
        rows = it["rows"]
        head, rest = rows[:8], rows[8:]
        lis = "".join(_li(c) for c in head)
        if rest:  # 太多組時先顯示 8 組，其餘收合
            lis += (f'<li class="cpmore"><details><summary>再看 {len(rest)} 組 ▾</summary>'
                    f'<ul class="cplist">{"".join(_li(c) for c in rest)}</ul></details></li>')
        codes = ""
        desc, more = f'<ul class="cplist">{lis}</ul>', ""
    else:
        codes = "".join(f'<span class="codebox"><code>{e(c)}</code><button class="code notranslate" data-code="{e(c)}" data-en="Copy">複製</button></span>'
                        for c in it.get("codes", []))
    hl = headline(it)
    heat = f'<span class="heat">🔥 {it["push"] if it["push"] < 100 else "爆"}</span>' if it.get("push", 0) >= 10 else ""
    src = "ptt" if it.get("ptt") else "news"
    search = e((it["title"] + " " + it["store"] + " " + " ".join(notes)).lower())
    cls = "card" + (" big" if big else "") + (" row" if row else "")
    copyall = ""
    if len(it.get("codes") or []) > 1:  # 多組優惠碼：一鍵全部複製（只複製代碼）
        copyall = f'<button class="code copyall notranslate" data-code="{e(chr(10).join(it["codes"]))}" data-en="Copy all codes">📋 複製全部優惠碼</button>'

    return f"""<article class="{cls}" data-valid="{e(it['valid'])}" data-src="{src}" data-q="{search}">
<div class="ic">{it['icon']}</div>
<div class="bd">
<div class="meta"><b class="store">{e(it['store'])}</b><span class="valid">{e(it['valid'])}</span><span class="ended">{T("已結束", "Ended")}</span>{heat}</div>
<div class="hd"><h3>{e(it['title'])}</h3>{f'<span class="hl">{e(hl)}</span>' if hl else ''}</div>
{desc}{more}{f'<div class="codes">{codes}</div>' if codes else ''}
<p class="links">{copyall}{_links(it)}<time>{e(it['posted'])}</time></p>
</div></article>"""


def daily_box() -> str:
    p = ROOT / "daily_tasks.json"
    if not p.exists():
        return ""
    rows = []
    for d in json.loads(p.read_text(encoding="utf-8")):
        link = (f'<a href="{e(d["link"])}" target="_blank" rel="noopener nofollow">前往 ↗</a>'
                if d.get("link") else '<span class="nolink">App 內</span>')
        rows.append(f'<li><span class="di">{d["icon"]}</span><b>{e(d["store"])}</b> {e(d["title"])}'
                    f'<small>{e(d["how"])}</small>{link}</li>')
    return f'<div class="daily"><h3>📌 {T("每日固定好康", "Daily Freebies")}<small>{T("每天都能做，別忘了", "Do these every day")}</small></h3><ul>{"".join(rows)}</ul></div>'


def _cp_name(c: dict) -> str:
    """券名太籠統（例如只寫「優惠券」）時改用內容說明，並拿掉重複的價格字樣。"""
    name = (c.get("name") or "").strip()
    if (not name or name in ("優惠券", "優惠", "折價券")) and c.get("intro"):
        name = c["intro"]
    name = re.sub(r"\s*\$\s*\d+\s*(起)?\s*(\(|（)?原價\s*\$?\d+(\)|）)?", "", name)
    name = name.replace(f"${c.get('price')}", "").strip(" -－")
    return name or c.get("name") or ""


BRAND_ORDER = ["肯德基", "必勝客", "漢堡王", "麥當勞", "達美樂"]


def official_coupon_cards(day: dt.date) -> list[dict]:
    """docs/topics/coupons-*.json（kfc.py、official_coupons.py 每天抓的官網優惠代碼）→ 每個品牌一張卡片。
    只放在抓取當天（含前一天）的那期，舊期數不會被新代碼覆蓋。"""
    cards = []
    for p in (DOCS / "topics").glob("coupons-*.json"):
        k = json.loads(p.read_text(encoding="utf-8"))
        upd = dt.date.fromisoformat(k["updated"][:10])
        cs = k.get("coupons") or []
        if not (0 <= (upd - day).days <= 1) or not cs:
            continue
        lines = [f"{c['code']} {c['name']}" + (f" ${c['price']}" if c.get("price") and f"${c['price']}" not in c["name"] else "")
                 + (f"（原價${c['orig']}）" if c.get("orig") else "") for c in cs]
        cards.append({"title": f"{k['brand']}官方優惠代碼（{len(cs)} 組）", "store": k["brand"], "category": "coupons",
                      "tag": "官方", "icon": k.get("icon", "🎟️"), "valid": k.get("valid") or "效期以官網為準",
                      "price": None, "orig": None, "notes": ["；".join(lines)], "codes": [c["code"] for c in cs],
                      "rows": [{"code": c["code"], "name": _cp_name(c),
                                "price": c.get("price"), "orig": c.get("orig")} for c in cs],
                      "link": k.get("url"), "ptt": None, "push": 0, "board": "", "posted": "官網", "official": True})
    order = {b: n for n, b in enumerate(BRAND_ORDER)}
    return sorted(cards, key=lambda c: order.get(c["store"], 99))


def edition_page(ed: dict, prev: str | None, nxt: str | None, rel: str, topics: list | None = None) -> str:
    d = dt.date.fromisoformat(ed["date"])
    secs = dict(ed["sections"])
    oc = official_coupon_cards(d)
    if oc:  # 各品牌官網優惠代碼放在優惠券區最上面
        secs["coupons"] = oc + [i for i in secs.get("coupons", []) if not i.get("official")]
    ai = bool(ed.get("ai_picks"))
    if ai:  # AI 從全部好康挑出的精選取代「推文數」精選
        secs["picks"] = ed["ai_picks"]
    tabs = "".join(
        f'<a class="tab t-{k}" href="#{k}">{ic} {T(TAB_NAMES[k], EN[k][0])}<b class="notranslate">{len(secs.get(k, []))}</b></a>'
        for k, ic, _, _ in SECTIONS)
    body = []
    for n, (k, ic, name, sub) in enumerate(SECTIONS, 1):
        items = secs.get(k, [])
        cards = "".join(card(i, big=(k == "picks" and j == 0), row=(k == "coupons")) for j, i in enumerate(items)) \
            or '<p class="empty">這一區今天沒有新情報，明天再來看看 🐷</p>'
        if k == "draws":
            cards = daily_box() + cards
        body.append(f"""<section id="{k}" class="sec s-{k}">
<h2><span class="no">{n:02d}</span><span class="t">{ic} {T(name, EN[k][1])}</span><small>{T("🤖 AI 從今天 " + str(ed.get("count", "")) + " 則好康挑出最划算的", "AI-picked best value of the day") if (k == "picks" and ai) else T(sub, EN[k][2])}</small><em>{len(items)} {T("則", "items")}</em></h2>
<div class="grid{' list' if k == 'coupons' else ''}">{cards}</div></section>""")
    title = f"{d.month}/{d.day} 好康懶人包"
    desc = "、".join(i["title"] for i in secs.get("picks", [])[:4])
    return head(f"{title}｜{SITE_NAME}", rel, desc) + pager(prev, nxt, rel, ed["date"]) + f"""
<section class="hero">
<div class="tear"><div class="ty">{d.year} ／ 星期{WEEK[d.weekday()]}</div><div class="td">{d.month}.{d.day:02d}</div></div>
<div class="ht">
<p class="kicker">DAILY DEALS ／ 每日省錢情報</p>
<h1>{T("好康懶人包", "Deals Digest")}</h1>
<p class="line"><span class="issue">{d.month}/{d.day} 刊</span>資料區間 {e(ed['start'])} ～ {e(ed['end'])}</p>
<p class="stat">掃描 PTT {ed['scanned']} 篇 · 本期收錄 <b>{ed['count']}</b> 則（PTT {ed.get('ptt_count', ed['count'])}・賣場 {ed.get('news_count', 0)}）</p>
</div>{PIG}
</section>
{topics_strip(topics or [], rel)}
<div class="tabs-wrap"><nav class="tabs">{tabs}</nav>
<div class="tools"><input id="q" type="search" placeholder="🔍 搜尋店家或商品…" data-en-ph="🔍 Search stores or items…">
<label><input type="checkbox" id="hideEnded"> {T("隱藏已結束", "Hide ended")}</label></div></div>
{''.join(body)}
""" + pager(prev, nxt, rel, ed["date"]) + foot(rel)


def calendar_page(eds: list[dict]) -> str:
    rel = "../"
    have = {ed["date"]: ed for ed in eds}
    months = sorted({d[:7] for d in have}, reverse=True)
    out = []
    for ym in months:
        y, m = map(int, ym.split("-"))
        cells = "".join(f'<div class="wd">{w}</div>' for w in WEEK)
        for wk in calendar.Calendar().monthdayscalendar(y, m):
            for day in wk:
                key = f"{y:04d}-{m:02d}-{day:02d}"
                if not day:
                    cells += '<div class="day blank"></div>'
                elif key in have:
                    ed = have[key]
                    top = ed["sections"].get("picks", [])
                    hint = e(top[0]["title"][:18]) if top else ""
                    cells += (f'<a class="day on" href="{rel}{key}/"><b>{day}</b>'
                              f'<span class="cnt">{ed["count"]} 則</span><span class="hint">{hint}</span></a>')
                else:
                    cells += f'<div class="day"><b>{day}</b></div>'
        total = sum(have[k]["count"] for k in have if k.startswith(ym))
        out.append(f'<section class="month" id="m{ym}"><h2>{y} 年 {m} 月<small>{total} 則好康</small></h2>'
                   f'<div class="cal">{cells}</div></section>')
    return head(f"月曆總覽｜{SITE_NAME}", rel) + """
<section class="hero small"><div class="ht"><p class="kicker">ARCHIVE ／ 歷史期數</p><h1>月曆總覽</h1>
<p class="line">點日期看當天的好康懶人包</p></div>""" + PIG + "</section>" + \
        ("".join(out) or '<p class="empty">還沒有任何一期。</p>') + foot(rel)


# ---------------------------------------------------------------- 熱門專題
TOPICS = DOCS / "topics"


def load_topics() -> list[dict]:
    out = []
    for p in sorted(TOPICS.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        items = list(d.get("items", {}).values())
        d["list"] = items
        d["live_n"] = sum(1 for i in items if i.get("live", True))
        if items:
            out.append(d)
    return sorted(out, key=lambda d: -d["live_n"])


def money(v) -> str:
    return f"${v:,}" if v is not None else ""


def topics_strip(topics: list[dict], rel: str) -> str:
    if not topics:
        return ""
    cards = []
    for tp in topics:
        top = sorted([i for i in tp["list"] if i.get("live", True) and i.get("img")],
                     key=lambda i: -(i.get("pct") or 0))[:3]
        thumbs = "".join(f'<img src="{e(i["img"])}" alt="" loading="lazy">' for i in top)
        cards.append(f"""<a class="topic" href="{rel}topics/{tp['slug']}/">
<div class="th">{thumbs}</div><div class="tt"><b>{e(tp['title'])}</b>
<span>{tp['live_n']} 項特價中{('・最高省 ' + str(mx) + '%') if (mx := max((i.get('pct') or 0) for i in tp['list'])) else ''}</span></div></a>""")
    return f'<section class="hot"><h2 class="hot-h">🔥 {T("熱門專題", "Hot Topics")}</h2><div class="topics">{"".join(cards)}</div></section>'


def pcard(i: dict) -> str:
    end = (i.get("end") or "")[:10]
    endtxt = f"{int(end[5:7])}/{int(end[8:10])} 止" if end else ""
    start = (i.get("start") or "")[:10]
    img = (f'<img src="{e(i["img"])}" alt="{e(i["name"])}" loading="lazy" referrerpolicy="no-referrer">'
           if i.get("img") else '<div class="noimg">🛒</div>')
    base = f'<s>{money(i.get("base"))}</s>' if i.get("base") else ""
    save = f'<span class="save">省 {money(i.get("save"))}（{i.get("pct")}%）</span>' if i.get("save") else ""
    lim = f'<span class="lim">每卡限 {i["limit"]}</span>' if i.get("limit") else ""
    q = e((i["name"] + " " + i["code"]).lower())
    grp = e("|".join(i.get("groups") or []))
    code = f'<small>#{e(i["code"])}</small>' if str(i.get("code", "")).isdigit() else ""
    intro = f'<span class="pin">{e(i["intro"])}</span>' if i.get("intro") else ""
    return f"""<a class="pc{'' if i.get('live', True) else ' gone'}" href="{e(i['url'])}" target="_blank" rel="noopener nofollow"
 data-q="{q}" data-grp="{grp}" data-start="{start}" data-end="{end}" data-price="{i['price']}" data-pct="{i.get('pct') or 0}" data-save="{i.get('save') or 0}">
<div class="pi">{img}{f'<span class="badge">-{i["pct"]}%</span>' if i.get('pct') else ''}</div>
<div class="pb"><div class="pn">{e(i['name'])}{code}</div>{intro}
<div class="pp"><b>{money(i['price'])}</b>{base}</div>
<div class="pm">{save}{lim}<span class="pe">{endtxt}</span></div></div></a>"""


def topic_page(tp: dict, all_topics: list[dict]) -> str:
    rel = "../../"
    items = sorted(tp["list"], key=lambda i: (not i.get("live", True), -(i.get("pct") or 0)))
    starts = sorted({(i.get("start") or "")[:10] for i in items if i.get("start")})
    def lab(s):
        d = dt.date.fromisoformat(s)
        return f"{d.month}/{d.day}（{WEEK[d.weekday()]}）起"
    groups = list(dict.fromkeys(g for i in items for g in (i.get("groups") or [])))
    if groups:
        day_tabs = "".join(
            f'<button class="dt" data-grp="{e(g)}">{e(g)}<b class="notranslate">{sum(1 for i in items if g in (i.get("groups") or []))}</b></button>'
            for g in groups)
    else:
        day_tabs = "".join(
            f'<button class="dt" data-day="{s}">{lab(s)}<b class="notranslate">{sum(1 for i in items if (i.get("start") or "")[:10] == s)}</b></button>'
            for s in starts)
    src = tp.get("source", "好市多官網")
    upd = (tp.get("updated") or "")[:16].replace("T", " ")
    others = "".join(f'<a href="{rel}topics/{o["slug"]}/">{e(o["title"])}</a>'
                     for o in all_topics if o["slug"] != tp["slug"])
    return head(f"{tp['title']}｜{SITE_NAME}", rel, tp.get("desc", "")) + f"""
<nav class="pager"><a class="pg" href="{rel}">‹ {T("回今日好康", "Back to today")}</a><a class="cal-btn" href="{rel}calendar/">📅 月曆總覽</a><span class="pg off"></span></nav>
<section class="hero small"><div class="ht"><p class="kicker">HOT TOPIC ／ 熱門專題</p><h1>{e(tp['title'])}</h1>
<p class="line"><span class="issue">{tp['live_n']} 項特價中</span>最後更新 {e(upd)}・資料來源：{e(src)}</p>
<p class="stat">{e(tp.get('desc', ''))}</p></div>{PIG}</section>
<div class="tabs-wrap topic-tools">
<div class="dtabs"><button class="dt on" data-day="">{T("全部", "All")}<b class="notranslate">{len(items)}</b></button>{day_tabs}</div>
<div class="tools"><input id="pq" type="search" placeholder="{e(tp.get('ph') or '🔍 搜尋品名或商品編號，例如：衛生紙、152535')}" data-en-ph="🔍 Search">
<select id="sort"><option value="pct" data-en="Biggest discount">折扣最多</option><option value="save" data-en="Most saved">省最多錢</option><option value="low" data-en="Price: low to high">價格低→高</option><option value="high" data-en="Price: high to low">價格高→低</option></select>
<label><input type="checkbox" id="hideGone" checked> {T("隱藏已結束", "Hide ended")}</label></div></div>
<p class="note">{e(tp.get("note") or "價格為好市多官網標示，賣場價格與數量以現場為準。")}點商品會開啟官網頁面；手機上第一次點會問你要用 App 還是瀏覽器開啟。<span id="shown"></span></p>
<div class="pgrid" id="pgrid">{''.join(pcard(i) for i in items)}</div>
{f'<p class="others">其他專題：{others}</p>' if others else ''}
""" + foot(rel)


def rss(eds: list[dict]) -> str:
    items = []
    for ed in reversed(eds[-30:]):
        url = f"{SITE_URL}/{ed['date']}/" if SITE_URL else f"{ed['date']}/"
        titles = "、".join(i["title"] for i in ed["sections"].get("picks", [])[:5])
        items.append(f"<item><title>{e(md(ed['date']))} 好康懶人包（{ed['count']} 則）</title>"
                     f"<link>{e(url)}</link><guid>{e(url)}</guid>"
                     f"<description>{e(titles)}</description></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            f"<title>{e(SITE_NAME)}</title><link>{e(SITE_URL or '.')}</link>"
            f"<description>每日好康懶人包</description>{''.join(items)}</channel></rss>")


def write(path: pathlib.Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    eds = load_all()
    topics = load_topics()
    for tp in topics:
        write(DOCS / "topics" / tp["slug"] / "index.html", topic_page(tp, topics))
    dates = [ed["date"] for ed in eds]
    for old in DOCS.glob("20??-??-??.html"):  # 舊版平面網址
        old.unlink()
    for i, ed in enumerate(eds):
        prev = dates[i - 1] if i else None
        nxt = dates[i + 1] if i + 1 < len(dates) else None
        write(DOCS / ed["date"] / "index.html", edition_page(ed, prev, nxt, "../", topics))
    if eds:
        write(DOCS / "index.html", edition_page(eds[-1], dates[-2] if len(dates) > 1 else None, None, "", topics))
    else:
        write(DOCS / "index.html", head(SITE_NAME, "") +
              f'<section class="hero"><div class="ht"><h1>準備中</h1><p>第一期會在下次排程後出現。</p></div>{PIG}</section>' + foot(""))
    shutil.rmtree(DOCS / "calendar", ignore_errors=True)
    write(DOCS / "calendar" / "index.html", calendar_page(eds))
    (DOCS / "archive.html").unlink(missing_ok=True)
    import pages_tools
    import pages_travel
    pages_tools.build(write, DOCS, head, foot, T)
    pages_travel.build(write, DOCS, head, foot, T)
    write(DOCS / "feed.xml", rss(eds))
    write(DOCS / ".nojekyll", "")
    print(f"產生 {len(eds)} 期頁面、{len(topics)} 個專題")


if __name__ == "__main__":
    main()
