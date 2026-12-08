"""AI 超值精選：把當期所有好康交給 AI 評分，挑出最划算的幾則並寫一句理由。

在 GitHub Actions 裡用 GitHub Models（免費，靠內建的 GITHUB_TOKEN，不用另外申請金鑰）。
沒有 token 或呼叫失敗時什麼都不改，網頁會照舊用 PTT 推文數排出的精選。

用法：python ai_picks.py [YYYY-MM-DD ...]   （不給日期 = 最近 3 期中還沒做過 AI 精選的）
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "docs" / "data"
API = "https://models.github.ai/inference/chat/completions"
MODEL = os.environ.get("AI_MODEL", "openai/gpt-4.1-mini")
N_PICK = 8

PROMPT = """你是台灣省錢社群的編輯。下面是今天收集到的優惠清單（每行：編號｜分類｜店家｜標題｜價格｜重點）。
請挑出最值得推薦給一般人的 {n} 則「超值精選」，標準依序是：
1. 折扣幅度大或免費（0 元、買一送一、半價、送點數／現金）
2. 多數人用得到（超商、速食、手搖、外送、行動支付、日用品），門檻低
3. 期限短、名額有限、要搶的優先
4. 同一活動重複的只選一則；資訊不清楚、像廣告或已結束的不要選
只回傳 JSON：{{"picks":[{{"id":編號,"reason":"20 字內說明為什麼划算，口語、具體"}}]}}，依推薦程度排序。

{items}"""


def compact(i: dict) -> str:
    note = "；".join(i.get("notes") or [])[:60]
    price = f"${i['price']}" if i.get("price") is not None else ""
    if i.get("orig"):
        price += f"(原${i['orig']})"
    return f"{i.get('category','')}｜{i.get('store','')}｜{i.get('title','')[:40]}｜{price}｜{note}"


def candidates(ed: dict) -> list[dict]:
    seen, out = set(), []
    for sec in ("picks", "coupons", "sales", "draws"):
        for i in ed["sections"].get(sec, []):
            k = i.get("title")
            if k in seen:
                continue
            seen.add(k)
            out.append(i)
    return out[:90]  # 免費額度單次輸入有限，最多送 90 則


def ask(items: list[dict], token: str) -> list[dict]:
    lines = "\n".join(f"{n}｜{compact(i)}" for n, i in enumerate(items))
    r = requests.post(API, timeout=90, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                               "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"},
                      json={"model": MODEL, "temperature": 0.2, "response_format": {"type": "json_object"},
                            "messages": [{"role": "user", "content": PROMPT.format(n=N_PICK, items=lines)}]})
    if r.status_code != 200 or not r.text.strip().startswith("{"):
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]!r}")
    txt = r.json()["choices"][0]["message"]["content"]
    txt = re.sub(r"^```(json)?|```$", "", txt.strip())
    return json.loads(txt).get("picks", [])


def process(path: pathlib.Path, token: str) -> bool:
    ed = json.loads(path.read_text(encoding="utf-8"))
    items = candidates(ed)
    if len(items) < 3:
        return False
    picks, used = [], set()
    for p in ask(items, token):
        try:
            n = int(p["id"])
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= n < len(items) and n not in used:
            used.add(n)
            picks.append(dict(items[n], ai_reason=str(p.get("reason", "")).strip()[:40]))
        if len(picks) >= N_PICK:
            break
    if not picks:
        return False
    ed["ai_picks"], ed["ai_model"] = picks, MODEL
    path.write_text(json.dumps(ed, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[ai] {path.name}: 從 {len(items)} 則挑出 {len(picks)} 則")
    return True


def main():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_MODELS_TOKEN")
    if not token:
        print("[ai] 沒有 GITHUB_TOKEN，略過 AI 精選")
        return
    if len(sys.argv) > 1:
        paths = [DATA / f"{d}.json" for d in sys.argv[1:]]
    else:
        paths = [p for p in sorted(DATA.glob("*.json"))[-3:] if "ai_picks" not in json.loads(p.read_text(encoding="utf-8"))]
    for p in paths:
        try:
            process(p, token)
        except Exception as err:  # 額度用完、網路問題 → 保留原本的精選
            print(f"[ai] {p.name} 失敗，保留原精選：{err}", file=sys.stderr)


if __name__ == "__main__":
    main()
