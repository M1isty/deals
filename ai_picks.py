"""AI 超值精選：把當期所有好康交給 AI 評分，挑出最划算的幾則並寫一句理由。

依序嘗試下列 AI（有設定哪個金鑰就用哪個，前一個失敗自動換下一個）：
  GEMINI_API_KEY    Google AI Studio 免費方案（Gemini Flash，不用信用卡）← 建議
  GROQ_API_KEY      Groq 免費方案（不用信用卡）
  OPENROUTER_API_KEY OpenRouter 的 :free 模型
  ANTHROPIC_API_KEY Claude（付費）
金鑰放在 GitHub 儲存庫的 Secrets。全部沒有或都失敗時什麼都不改，網頁照舊用 PTT 推文數排出的精選。
（GitHub Models 已於 2026/7/30 停止服務，所以不能再用 GITHUB_TOKEN 免費呼叫。）

用法：python ai_picks.py [YYYY-MM-DD ...]   （不給日期 = 最近 3 期中還沒做過 AI 精選的）
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "docs" / "data"
# (金鑰環境變數, OpenAI 相容端點, 預設模型)
PROVIDERS = [
    ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
     "gemini-flash-latest,gemini-flash-lite-latest,gemini-2.5-flash"),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions", "openrouter/free"),
    ("ANTHROPIC_API_KEY", "https://api.anthropic.com/v1/messages", "claude-haiku-5-5"),
]
MODEL = ""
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


def _parse(txt: str) -> list[dict]:
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0) if m else txt).get("picks", [])


class _Busy(RuntimeError):
    pass


def _call(url: str, key: str, model: str, prompt: str) -> str:
    if "anthropic" in url:
        r = requests.post(url, timeout=120, headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                          json={"model": model, "max_tokens": 1500, "temperature": 0.2,
                                "messages": [{"role": "user", "content": prompt}]})
    else:
        r = requests.post(url, timeout=120, headers={"Authorization": f"Bearer {key}"},
                          json={"model": model, "temperature": 0.2, "messages": [{"role": "user", "content": prompt}]})
    if r.status_code in (429, 500, 502, 503, 529):
        raise _Busy(f"HTTP {r.status_code}")
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]!r}")
    if "anthropic" in url:
        return "".join(b.get("text", "") for b in r.json().get("content", []))
    return r.json()["choices"][0]["message"]["content"]


def ask(items: list[dict], _token: str = "") -> list[dict]:
    global MODEL
    prompt = PROMPT.format(n=N_PICK, items="\n".join(f"{n}｜{compact(i)}" for n, i in enumerate(items)))
    errs = []
    for env, url, model in PROVIDERS:
        key = os.environ.get(env)
        if not key:
            continue
        for model in os.environ.get(env.replace("_API_KEY", "_MODEL"), model).split(","):
          for attempt in range(3):  # 503 忙碌／429 限流 → 等一下再試，再不行換下一個模型
            try:
                txt = _call(url, key, model.strip(), prompt)
                picks = _parse(txt)
                if picks:
                    MODEL = model.strip()
                    return picks
                raise RuntimeError("回傳沒有 picks")
            except _Busy as err:
                errs.append(f"{env}/{model}: {err}")
                time.sleep(10 * (attempt + 1))
            except Exception as err:
                errs.append(f"{env}/{model}: {err}")
                break
    raise RuntimeError("；".join(errs) or "沒有可用的 AI 金鑰")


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
    token = "x" if any(os.environ.get(p[0]) for p in PROVIDERS) else ""
    if not token:
        print("[ai] 沒有設定任何 AI 金鑰（GEMINI_API_KEY 等），略過 AI 精選（網頁照舊用推文數精選）")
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
