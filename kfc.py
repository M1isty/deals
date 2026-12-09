"""熱門專題：肯德基官網訂餐的熱門優惠（含餐圖、價格、優惠期限）。

資料來源：kfcclub.com.tw 線上訂餐頁載入的公開菜單資料（與網頁顯示相同，未登入、預訂快取價）。
每次執行累積到 docs/topics/kfc-hot.json，依餐點代碼＋開始日去重；抓不到就保留舊資料。

用法：python kfc.py
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import time

import requests

TZ = dt.timezone(dt.timedelta(hours=8))
API = "https://olo-api.kfcclub.com.tw/menu/v1/"
IMG = "https://kfcoosfs.kfcclub.com.tw"
PAGE = "https://www.kfcclub.com.tw/menu"
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs" / "topics" / "kfc-hot.json"
MENUS = ["84", "183", "167"]  # 熱門優惠（含 XL 餐+1 元蛋撻、分享餐+1 元送雞塊）、$69 天天肯定省、揪團超優惠

S = requests.Session()
S.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Content-Type": "application/json", "Origin": "https://www.kfcclub.com.tw", "Referer": PAGE,
})


def post(path: str, body: dict) -> dict:
    r = S.post(API + path, json=body, timeout=30)
    r.raise_for_status()
    j = r.json()
    if not j.get("Success"):
        raise RuntimeError(j.get("Message"))
    return j.get("Data") or {}


def iso(s: str | None) -> str | None:
    if not s:
        return None
    return dt.datetime.strptime(s, "%Y/%m/%d %H:%M:%S").replace(tzinfo=TZ).isoformat(timespec="minutes")


def fetch() -> list[tuple[str, dict]]:
    now = dt.datetime.now(TZ)
    mp = post("GetMealPeriodID", {"ordertype": "2", "time": "12:00", "channel": "1"}).get("MealPeriodID", "2")
    out = []
    for m in MENUS:
        data = post("GetQueryFood", {"IsPKAPP": "0", "shopcode": "", "mealperiod": mp, "ordertype": "2",
                                     "ismember": "0", "menuid": m, "parentid": "0",
                                     "orderdate": now.strftime("%Y/%m/%d"), "channel": "1"})
        for f in data.get("Foods") or []:
            for d in f.get("Details") or []:
                out.append(((f.get("Title") or "").strip(), d))
        time.sleep(1)
    return out


def normalize(group: str, d: dict) -> dict | None:
    price = d.get("Upa_Group")
    if price is None or d.get("SoldOut"):
        return None
    name = re.sub(r"^\d{5}-", "", (d.get("Name") or "").strip())
    intro = (d.get("Intro") or "").replace("\\n", "\n").strip().split("\n")[0].strip()
    img = d.get("ImageURL_P") or d.get("ImageURL")
    m = re.search(r"原價\s*\$?\s*(\d+)", d.get("Intro") or "")
    base = int(m.group(1)) if m and int(m.group(1)) > int(price) else None
    save = base - int(price) if base else None
    return {
        "code": d.get("Fcode"), "name": name, "price": int(price), "base": base, "save": save,
        "pct": round(save / base * 100) if save else None,
        "limit": None, "start": iso(d.get("StartDate")), "end": iso(d.get("EndDate")),
        "img": IMG + requests.utils.quote(img) if img else None, "url": PAGE,
        "intro": intro[:80], "groups": [group],
    }


COUPON_OUT = ROOT / "docs" / "topics" / "coupons-kfc.json"


def coupons() -> None:
    """官網「所有優惠代碼」頁的優惠代碼（50566 這類），給每日懶人包的優惠券區用。"""
    now = dt.datetime.now(TZ)
    try:
        rows = post("QueryCoupons", {"mealPeriod": "2", "orderType": "2", "orderDate": now.strftime("%Y/%m/%d")})
    except Exception as err:
        print(f"[kfc] 優惠代碼抓取失敗，保留舊資料：{err}", file=sys.stderr)
        return
    out = []
    for c in rows if isinstance(rows, list) else []:
        code = str(c.get("CouponCode") or "").strip()
        if not code:
            continue
        name = re.sub(r"^\d{5}-", "", (c.get("NewName") or "").strip())
        intro = (c.get("Intro") or "").strip()
        m = re.search(r"原價\s*\$?(\d+)", intro)
        out.append({"code": code, "name": name, "price": c.get("Price"), "orig": m.group(1) if m else None,
                    "intro": intro, "category": c.get("Category")})
    if out:
        COUPON_OUT.write_text(json.dumps({"brand": "肯德基", "icon": "🍗", "updated": now.isoformat(timespec="minutes"), "url": "https://www.kfcclub.com.tw/coupon",
                                          "coupons": out}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[kfc] 官方優惠代碼 {len(out)} 組")


def main():
    coupons()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": {}}
    items: dict = old.get("items", {})
    now = dt.datetime.now(TZ).isoformat(timespec="minutes")
    try:
        raw = fetch()
        ok = bool(raw)
    except Exception as err:
        print(f"[kfc] 抓取失敗，保留舊資料：{err}", file=sys.stderr)
        raw, ok = [], False
    live: dict[str, dict] = {}
    for g, d in raw:
        it = normalize(g, d)
        if not it:
            continue
        key = f"{it['name']}@{(it['start'] or '')[:10]}"
        if key in live:
            if g not in live[key]["groups"]:
                live[key]["groups"].append(g)
            continue
        it["first_seen"] = items.get(key, {}).get("first_seen", now)
        live[key] = it
    items.update(live)
    if ok:
        for k, v in items.items():
            v["live"] = k in live
    data = {"slug": "kfc-hot", "title": "肯德基 本期熱門優惠",
            "desc": "肯德基官網訂餐的熱門優惠：XL 餐＋1 元蛋撻、分享餐＋1 元送雞塊、$69 天天肯定省等，含餐圖、價格與優惠期限，每天自動更新。",
            "source": "肯德基官網", "ph": "🔍 搜尋餐點，例如：蛋撻、雞桶、XL", "note": "價格為官網「預訂快取」價，外送價格較高；實際以門市與 App 為準。",
            "updated": now if ok else old.get("updated"), "items": items}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[kfc] 目前上架 {len(live)} 項，累積 {len(items)} 項")


if __name__ == "__main__":
    main()
