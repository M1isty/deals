"""旅行社／旅遊平台優惠：每天用 Google 新聞 RSS 搜尋各目的地近 14 天的旅行社方案，存到 tools_data/travel_deals.json。

旅遊攻略首頁顯示「旅行社最新優惠」，每篇攻略底下顯示該目的地的旅行社方案。
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import urllib.parse

import requests

import feeds
import sources_news

TZ = dt.timezone(dt.timedelta(hours=8))
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "tools_data" / "travel_deals.json"
GUIDES = ROOT / "tools_data" / "travel.json"
DAYS = 30
PER_DEST = 6

AGENCIES = [
    ("雄獅", r"雄獅"), ("可樂旅遊", r"可樂旅遊|康福"), ("東南旅遊", r"東南旅"), ("易遊網", r"易遊網|ezTravel"),
    ("五福旅遊", r"五福"), ("喜鴻假期", r"喜鴻"), ("山富旅遊", r"山富"), ("燦星旅遊", r"燦星"),
    ("KKday", r"KKday"), ("Klook", r"Klook|客路"), ("Trip.com", r"Trip\.com|攜程"), ("Agoda", r"Agoda"),
    ("旅展", r"旅展|ITF"),
]
AGENCY_Q = "雄獅 OR 可樂旅遊 OR 東南旅遊 OR 易遊網 OR 五福旅遊 OR 喜鴻 OR 山富 OR KKday OR Klook OR 旅展"
DEAL_Q = "優惠 OR 早鳥 OR 特價 OR 機加酒 OR 團費 OR 折扣 OR 限時"
PKG_RE = re.compile(r"機加酒|團費|跟團|旅行團|套裝行程|自由行.{0,4}(優惠|特價|早鳥)|早鳥")
DEAL_RE = re.compile(r"優惠|早鳥|特價|機加酒|團費|折|下殺|限時|免費|回饋|\$\d|\d+元|萬元|千元")

# 目的地：顯示名稱、搜尋字、標題比對用的關鍵字
DESTS = {
    "osaka": ("大阪", "大阪 OR 關西", r"大阪|關西|京阪"),
    "okinawa": ("沖繩", "沖繩", r"沖繩|那霸"),
    "kyoto": ("京都", "京都", r"京都"),
    "fukuoka": ("福岡", "福岡 OR 九州", r"福岡|九州|博多"),
    "tokyo": ("東京", "東京", r"東京|成田|羽田"),
    "hokkaido": ("北海道", "北海道 OR 札幌", r"北海道|札幌|函館|小樽|富良野"),
    "seoul": ("首爾", "首爾", r"首爾|仁川"),
    "cm": ("清邁", "清邁 OR 清萊", r"清邁|清萊|泰北"),
    "busan": ("釜山", "釜山", r"釜山"),
    "hk": ("香港", "香港", r"香港"),
    "bkk": ("曼谷", "曼谷 OR 泰國", r"曼谷|泰國|芭達雅"),
    "sg": ("新加坡", "新加坡", r"新加坡"),
    "dn": ("峴港", "峴港 OR 越南", r"峴港|越南|會安|富國島|芽莊"),
    "nagoya": ("名古屋", "名古屋", r"名古屋|中部|吉卜力公園"),
    "macau": ("澳門", "澳門", r"澳門"),
    "bali": ("峇里島", "峇里島 OR 巴里島", r"峇里島|巴里島|印尼"),
    "kl": ("吉隆坡", "吉隆坡 OR 馬來西亞", r"吉隆坡|馬來西亞|檳城|沙巴"),
    "phuket": ("普吉島", "普吉島", r"普吉|喀比|皮皮島"),
    "jeju": ("濟州島", "濟州", r"濟州"),
    "cebu": ("宿霧", "宿霧 OR 菲律賓", r"宿霧|菲律賓|長灘島|薄荷島"),
}

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (daily-deals-bot)"


def rss(q: str) -> str:
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": f"({q}) when:{DAYS}d", "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant"})


def get(url: str) -> str:
    import time
    for i in range(3):
        time.sleep(1.0 + 2 * i)
        r = S.get(url, timeout=20)
        if r.status_code == 200:
            return r.text
    r.raise_for_status()
    return r.text


def agency_of(title: str) -> str | None:
    for name, pat in AGENCIES:
        if re.search(pat, title, re.I):
            return name
    return None


def collect(fetch=get) -> dict:
    fetch = sources_news.breaker(fetch)
    now = dt.datetime.now(TZ)
    since = now - dt.timedelta(days=DAYS)
    feed_rows = []
    try:
        feed_rows = feeds.window(since, now + dt.timedelta(hours=1))
    except Exception as err:
        print(f"feeds: {err}", file=sys.stderr)
    by_dest, seen = {}, set()
    for key, (name, q, pat) in DESTS.items():
        rows = []
        for query in (f"({q}) ({AGENCY_Q})", f"({q}) (機加酒 OR 團費 OR 跟團 OR 早鳥 OR 旅行團)"):
            try:
                rows += sources_news.parse_rss(fetch(rss(query)))
            except Exception as err:
                print(f"{name}: {err}", file=sys.stderr)
        items = []
        for r in sorted(rows, key=lambda r: r["when"], reverse=True):
            t = r["title"]
            k = re.sub(r"\W", "", t)[:30]
            if k in seen or r["when"] < since or not DEAL_RE.search(t) or not re.search(pat, t):
                continue
            ag = agency_of(t) or ("跟團／機加酒" if PKG_RE.search(t) else None)
            if not ag:
                continue
            seen.add(k)
            items.append({"title": t, "link": r["link"], "agency": ag, "dest": name, "notes": [],
                          "date": r["when"].astimezone(TZ).strftime("%m/%d")})
            if len(items) >= PER_DEST:
                break
        # 媒體 RSS（不經 Google，每小時收集）也找一次
        for f in sorted(feed_rows, key=lambda r: r["when"], reverse=True):
            if len(items) >= PER_DEST:
                break
            t = f["title"]
            k = re.sub(r"\W", "", t)[:30]
            if k in seen or not DEAL_RE.search(t) or not re.search(pat, t):
                continue
            ag = agency_of(t) or ("跟團／機加酒" if PKG_RE.search(t) else None)
            if not ag:
                continue
            seen.add(k)
            items.append({"title": t, "link": f["link"], "agency": ag, "dest": name,
                          "notes": [sources_news.snippet(f["desc"])] if f.get("desc") else [],
                          "date": f["when"].astimezone(TZ).strftime("%m/%d")})
        sources_news.enrich(items, feed_rows)
        by_dest[key] = items
        print(f"{name}：{len(items)} 則", file=sys.stderr)
    return {"updated": now.isoformat(timespec="minutes"), "days": DAYS, "dests": by_dest}


def main():
    data = collect()
    if OUT.exists():
        old = json.loads(OUT.read_text(encoding="utf-8"))
        n_new = sum(len(v) for v in data["dests"].values())
        n_old = sum(len(v) for v in old.get("dests", {}).values())
        if n_new < n_old:  # 這次來源被限流或失敗：逐個目的地保留較多的那份
            for k, v in old.get("dests", {}).items():
                if len(v) > len(data["dests"].get(k, [])):
                    data["dests"][k] = v
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"旅行社優惠共 {sum(len(v) for v in data['dests'].values())} 則")


if __name__ == "__main__":
    main()
