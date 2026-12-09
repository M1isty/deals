"""各品牌「官方優惠代碼」：直接讀官網列出的代碼，放進每日懶人包的優惠券區。

  必勝客  官網「優惠券與代碼」頁（HTML 內就有 5 碼代號、名稱、說明）
  漢堡王  官網優惠券頁只有一張優惠券大圖 → 交給 Gemini 看圖抓出代碼（圖片沒變就不重跑，省額度）
  肯德基  在 kfc.py 裡處理（官網 API）

每個品牌寫成 docs/topics/coupons-<id>.json；抓不到就保留舊檔。
（麥當勞目前只有 App 內優惠券、達美樂官網沒有公開代碼清單，所以沒有列入。）
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import os
import pathlib
import re
import sys

import requests

TZ = dt.timezone(dt.timedelta(hours=8))
ROOT = pathlib.Path(__file__).resolve().parent
TOPICS = ROOT / "docs" / "topics"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def now() -> str:
    return dt.datetime.now(TZ).isoformat(timespec="minutes")


def save(bid: str, brand: str, icon: str, url: str, coupons: list[dict], **extra) -> None:
    if not coupons:
        print(f"[coupons] {brand}：沒抓到代碼，保留舊資料", file=sys.stderr)
        return
    (TOPICS / f"coupons-{bid}.json").write_text(json.dumps(
        {"brand": brand, "icon": icon, "url": url, "updated": now(), "coupons": coupons, **extra},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[coupons] {brand}：{len(coupons)} 組")


def text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<br\s*/?>", "；", re.sub(r"<(?!br)[^>]+>", "", s)))).strip(" ；-")


def pizzahut() -> None:
    url = "https://www.pizzahut.com.tw/promotions/?mode=cpSch&type=plu"
    h = S.get(url, timeout=30).text
    out, seen = [], set()
    for m in re.finditer(r'<div class="pdpop-li"[^>]*data-plu="(\d{4,6})".*?<p class="pdpop-name">(.*?)</p>\s*<div class="pdpop-price">(.*?)</div>', h, re.S):
        code, name, desc = m.group(1), text(m.group(2)), text(m.group(3))
        if code in seen:
            continue
        seen.add(code)
        name = re.sub(rf"^{code}\s*[-－]?\s*|[-－]?\s*{code}\s*[-－]?", "", name).strip(" -－")
        price = re.search(r"\$\s*(\d+)", name + " " + desc)
        orig = re.search(r"原價\s*\$?\s*(\d+)", desc)
        out.append({"code": code, "name": name[:40], "price": price.group(1) if price else None,
                    "orig": orig.group(1) if orig else None, "intro": desc[:80]})
    save("pizzahut", "必勝客", "🍕", url, out)


VISION_PROMPT = """這是一張台灣速食店的優惠券圖片。請找出圖上每一張券的「優惠代碼」（例如 P0390、PO817 這種英數字代碼，常寫在價格旁或券的角落），
以及該券的品項名稱、優惠價、原價（沒有就填 null）。代碼請照圖上原樣（英文字母大寫、數字不要改）。
只回傳 JSON：{"valid":"活動期間（圖上有寫的話）","coupons":[{"code":"P0390","name":"雞塊(6塊) 買一送一","price":"55","orig":"110"}]}"""


def gemini_vision(img: bytes, mime: str) -> dict:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("沒有 GEMINI_API_KEY")
    b64 = base64.b64encode(img).decode()
    last = None
    for model in ("gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest"):
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", timeout=180,
                          headers={"Authorization": f"Bearer {key}"},
                          json={"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
                              {"type": "text", "text": VISION_PROMPT},
                              {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}]}]})
        if r.status_code == 200:
            txt = r.json()["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", txt, re.S)
            return json.loads(m.group(0) if m else txt)
        last = f"{model} HTTP {r.status_code}"
    raise RuntimeError(last)


def burgerking() -> None:
    url = "https://www.burgerking.com.tw/coupon"
    h = S.get(url, timeout=30).text
    m = re.search(r'id="imgcoupon"[^>]*src="([^"]+)"', h) or re.search(r'<img[^>]+src="([^"]+picsave[^"]+)"', h)
    if not m:
        raise RuntimeError("找不到優惠券圖片")
    img_url = html.unescape(m.group(1))
    p = TOPICS / "coupons-burgerking.json"
    if p.exists() and json.loads(p.read_text(encoding="utf-8")).get("image") == img_url:
        print("[coupons] 漢堡王：優惠券圖片沒變，沿用上次結果")
        return
    r = S.get(img_url, timeout=60)
    r.raise_for_status()
    data = gemini_vision(r.content, r.headers.get("content-type", "image/jpeg"))
    out = []
    for c in data.get("coupons", []):
        code = str(c.get("code") or "").strip().upper()
        if re.fullmatch(r"[A-Z0-9]{3,8}", code) and code not in {x["code"] for x in out}:
            out.append({"code": code, "name": str(c.get("name") or "")[:40],
                        "price": str(c.get("price")) if c.get("price") else None,
                        "orig": str(c.get("orig")) if c.get("orig") else None})
    save("burgerking", "漢堡王", "🍔", url, out, image=img_url, valid=data.get("valid"))


def main():
    for fn in (pizzahut, burgerking):
        try:
            fn()
        except Exception as err:
            print(f"[coupons] {fn.__name__} 失敗，保留舊資料：{err}", file=sys.stderr)


if __name__ == "__main__":
    main()
