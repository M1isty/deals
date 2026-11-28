"""省錢工具頁面：/tools/ 總覽、/tools/card/ 這筆刷哪張。由 render.py 呼叫。"""
from __future__ import annotations

import html
import json
import pathlib

e = html.escape
ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "tools_data"


def _v(name: str = "tools.js") -> str:
    import hashlib
    f = ROOT / "docs" / name
    return hashlib.md5(f.read_bytes()).hexdigest()[:8] if f.exists() else "0"


V = _v()
VC = _v("card.js")

TOOLS = [
    # slug, 標籤, 標題, 說明, 小字, 按鈕, 背景色, 是否完成(檔案存在)
    ("card", "刷卡筆記", "這筆刷哪張？", "依消費通路和金額，比較熱門權益切換卡的回饋金額與該切哪個方案。",
     "國泰 CUBE・台新 Richart・玉山 Unicard", "開始比較回饋", "#fff1d6"),
    ("pass", "旅行算帳", "旅行 Pass，買了真的有省嗎？", "選城市票券、勾選要去的景點，跟原價門票加總比一比，看划不划算。",
     "城市景點通票・交通周遊券", "選擇旅行 Pass", "#ffeef0"),
    ("shopee", "連結工具", "蝦皮推廣連結轉換器", "貼上蝦皮商品連結，轉成推廣專屬連結。",
     "免費使用", "開始轉換網址", "#fff8e6"),
]


def ready(slug: str) -> bool:
    return (DATA / f"{slug}.json").exists() or (DATA / f"{slug}.ready").exists()


def hub_page(head, foot, T) -> str:
    rel = "../"
    cards = []
    for slug, tag, title, desc, small, btn, bg in TOOLS:
        ok = ready(slug)
        action = (f'<a class="tbtn" href="{slug}/">{e(btn)} ↗</a>' if ok
                  else f'<span class="tbtn off">{T("準備中", "Coming soon")}</span>')
        cards.append(f"""<article class="tool" style="--bg:{bg}">
<span class="ttag">{e(tag)}</span><h2>{e(title)}</h2><p>{e(desc)}</p><small>{e(small)}</small>{action}</article>""")
    return head("省錢工具｜每日好康懶人包", rel, "刷卡回饋比較、旅行 Pass 試算等省錢小工具") + f"""
<section class="page-h"><h1>{T("省錢工具", "Money Tools")}</h1><p>{T("把回饋與條件一起算清楚，再做決定。", "Do the math on rewards and conditions before you decide.")}</p></section>
<div class="tools-list">{''.join(cards)}</div>""" + foot(rel)


def card_page(head, foot, T) -> str:
    rel = "../../"
    data = json.loads((DATA / "card.json").read_text(encoding="utf-8"))
    notes = "".join(f'<li><b>{e(c["name"])}</b>：{e(c["cond"])}。{e(c["how"])}。'
                    + (f'<a href="{e(c["link"])}" target="_blank" rel="noopener">官方說明 ↗</a>' if c.get("link") else "") + "</li>"
                    for c in data["cards"])
    return head("這筆刷哪張？｜省錢工具", rel, "搜尋商家，馬上比較 CUBE、Richart、Unicard 哪張回饋最高") + f"""
<nav class="pager"><a class="pg" href="../">‹ {T("省錢工具", "Money Tools")}</a><span></span><span></span></nav>
<section class="khero"><small>{T("結帳前，告訴你", "Before you pay")}</small><h1>{T("刷哪張卡最划算", "Which card pays most")}</h1>
<p>{T("搜尋商家・即時比較・最高回饋", "Search a store · compare · best reward")}</p>
<div class="msearch"><input id="mq" type="search" autocomplete="off" placeholder="🔍 搜尋商家，例如：蝦皮、新光三越、Netflix" data-en-ph="🔍 Search a store">
<div id="mlist" class="mlist" hidden></div></div></section>
<div class="kpanel">
<div id="kinds" class="kchips kinds"><button type="button" class="on" data-k="all">{T("全部", "All")}</button><button type="button" data-k="現金">{T("現金回饋", "Cash back")}</button><button type="button" data-k="點數">{T("點數", "Points")}</button></div>
<div class="kmeta"><h2 id="mtitle"></h2><small id="msub"></small><p id="mwarn" class="mwarn" hidden></p></div>
<div class="kopts"><div id="chips" class="kchips"><button type="button" class="on" data-p="mobile">{T("行動支付", "Mobile pay")}</button><button type="button" data-p="card">{T("實體卡", "Physical card")}</button><button type="button" data-p="linepay">LINE Pay</button></div>
<label class="kamt">{T("金額", "Amount")} $<input id="amt" type="number" min="0" step="100" value="3000" inputmode="numeric"></label></div>
<details class="mycards"><summary>💳 {T("只看我有的卡", "My cards only")}（<span id="mycount"></span>）</summary><div id="mybox" class="mybox"></div></details>
<label class="chk"><input type="checkbox" id="lv2" checked> {T("已設定發卡銀行帳戶自動扣繳卡費（CUBE、Richart 升級；Unicard 基本 1%；滙豐 Live+ 加碼 1%）", "Auto-pay set up with the issuing bank")}</label>
<div id="result" class="kresult"></div></div>
<div class="fine"><h3>{T("計算說明", "Notes")}</h3><ul>{notes}
<li>依各銀行公告整理（{e(data["periods"])}），整理日 {e(data["updated"])}。某張卡沒出現，代表這類消費沒有確認過的回饋資料。商家歸類是概略分類，Outlet、購物中心是否列入各卡指定通路請以官網為準，實際是否適用、排除項目與上限以銀行官網為準。</li>
<li>點數卡以 1 點約 1 元估算（小樹點、台新 Point、玉山 e point、LINE POINTS）；現金回饋卡直接以金額顯示。未計入限時加碼與新戶優惠。本工具僅供試算，不構成理財建議。</li></ul></div>
<script>window.CARD_DATA = {json.dumps(data, ensure_ascii=False)};</script>
<script src="{rel}card.js?v={VC}"></script>""" + foot(rel)


def shopee_page(head, foot, T) -> str:
    rel = "../../"
    cfg = json.loads((DATA / "shopee.json").read_text(encoding="utf-8"))
    return head("蝦皮推廣連結轉換器｜省錢工具", rel, "貼上蝦皮商品連結，轉成推廣連結") + f"""
<nav class="pager"><a class="pg" href="../">‹ {T("省錢工具", "Money Tools")}</a><span></span><span></span></nav>
<section class="page-h"><span class="ttag">連結工具</span><h1>{T("蝦皮推廣連結轉換器", "Shopee Link Converter")}</h1>
<p>{T("貼上蝦皮商品連結（一行一個，最多 20 個），轉成推廣專屬連結。", "Paste Shopee links (one per line, up to 20) to convert them.")}</p></section>
<div class="calc conv">
<label>{T("蝦皮連結", "Shopee links")}<textarea id="src" rows="6" placeholder="https://shopee.tw/商品名稱-i.12345.67890"></textarea></label>
<label>{T("追蹤代碼（選填）", "Sub ID (optional)")}<input id="sub" type="text" value="{e(cfg.get('default_sub_id', ''))}" maxlength="50"></label>
<button id="go" class="tbtn" type="button">{T("開始轉換", "Convert")} ↗</button>
</div>
<div id="out" class="result"></div>
<div class="fine"><h3>{T("說明", "Notes")}</h3><ul>
<li>轉換在你的瀏覽器裡完成，不會上傳任何資料。</li>
<li>會自動去掉網址後面的追蹤參數，只保留商品網址。</li>
<li>短網址（s.shopee.tw／shp.ee）請先在瀏覽器打開，再複製完整網址貼上。</li>
<li>分潤以蝦皮分潤計畫後台紀錄為準。</li></ul></div>
<script>window.SHOPEE_CFG = {json.dumps(cfg)};</script>
<script src="{rel}tools.js?v={V}"></script>""" + foot(rel)


def pass_page(head, foot, T) -> str:
    rel = "../../"
    data = json.loads((DATA / "pass.json").read_text(encoding="utf-8"))
    opts = "".join(f'<option value="{x["id"]}">{e(x["city"])}｜{e(x["name"])}</option>' for x in data["passes"])
    return head("旅行 Pass 試算｜省錢工具", rel, "大阪周遊卡、東京地鐵通票、釜山 Pass 划不划算？馬上算") + f"""
<nav class="pager"><a class="pg" href="../">‹ {T("省錢工具", "Money Tools")}</a><span></span><span></span></nav>
<section class="page-h"><span class="ttag">旅行算帳</span><h1>{T("旅行 Pass，買了真的有省嗎？", "Is the city pass worth it?")}</h1>
<p>{T("選票券、勾選你真的會去的景點，跟原價門票加總比一比。", "Pick a pass and tick the attractions you will actually visit.")}</p></section>
<div class="calc">
<label>{T("票券", "Pass")}<select id="ps">{opts}</select></label>
<label>{T("匯率（1 外幣＝台幣）", "FX rate to NT$")}<input id="fx" type="number" step="0.001" min="0"></label>
<label id="trw" class="full">{T("不買票的話，交通費（外幣）", "Transport cost without the pass")}<input id="tr" type="number" min="0" step="10" value="800"></label>
</div>
<p id="pnote" class="note"></p>
<div id="att" class="att"></div>
<div id="pres" class="pres"></div>
<div class="fine"><h3>{T("說明", "Notes")}</h3><ul>
<li>景點原價依官方與旅遊平台公告整理（整理日 {e(data["updated"])}），票價、免費條件與營業時間可能調整，出發前請以官方網站為準。</li>
<li>只列出常見熱門景點，不是完整清單。匯率可自行修改。</li></ul></div>
<script>window.PASS_DATA = {json.dumps(data, ensure_ascii=False)};</script>
<script src="{rel}tools.js?v={V}"></script>""" + foot(rel)


def build(write, docs: pathlib.Path, head, foot, T):
    write(docs / "tools" / "index.html", hub_page(head, foot, T))
    if (DATA / "card.json").exists():
        write(docs / "tools" / "card" / "index.html", card_page(head, foot, T))
    if (DATA / "pass.json").exists():
        write(docs / "tools" / "pass" / "index.html", pass_page(head, foot, T))
    if (DATA / "shopee.json").exists():
        write(docs / "tools" / "shopee" / "index.html", shopee_page(head, foot, T))
