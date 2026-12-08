"""各大賣場／通路活動：用 Google 新聞 RSS 搜尋各家近 24 小時的優惠新聞。"""
from __future__ import annotations

import datetime as dt
import email.utils
import os
import re
import sys
import time
import urllib.parse
import difflib
import xml.etree.ElementTree as ET

import feeds

# (顯示名稱, 搜尋關鍵字)
RETAILERS = [
    ("全聯", "全聯"), ("家樂福", "家樂福"), ("好市多", "好市多 OR Costco"), ("大潤發", "大潤發"),
    ("愛買", "愛買"), ("美廉社", "美廉社"), ("LOPIA", "LOPIA"), ("IKEA", "IKEA"),
    ("7-ELEVEN", "7-11 OR 統一超商"), ("全家", "全家便利商店"), ("萊爾富", "萊爾富"), ("OK超商", "OK超商"),
    ("momo", "momo購物"), ("PChome", "PChome"), ("蝦皮", "蝦皮"), ("酷澎", "酷澎 OR Coupang"),
    ("Yahoo", "Yahoo購物"), ("屈臣氏", "屈臣氏"), ("康是美", "康是美"), ("寶雅", "寶雅"),
    ("大創", "大創"), ("麥當勞", "麥當勞"), ("肯德基", "肯德基"), ("星巴克", "星巴克"),
    ("必勝客", "必勝客"), ("達美樂", "達美樂"), ("摩斯", "摩斯漢堡"), ("漢堡王", "漢堡王"),
]
DEAL_WORDS = "優惠 OR 特價 OR 買一送一 OR 折扣 OR 限時 OR 免費"

# 主題搜尋：(顯示標籤, 搜尋字串, 預設分類)。標籤只在標題認不出店家時使用。
TOPIC_QUERIES = [
    # 🧧 優惠券／回饋
    ("LINE", "LINE POINTS 回饋 OR LINE禮物 優惠券 OR LINE購物 回饋", "coupons"),
    ("行動支付", "街口 回饋 OR 全支付 回饋 OR 悠遊付 回饋 OR 台灣Pay 優惠 OR LINE Pay 優惠 OR 全盈支付 回饋", "coupons"),
    ("信用卡", "信用卡 回饋 活動 OR 刷卡 回饋 加碼 OR 登錄 回饋", "coupons"),
    ("優惠碼", "優惠碼 OR 折扣碼 OR 折價券 免費領", "coupons"),
    ("旅遊", "KKday 優惠 OR Klook 優惠 OR Trip.com 優惠 OR Agoda 優惠 OR 機票 特價 OR 訂房 優惠", "coupons"),
    ("外送", "foodpanda 優惠 OR Uber Eats 優惠 OR 外送 優惠碼", "coupons"),
    ("會員日", "會員日 優惠 OR 會員日 回饋 OR 會員日 折扣", "coupons"),
    ("訂閱", "Google One 優惠 OR YouTube Premium 優惠 OR Netflix 優惠 OR Spotify 優惠 OR ChatGPT 優惠 OR Claude 優惠", "coupons"),
    ("電影", "電影 優惠 OR 影城 優惠 OR 電影票 特價", "coupons"),
    # 🛍️ 限時特價
    ("手搖飲", "手搖飲 買一送一 OR 飲料 買一送一 OR 第二杯半價", "sales"),
    ("咖啡", "咖啡 買一送一 OR 咖啡 優惠 OR 拿鐵 買一送一", "sales"),
    ("速食", "速食 優惠 OR 炸雞 買一送一 OR 披薩 優惠", "sales"),
    ("餐廳", "吃到飽 優惠 OR 餐廳 優惠 OR 火鍋 優惠", "sales"),
    ("網購", "網購 下殺 OR 限時 下殺 OR 雙12 優惠 OR 黑五 優惠", "sales"),
    # 🎟️ 抽獎
    ("抽獎", "抽獎 活動 OR 登錄 抽 OR 天天抽 OR 幸運轉盤", "draws"),
    ("問卷", "填問卷 送 OR 問卷 抽", "draws"),
]
DEAL_RE = re.compile(r"優惠|特價|折|買.{0,2}送|免費|限時|券|回饋|下殺|半價|週年慶|黑五|福袋|抽|搶|好康|\$\d|\d+元")
PER_STORE = int(os.environ.get("NEWS_PER_STORE", "3"))
PER_TOPIC = int(os.environ.get("NEWS_PER_TOPIC", "4"))


def rss_url(q: str) -> str:
    query = f"({q}) ({DEAL_WORDS}) when:1d"
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant"})


def parse_rss(xml_text: str) -> list[dict]:
    out = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3].strip()
        try:
            when = email.utils.parsedate_to_datetime(it.findtext("pubDate") or "")
        except (TypeError, ValueError):
            continue
        out.append({"title": title, "link": (it.findtext("link") or "").strip(),
                    "source": source, "when": when})
    return out


def _item(r: dict, name: str, cat: str, helpers) -> dict:
    t = r["title"]
    pm = helpers.PRICE_RE.search(t)
    rm = helpers.RANGE_RE.search(t)
    return {
        "title": t, "tag": "新聞", "category": cat, "store": name,
        "icon": helpers.find_icon(t, cat),
        "price": "$" + (pm.group(1) or pm.group(2)).replace(",", "") if pm else None,
        "valid": f"{rm.group(1)}–{rm.group(2)}" if rm else "效期未標示",
        "notes": [],
        "codes": [], "link": r["link"], "ptt": None, "push": 0, "board": "",
        "posted": r["when"].astimezone(helpers.TZ).strftime("%m/%d %H:%M"),
    }


def snippet(desc: str, limit: int = 80) -> str:
    """取摘要前一兩句，約 80 字內。"""
    desc = (desc or "").strip()
    if len(desc) <= limit:
        return desc
    cut = max(desc.rfind(p, 0, limit) for p in "。！？；")
    return desc[: cut + 1] if cut >= 20 else desc[:limit] + "…"


def _norm(t: str) -> str:
    return re.sub(r"\W", "", t or "")


CODE_RE = re.compile(r"(?:優惠碼|折扣碼|序號|代碼|折扣代碼|promo code)\s*[:：「【]?\s*([A-Za-z0-9]{4,20})", re.I)


def enrich(items: list[dict], feed_rows: list[dict]) -> int:
    """用媒體 RSS 幫新聞卡片補上說明，並把連結換成原文網址。"""
    n = 0
    normed = [(_norm(f["title"]), f) for f in feed_rows]
    for it in items:
        if it.get("notes"):
            continue
        t = _norm(it["title"])
        best, score = None, 0.0
        for ft, f in normed:
            if t[:14] and (t[:14] == ft[:14]):
                best, score = f, 1.0
                break
            r = difflib.SequenceMatcher(None, t, ft).quick_ratio()
            if r > 0.8:
                r = difflib.SequenceMatcher(None, t, ft).ratio()
                if r > score:
                    best, score = f, r
        if best and score >= 0.75 and best.get("desc"):
            it["notes"] = [snippet(best["desc"])]
            it["link"] = best["link"]
            if not it.get("codes"):  # 說明裡有寫優惠碼就抓出來，卡片才有「複製」按鈕
                it["codes"] = sorted(set(CODE_RE.findall(best["desc"])))[:4]
            n += 1
    return n


def classify(t: str, helpers, hint: str | None = None) -> str:
    if re.search(helpers.DRAW_RE, t):
        return "draws"
    if re.search(helpers.COUPON_RE, t):
        return "coupons"
    return hint or "sales"


def breaker(fetch, limit: int = 3):
    """Google 新聞擋住 GitHub 主機時，每個查詢都會重試到逾時，整體會拖上一小時。
    連續失敗 limit 次就直接放棄剩下的查詢（保留前一期資料／只用 PTT）。"""
    state = {"fail": 0}

    def wrapped(url: str) -> str:
        if state["fail"] >= limit:
            raise RuntimeError("Google 新聞暫時無法連線，略過")
        try:
            txt = fetch(url)
            state["fail"] = 0
            return txt
        except Exception:
            state["fail"] += 1
            raise
    return wrapped


def collect(get, start: dt.datetime, end: dt.datetime, helpers) -> list[dict]:
    """get: 抓網頁的函式；helpers: scraper 模組（共用分類、價格、圖示規則）。"""
    get = breaker(get)
    items, seen = [], set()
    for name, q in RETAILERS:
        try:
            time.sleep(1.0)
            rows = parse_rss(get(rss_url(q)))
        except Exception as err:  # 單一通路失敗不影響其他
            print(f"news {name}: {err}", file=sys.stderr)
            continue
        n = 0
        for r in sorted(rows, key=lambda r: r["when"], reverse=True):
            key = re.sub(r"\W", "", r["title"])[:30]
            if key in seen or not (start <= r["when"] < end) or not DEAL_RE.search(r["title"]):
                continue
            if not re.search(helpers.store_pattern(name), r["title"], re.I):
                continue  # 標題沒提到這家，多半不相關
            seen.add(key)
            items.append(_item(r, name, classify(r["title"], helpers), helpers))
            n += 1
            if n >= PER_STORE:
                break

    # 主題搜尋（行動支付、信用卡、旅遊、抽獎…）
    for label, q, hint in TOPIC_QUERIES:
        try:
            time.sleep(1.0)
            rows = parse_rss(get(rss_url(q)))
        except Exception as err:
            print(f"news {label}: {err}", file=sys.stderr)
            continue
        n = 0
        for r in sorted(rows, key=lambda r: r["when"], reverse=True):
            key = re.sub(r"\W", "", r["title"])[:30]
            if key in seen or not (start <= r["when"] < end) or not DEAL_RE.search(r["title"]):
                continue
            seen.add(key)
            store = helpers.find_store(r["title"], None)
            items.append(_item(r, label if store == "其他" else store, classify(r["title"], helpers, hint), helpers))
            n += 1
            if n >= PER_TOPIC:
                break

    # 媒體 RSS：補說明＋收錄更多優惠新聞
    try:
        feed_rows = feeds.window(start, end)
    except Exception as err:
        print(f"feeds: {err}", file=sys.stderr)
        feed_rows = []
    matched = enrich(items, feed_rows)
    added = 0
    for f in sorted(feed_rows, key=lambda r: r["when"], reverse=True):
        key = re.sub(r"\W", "", f["title"])[:30]
        if key in seen or not DEAL_RE.search(f["title"]):
            continue
        store = helpers.find_store(f["title"], None)
        if store == "其他":
            continue  # 認不出店家的多半不是優惠情報
        seen.add(key)
        it = _item({"title": f["title"], "link": f["link"], "source": f["source"], "when": f["when"]},
                   store, classify(f["title"], helpers), helpers)
        it["notes"] = [snippet(f["desc"])] if f.get("desc") else []
        items.append(it)
        added += 1
    print(f"媒體 RSS：{len(feed_rows)} 則，補說明 {matched} 則，新增 {added} 則", file=sys.stderr)
    return items
