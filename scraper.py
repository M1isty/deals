"""每日好康懶人包 — 抓取 PTT 省錢版 (Lifeismoney) 過去 24 小時的情報，整理成 JSON。

用法：
    python scraper.py              # 自動判斷期別（台北時間 17:00 後 = 今天，之前 = 昨天）
    python scraper.py 2026-11-27   # 指定期別
涵蓋區間：前一天 17:00 ~ 當天 17:00（台北時間）。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import sys
import time

import requests

import sources_news
from bs4 import BeautifulSoup

TZ = dt.timezone(dt.timedelta(hours=8))
BASE = "https://www.ptt.cc"
BOARDS = [b.strip() for b in os.environ.get("PTT_BOARDS", "Lifeismoney,e-coupon,CVS,MobilePay,creditcard,fastfood").split(",") if b.strip()]
ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "docs" / "data"
MAX_PAGES = 40          # 最多往回翻幾頁列表
DELAY = 0.4             # 每次請求間隔（秒），對 PTT 客氣一點
PICKS_N = 8             # 今日超值精選數量

KEEP_TAGS = {"情報", "分享", "好康", "優惠", "限時", "抽獎", "免費"}

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (daily-deals-bot; +https://github.com/)"
S.cookies.set("over18", "1", domain=".ptt.cc")


def get(url: str, tries: int = 3) -> str:
    for i in range(tries):
        try:
            r = S.get(url, timeout=20)
            if r.status_code == 200:
                time.sleep(DELAY)
                return r.text
            if r.status_code == 404:
                return ""
        except requests.RequestException:
            pass
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"抓取失敗：{url}")


# ---------------------------------------------------------------- 列表頁
def parse_push(txt: str) -> int:
    txt = (txt or "").strip()
    if txt == "爆":
        return 100
    if txt.startswith("X"):
        return -10 if txt == "XX" else -int(txt[1:] or 0)
    return int(txt) if txt.isdigit() else 0


def list_posts(board: str, start: dt.datetime, end: dt.datetime) -> list[dict]:
    url = f"{BASE}/bbs/{board}/index.html"
    seen, posts = set(), []
    for _ in range(MAX_PAGES):
        try:
            page = get(url)
        except RuntimeError as err:
            print(err, file=sys.stderr)
            break
        if not page:
            break  # 看板不存在
        soup = BeautifulSoup(page, "html.parser")
        oldest = None
        for row in soup.select("div.r-ent"):
            if row.find_previous_sibling("div", class_="r-list-sep"):
                continue  # 置底公告
            a = row.select_one("div.title a")
            if not a:
                continue  # 已刪除
            href = a["href"]
            m = re.search(r"M\.(\d+)\.A", href)
            if not m or href in seen:
                continue
            ts = int(m.group(1))
            oldest = ts if oldest is None else min(oldest, ts)
            if start.timestamp() <= ts < end.timestamp():
                seen.add(href)
                nrec = row.select_one("div.nrec")
                posts.append({
                    "title_raw": a.get_text(strip=True),
                    "url": BASE + href,
                    "ts": ts,
                    "push": parse_push(nrec.get_text() if nrec else ""),
                    "board": board,
                })
        if oldest is not None and oldest < start.timestamp():
            break
        prev = soup.find("a", string=re.compile("上頁"))
        if not prev or not prev.get("href"):
            break
        url = BASE + prev["href"]
    return posts


# ---------------------------------------------------------------- 文章頁
STORES = [
    ("LINE 逛逛", r"LINE ?逛逛|逛逛"), ("LINE 旅遊", r"LINE ?旅遊"), ("LINE 購物", r"LINE ?購物"),
    ("LINE Pay", r"LINE ?Pay"), ("LINE 禮物", r"LINE ?禮物"), ("foodomo", r"foodomo"),
    ("Google One", r"Google ?One|Google AI"), ("Claude", r"Claude"), ("ChatGPT", r"ChatGPT|OpenAI"),
    ("Netflix", r"netflix"), ("Spotify", r"spotify"), ("YouTube Premium", r"YouTube ?Premium"),
    ("玉山 Wallet", r"玉山 ?Wallet"), ("玉山銀行", r"玉山"), ("國泰世華", r"國泰"), ("中國信託", r"中信|中國信託"),
    ("台新", r"台新"), ("富邦", r"富邦"), ("永豐", r"永豐"), ("聯邦", r"聯邦銀行|聯邦"),
    ("21世紀", r"21世紀|21 ?Plus|PRO 21"), ("福勝亭", r"福勝亭"), ("先喝道", r"先喝道"),
    ("7-ELEVEN", r"7-?11|7-?ELEVEN|統一超商|小七"), ("全家", r"全家"), ("萊爾富", r"萊爾富"),
    ("OK超商", r"OK超商|OKmart"), ("酷澎", r"酷澎|coupang"), ("蝦皮", r"蝦皮|shopee"),
    ("momo", r"momo"), ("PChome", r"pchome"), ("Yahoo", r"yahoo|奇摩"), ("家樂福", r"家樂福"),
    ("全聯", r"全聯"), ("好市多", r"好市多|costco"), ("麥當勞", r"麥當勞|麥麥"),
    ("肯德基", r"肯德基|KFC"), ("摩斯", r"摩斯|MOS"), ("漢堡王", r"漢堡王"), ("頂呱呱", r"頂呱呱"),
    ("必勝客", r"必勝客"), ("達美樂", r"達美樂"), ("星巴克", r"星巴克|starbucks"),
    ("路易莎", r"路易莎"), ("85度C", r"85度C|85°C"), ("cama", r"cama"),
    ("foodpanda", r"foodpanda|熊貓"), ("Uber Eats", r"uber ?eats"), ("LINE", r"LINE"),
    ("全支付", r"全支付"), ("悠遊付", r"悠遊付"), ("台灣Pay", r"台灣Pay"),
    ("KKday", r"kkday"), ("Klook", r"klook"), ("Trip.com", r"\btrip(\.com)?\b|攜程"),
    ("康是美", r"康是美"), ("屈臣氏", r"屈臣氏"), ("寶雅", r"寶雅"), ("IKEA", r"ikea"),
    ("大創", r"大創|daiso"), ("LOPIA", r"lopia"), ("迪卡儂", r"迪卡儂"),
    ("大潤發", r"大潤發"), ("街口", r"街口"), ("全盈支付", r"全盈"), ("Agoda", r"agoda"), ("威秀", r"威秀"), ("秀泰", r"秀泰"), ("國賓", r"國賓影城"),
    ("50嵐", r"50嵐"), ("清心", r"清心福全"), ("可不可", r"可不可"), ("迷客夏", r"迷客夏"), ("CoCo", r"CoCo都可"),
    ("拿坡里", r"拿坡里"), ("丹丹", r"丹丹"), ("愛買", r"愛買"), ("美廉社", r"美廉社"),
]
DOMAINS = {
    "coupa.ng": "酷澎", "coupang.com": "酷澎", "shopee": "蝦皮", "momoshop": "momo",
    "pchome": "PChome", "yahoo": "Yahoo", "line.me": "LINE", "kkday": "KKday",
    "klook": "Klook", "trip.com": "Trip.com", "foodpanda": "foodpanda", "7-11.com": "7-ELEVEN",
    "family.com.tw": "全家", "costco": "好市多",
}
ICONS = [
    (r"咖啡|拿鐵|美式|星巴克|路易莎|cama", "☕"), (r"飲料|茶|奶茶|手搖|珍奶", "🧋"),
    (r"漢堡|炸雞|薯條|麥當勞|肯德基|頂呱呱|摩斯|漢堡王", "🍔"), (r"披薩|pizza|必勝客|達美樂", "🍕"),
    (r"和牛|牛排|燒肉|火鍋|吃到飽", "🥩"), (r"甜點|蛋糕|冰淇淋|霜淇淋", "🍰"),
    (r"機票|飯店|住宿|旅遊|旅行|kkday|klook|trip", "✈️"), (r"電影|影城|威秀|秀泰", "🎬"),
    (r"手機|耳機|airpods|airtag|iphone|ipad|筆電|3C|switch|ps5", "📱"),
    (r"洗衣|衛生紙|清潔|洗碗|日用", "🧴"), (r"加油|中油|台塑", "⛽"),
    (r"信用卡|銀行|回饋|刷卡", "💳"), (r"LINE POINTS|點數|紅利", "🪙"),
]
DRAW_RE = r"抽獎|抽出|抽中|轉盤|刮刮樂|轉蛋|問卷|登錄抽|填.{0,6}送|搶先抽"
COUPON_RE = r"券|優惠碼|折扣碼|序號|回饋|現折|折價|點數|紅利|LINE ?POINTS|免運|首購|新戶|折抵|免費領|兌換"
PRICE_RE = re.compile(r"(?:NT\$|\$|＄)\s?([\d,]{1,7})|([\d,]{2,7})\s?元")
RANGE_RE = re.compile(
    r"(\d{1,2}/\d{1,2})\s*(?:[（(][一二三四五六日][)）])?\s*(?:\d{1,2}:\d{2})?\s*[-~～至到]\s*"
    r"(\d{1,2}/\d{1,2})")
ORIG_RE = re.compile(r"原價\s*(?:NT)?\$?\s*([\d,]{2,7})")
def extract_codes(title: str, body: str) -> list[str]:
    """抓優惠碼：「優惠碼：XXXX」、中文代碼【就愛烤雞】、肯德基／必勝客 5 位數優惠代號。"""
    out = list(dict.fromkeys(CODE_RE.findall(body)))
    zh = CODE_ZH_RE.findall(body)
    for line in re.split(r"[。\n]", body):  # 同一句明確寫「優惠碼／折扣碼／輸入」的【】『』才算代碼
        if re.search(r"優惠碼|折扣碼|兌換碼|輸入|輸碼|兩組碼|組碼", line):
            zh += re.findall(r"[【『]([^】』\s]{2,12})[】』]", line)
    for m in zh:
        if BAD_CODE_RE.search(m):  # 【新戶加碼10%】這種是標題，不是代碼
            continue
        if m not in out:
            out.append(m)
    if re.search(r"肯德基|KFC|必勝客|Pizza ?Hut", title + body[:300], re.I):
        for m in re.findall(r"(?<![\d$.,])(\d{5})(?![\d%元])", body):
            if m not in out and not m.startswith(("19", "20")):
                out.append(m)
    return out[:8]


BAD_CODE_RE = re.compile(r"[%％$＄]|加碼|回饋|活動|優惠|期間|方式|連結|限定|新戶|說明|注意")
CODE_ZH_RE = re.compile(r"(?:優惠碼|折扣碼|代碼|輸入|輸碼)\s*[:：]?\s*[「【『]([^」】』\s]{2,12})[」】』]")
CODE_RE = re.compile(r"(?:優惠碼|折扣碼|序號|代碼|折扣代碼|promo code)\s*[:：]?\s*([A-Za-z0-9]{4,20})", re.I)


def find_store(text: str, link: str | None) -> str:
    for name, pat in STORES:
        if re.search(pat, text, re.I):
            return name
    if link:
        for dom, name in DOMAINS.items():
            if dom in link:
                return name
    return "其他"


def store_pattern(name: str) -> str:
    for n, pat in STORES:
        if n == name:
            return pat
    return re.escape(name)


def find_icon(text: str, cat: str) -> str:
    for pat, ic in ICONS:
        if re.search(pat, text, re.I):
            return ic
    return {"draws": "🎟️", "coupons": "🧧"}.get(cat, "🛍️")


def parse_article(html_text: str) -> dict:
    soup = BeautifulSoup(html_text, "html.parser")
    main = soup.select_one("#main-content")
    if not main:
        return {"body": "", "links": []}
    for sel in ["div.article-metaline", "div.article-metaline-right", "div.push", "span.f2"]:
        for el in main.select(sel):
            el.decompose()
    links = []
    for a in main.select("a[href]"):
        h = a["href"]
        if h.startswith("http") and "ptt.cc" not in h and not re.search(r"imgur|\.(jpg|jpeg|png|gif)$", h, re.I):
            links.append(h)
    body = main.get_text("\n").split("\n--\n")[0]
    return {"body": body, "links": links}


def summarize(body: str, title: str) -> list[str]:
    lines = []
    for ln in body.splitlines():
        ln = ln.strip(" 　\t※>")
        if not ln or ln.startswith("http") or len(ln) < 4 or ln in title:
            continue
        if re.match(r"^(作者|看板|標題|時間|發信站|文章網址)", ln):
            continue
        if re.fullmatch(r"[^：:]{1,8}[：:]", ln) or re.match(r"^(活動|原文|相關)?連結[：:]", ln):
            continue  # 只有欄位名稱（活動方式：）或連結欄位的行沒有資訊
        lines.append(ln[:90] + ("…" if len(ln) > 90 else ""))
        if len(lines) >= 3:
            break
    return lines


def build_item(p: dict) -> dict | None:
    m = re.match(r"\s*(Re:\s*|Fw:\s*)?\[(.+?)\]\s*(.*)", p["title_raw"])
    if not m or m.group(1):
        return None
    tag, title = m.group(2).strip(), m.group(3).strip()
    if tag not in KEEP_TAGS or not title:
        return None
    art = parse_article(get(p["url"]))
    body = art["body"]
    text = title + "\n" + body
    link = art["links"][0] if art["links"] else None

    cat = "draws" if re.search(DRAW_RE, title) else "coupons" if re.search(COUPON_RE, title) else "sales"
    pm = PRICE_RE.search(title) or PRICE_RE.search(body)
    price = None
    if pm:
        price = "$" + (pm.group(1) or pm.group(2)).replace(",", "")
    om = ORIG_RE.search(title + " " + body)
    orig = "$" + om.group(1).replace(",", "") if om else None
    rm = RANGE_RE.search(body) or RANGE_RE.search(title)
    valid = f"{rm.group(1)}–{rm.group(2)}" if rm else "效期未標示"
    codes = extract_codes(title, body)
    t = dt.datetime.fromtimestamp(p["ts"], TZ)
    return {
        "title": title,
        "tag": tag,
        "category": cat,
        "store": find_store(title + " " + body[:300], link),
        "icon": find_icon(text, cat),
        "price": price,
        "orig": orig,
        "valid": valid,
        "notes": summarize(body, title),
        "codes": codes,
        "link": link,
        "ptt": p["url"],
        "push": p["push"],
        "board": p.get("board", ""),
        "posted": t.strftime("%m/%d %H:%M"),
    }


# ---------------------------------------------------------------- 主程式
def edition_date(arg: str | None) -> dt.date:
    if arg:
        return dt.date.fromisoformat(arg)
    now = dt.datetime.now(TZ)
    return now.date() if now.hour >= 17 else now.date() - dt.timedelta(days=1)


def run(day: dt.date) -> dict:
    end = dt.datetime(day.year, day.month, day.day, 17, tzinfo=TZ)
    start = end - dt.timedelta(days=1)
    posts = []
    for b in BOARDS:
        got = list_posts(b, start, end)
        print(f"{b}: {len(got)} 篇", file=sys.stderr)
        posts += got
    items = []
    for p in sorted(posts, key=lambda x: x["ts"]):
        try:
            it = build_item(p)
        except Exception as e:  # 單篇失敗不影響整期
            print("skip", p["url"], e, file=sys.stderr)
            continue
        if it:
            items.append(it)

    # 精選最多拿 1/3，避免其他區塊被掏空
    n = min(PICKS_N, max(1, len(items) // 3)) if items else 0
    # 各大賣場／通路活動（Google 新聞）
    news = []
    if os.environ.get("NEWS", "1") != "0":
        news = sources_news.collect(lambda u: get(u, tries=1), start, end, sys.modules[__name__])
        print(f"賣場新聞: {len(news)} 則", file=sys.stderr)
    ptt_n = len(items)
    items += news

    picks = sorted([i for i in items if i["push"] > 0], key=lambda i: -i["push"])[:n]
    if len(picks) < 4:  # PTT 熱門不夠時，用有標價的賣場活動補
        picks += [i for i in news if i.get("price")][: 4 - len(picks)]
    pick_ids = {id(i) for i in picks}
    rest = [i for i in items if id(i) not in pick_ids]
    # 有說明的排前面
    rest.sort(key=lambda i: (not i.get("notes"), -i.get("push", 0)))
    sections = {
        "picks": picks,
        "coupons": [i for i in rest if i["category"] == "coupons"],
        "sales": [i for i in rest if i["category"] == "sales"],
        "draws": [i for i in rest if i["category"] == "draws"],
    }
    return {
        "date": day.isoformat(),
        "start": start.strftime("%m/%d %H:%M"),
        "end": end.strftime("%m/%d %H:%M"),
        "scanned": len(posts),
        "count": len(items),
        "ptt_count": ptt_n,
        "news_count": len(news),
        "sections": sections,
        "boards": BOARDS,
        "generated_at": dt.datetime.now(TZ).isoformat(timespec="seconds"),
    }


def missing_days(back: int = 4) -> list[dt.date]:
    """最近幾期中還沒產生的（GitHub 排程常延遲或漏跑，靠這個補齊）。"""
    last = edition_date(None)
    days = [last - dt.timedelta(days=i) for i in range(back - 1, -1, -1)]
    return [d for d in days if not (DATA / f"{d.isoformat()}.json").exists()]


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "--missing":
        print(" ".join(d.isoformat() for d in missing_days()))
        return
    if arg:
        build(dt.date.fromisoformat(arg))
        return
    todo = missing_days() or [edition_date(None)]
    for d in todo:
        build(d)


def build(day: dt.date):
    data = run(day)
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / f"{day.isoformat()}.json"
    if out.exists():
        old = json.loads(out.read_text(encoding="utf-8"))
        # 重跑時若來源暫時失敗（例如被限流）導致結果明顯變少，保留原本的資料，不要覆蓋
        if data["count"] < old.get("count", 0) * 0.7:
            print(f"{out.name}: 這次只抓到 {data['count']} 則，少於原本 {old['count']} 則，保留原資料")
            return
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{out.name}: 掃描 {data['scanned']} 篇，收錄 {data['count']} 則")


if __name__ == "__main__":
    main()
