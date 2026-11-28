"""旅遊攻略頁面：/travel/ 總覽、/travel/<slug>/ 單篇。內容依官方與旅遊平台公開資訊整理，不是親身遊記。"""
from __future__ import annotations

import html
import json
import pathlib

e = html.escape
ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "tools_data" / "travel.json"

ART = {
    "osaka": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fdf3e3"/>
<circle cx="262" cy="34" r="16" fill="#ffd43b"/><path d="M0 120 Q80 105 160 118 T320 112 V150 H0Z" fill="#cde7f0"/>
<g fill="#fff" stroke="#3f2a22" stroke-width="2.5"><rect x="70" y="72" width="60" height="44"/><path d="M60 74 L100 50 L140 74Z" fill="#7ec4a8"/>
<rect x="80" y="44" width="40" height="18"/><path d="M72 46 L100 28 L128 46Z" fill="#7ec4a8"/><rect x="92" y="92" width="16" height="24" fill="#e4572e"/></g>
<g stroke="#3f2a22" stroke-width="2.5" fill="none"><path d="M210 116 L222 40 L234 116"/><path d="M214 86 H230 M218 62 H226"/><rect x="214" y="30" width="16" height="12" fill="#ffb4c1"/></g>
<g fill="#e4572e"><circle cx="180" cy="128" r="3"/><circle cx="196" cy="131" r="3"/></g></svg>""",
    "busan": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#eaf4fb"/>
<circle cx="56" cy="34" r="15" fill="#ffd43b"/><path d="M0 100 H320 V150 H0Z" fill="#7cc0e3"/>
<g stroke="#3f2a22" stroke-width="2.5" fill="none"><path d="M20 100 Q90 40 160 100 Q230 40 300 100"/><path d="M90 66 V100 M230 66 V100"/>
<path d="M40 100 L90 66 M140 100 L90 66 M180 100 L230 66 M280 100 L230 66"/></g>
<g fill="#fff" stroke="#3f2a22" stroke-width="2.5"><rect x="250" y="40" width="14" height="60"/><rect x="268" y="56" width="12" height="44"/></g>
<path d="M30 120 q10 -6 20 0 t20 0" stroke="#fff" stroke-width="3" fill="none"/><path d="M200 128 q10 -6 20 0 t20 0" stroke="#fff" stroke-width="3" fill="none"/></svg>""",
    "tokyo": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#eaf2ff"/>
<path d="M150 110 L210 46 Q220 38 230 46 L290 110Z" fill="#a5c8ff" stroke="#3f2a22" stroke-width="2.5"/><path d="M196 62 L210 46 Q220 38 230 46 L244 62 Q232 56 220 64 Q208 56 196 62Z" fill="#fff"/>
<circle cx="52" cy="34" r="14" fill="#ff8787"/><path d="M0 120 H320 V150 H0Z" fill="#cfe3c4"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M92 120 L100 24 L108 120Z" fill="#dee2e6"/><rect x="94" y="56" width="12" height="8" fill="#74c0fc"/><rect x="95" y="38" width="10" height="6" fill="#74c0fc"/></g>
<g fill="#fff" stroke="#3f2a22" stroke-width="2.5"><rect x="20" y="92" width="24" height="28"/><rect x="48" y="80" width="20" height="40"/><rect x="124" y="88" width="22" height="32"/></g></svg>""",
    "hokkaido": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#eef4ff"/>
<path d="M0 100 L70 46 L120 84 L180 30 L260 92 L320 70 V150 H0Z" fill="#c5d8f5" stroke="#3f2a22" stroke-width="2.5"/>
<path d="M166 42 L180 30 L196 46 L186 44 L178 52 L172 44Z M58 56 L70 46 L82 56 L72 54Z" fill="#fff"/>
<path d="M0 112 H320 V150 H0Z" fill="#b197fc"/><g stroke="#7048e8" stroke-width="3"><path d="M10 122 H310 M10 132 H310 M10 142 H310"/></g>
<g stroke="#3f2a22" stroke-width="2.5"><rect x="214" y="96" width="70" height="18" rx="6" fill="#e03131"/><rect x="222" y="100" width="10" height="8" fill="#fff"/><rect x="240" y="100" width="10" height="8" fill="#fff"/><rect x="258" y="100" width="10" height="8" fill="#fff"/></g>
<g fill="#fff"><circle cx="40" cy="20" r="3"/><circle cx="110" cy="30" r="2.5"/><circle cx="240" cy="18" r="3"/><circle cx="292" cy="38" r="2.5"/></g></svg>""",
    "seoul": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#f3f0ff"/>
<path d="M0 104 Q80 70 160 96 T320 86 V150 H0Z" fill="#b2f2bb" stroke="#3f2a22" stroke-width="2.5"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M60 82 Q130 60 200 82 L190 90 H70Z" fill="#2b8a3e"/><rect x="76" y="90" width="108" height="30" fill="#fff"/>
<rect x="88" y="96" width="14" height="24" fill="#e03131"/><rect x="123" y="96" width="14" height="24" fill="#e03131"/><rect x="158" y="96" width="14" height="24" fill="#e03131"/>
<path d="M256 120 V40" /><rect x="250" y="40" width="12" height="16" fill="#fff"/><circle cx="256" cy="34" r="5" fill="#ffd43b"/></g>
<circle cx="40" cy="30" r="12" fill="#ffa8a8"/></svg>""",
    "cm": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fff9db"/>
<path d="M0 90 Q60 40 120 80 Q180 30 240 76 Q280 50 320 70 V150 H0Z" fill="#8ce99a" stroke="#3f2a22" stroke-width="2.5"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M140 118 L160 30 L180 118Z" fill="#ffd43b"/><rect x="128" y="112" width="64" height="14" fill="#fff"/>
<path d="M230 126 L240 70 L250 126Z" fill="#fff"/><path d="M222 126 H258" /></g>
<path d="M0 132 H320 V150 H0Z" fill="#74c0fc"/><circle cx="276" cy="28" r="12" fill="#ff922b"/></svg>""",
    "okinawa": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#e3fafc"/>
<circle cx="268" cy="34" r="16" fill="#ffd43b"/><path d="M0 92 H320 V150 H0Z" fill="#3bc9db"/><path d="M0 120 Q160 104 320 122 V150 H0Z" fill="#fff3bf" stroke="#3f2a22" stroke-width="2.5"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M70 120 Q76 80 66 50" fill="none"/><path d="M66 50 Q40 44 30 58 M66 50 Q92 40 104 54 M66 50 Q50 30 40 28 M66 50 Q86 28 98 30" fill="none" stroke="#2b8a3e" stroke-width="5"/></g>
<path d="M150 104 q14 -8 28 0 t28 0" stroke="#fff" stroke-width="3" fill="none"/></svg>""",
    "kyoto": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fff4e6"/>
<path d="M0 112 H320 V150 H0Z" fill="#d8f5a2"/>
<g fill="#e8590c" stroke="#3f2a22" stroke-width="2.5"><path d="M90 40 Q160 26 230 40 L226 50 Q160 38 94 50Z"/><rect x="100" y="58" width="120" height="8"/><rect x="112" y="48" width="12" height="70"/><rect x="196" y="48" width="12" height="70"/></g>
<g fill="#e8590c" stroke="#3f2a22" stroke-width="2" opacity=".7"><rect x="132" y="70" width="8" height="48"/><rect x="180" y="70" width="8" height="48"/><path d="M126 66 H194 V72 H126Z"/></g>
<circle cx="50" cy="34" r="12" fill="#ff8787"/></svg>""",
    "fukuoka": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#edf2ff"/>
<path d="M0 118 H320 V150 H0Z" fill="#74c0fc"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M150 118 L160 20 L170 118Z" fill="#dbe4ff"/><path d="M155 70 L165 70 M153 90 L167 90 M157 50 L163 50" /><rect x="154" y="30" width="12" height="10" fill="#4dabf7"/></g>
<g fill="#fff" stroke="#3f2a22" stroke-width="2.5"><rect x="40" y="88" width="30" height="30"/><rect x="76" y="76" width="24" height="42"/><rect x="214" y="84" width="28" height="34"/><rect x="248" y="94" width="24" height="24"/></g>
<circle cx="270" cy="32" r="12" fill="#ffa94d"/></svg>""",
    "hk": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#eef0fb"/>
<path d="M0 90 Q60 30 120 70 Q170 20 230 60 Q280 40 320 70 V150 H0Z" fill="#9fd3a8" stroke="#3f2a22" stroke-width="2.5"/>
<g fill="#fff" stroke="#3f2a22" stroke-width="2.5"><rect x="40" y="88" width="20" height="40"/><rect x="66" y="74" width="18" height="54"/><rect x="90" y="96" width="22" height="32"/>
<rect x="200" y="80" width="18" height="48"/><path d="M226 128 V70 L236 58 L246 70 V128Z"/><rect x="254" y="92" width="22" height="36"/></g>
<path d="M0 128 H320 V150 H0Z" fill="#7cc0e3"/><path d="M130 40 L190 22" stroke="#3f2a22" stroke-width="2"/><rect x="152" y="30" width="14" height="10" fill="#e4572e" stroke="#3f2a22" stroke-width="2"/></svg>""",
    "bkk": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fff4dc"/>
<circle cx="262" cy="36" r="15" fill="#ff922b"/><path d="M0 122 H320 V150 H0Z" fill="#c9a26b"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M150 122 L160 22 L170 122Z" fill="#ffd43b"/><path d="M120 122 L128 60 L136 122Z M184 122 L192 60 L200 122Z" fill="#ffc078"/>
<rect x="110" y="104" width="100" height="18" fill="#fff"/><path d="M100 106 L160 84 L220 106" fill="#e4572e"/></g>
<path d="M20 136 q12 -6 24 0 t24 0" stroke="#fff" stroke-width="3" fill="none"/></svg>""",
    "sg": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#e9f7ef"/>
<path d="M0 124 H320 V150 H0Z" fill="#7cc0e3"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M70 124 L78 60 L86 124Z" fill="#b197fc"/><path d="M56 60 Q78 40 100 60Z" fill="#ff8787"/>
<path d="M120 124 L130 46 L140 124Z" fill="#b197fc"/><path d="M104 46 Q130 22 156 46Z" fill="#ffa8a8"/>
<path d="M172 124 L180 70 L188 124Z" fill="#b197fc"/><path d="M160 70 Q180 54 200 70Z" fill="#ff8787"/>
<rect x="226" y="60" width="16" height="64" fill="#fff"/><rect x="246" y="60" width="16" height="64" fill="#fff"/><rect x="266" y="60" width="16" height="64" fill="#fff"/>
<path d="M220 56 Q254 44 290 56 L290 62 L220 62Z" fill="#dee2e6"/></g></svg>""",
    "dn": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#eef7f0"/>
<path d="M0 110 Q80 60 160 90 T320 80 V150 H0Z" fill="#8ccf9e" stroke="#3f2a22" stroke-width="2.5"/>
<path d="M60 70 Q160 40 260 70" stroke="#3f2a22" stroke-width="10" fill="none"/><path d="M60 70 Q160 40 260 70" stroke="#ffd43b" stroke-width="6" fill="none"/>
<g fill="#adb5bd" stroke="#3f2a22" stroke-width="2.5"><path d="M92 74 Q86 100 96 120 L112 120 Q118 96 110 70Z"/><path d="M210 68 Q204 96 210 120 L226 120 Q234 100 228 72Z"/></g></svg>""",
    "cebu": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#e3f4fb"/>
<circle cx="56" cy="30" r="14" fill="#ffd43b"/><path d="M0 56 H320 V150 H0Z" fill="#4dabf7"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M80 100 Q150 70 230 96 L262 80 L254 104 L262 126 L230 110 Q150 132 80 100Z" fill="#495057"/></g>
<g fill="#fff"><circle cx="120" cy="96" r="2.5"/><circle cx="140" cy="104" r="2.5"/><circle cx="160" cy="94" r="2.5"/><circle cx="180" cy="104" r="2.5"/><circle cx="200" cy="96" r="2.5"/></g>
<circle cx="104" cy="98" r="2.5" fill="#fff"/><path d="M20 70 q10 -5 20 0 t20 0" stroke="#fff" stroke-width="3" fill="none"/></svg>""",
    "nagoya": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fff4e6"/><path d="M0 124 H320 V150 H0Z" fill="#a9e34b"/>
<g stroke="#3f2a22" stroke-width="2.5"><rect x="110" y="96" width="100" height="28" fill="#dee2e6"/><rect x="124" y="70" width="72" height="26" fill="#fff"/><path d="M100 98 L160 82 L220 98Z" fill="#2b8a3e"/>
<rect x="138" y="50" width="44" height="20" fill="#fff"/><path d="M116 72 L160 56 L204 72Z" fill="#2b8a3e"/><path d="M130 52 L160 34 L190 52Z" fill="#2b8a3e"/></g>
<path d="M150 34 l-6 -8 M170 34 l6 -8" stroke="#fab005" stroke-width="4"/></svg>""",
    "macau": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fff0f6"/><path d="M0 128 H320 V150 H0Z" fill="#ced4da"/>
<g stroke="#3f2a22" stroke-width="2.5"><rect x="100" y="40" width="120" height="88" fill="#ffe8cc"/><path d="M100 40 L160 18 L220 40Z" fill="#ffd8a8"/>
<rect x="116" y="56" width="16" height="22" fill="#fff"/><rect x="152" y="56" width="16" height="22" fill="#fff"/><rect x="188" y="56" width="16" height="22" fill="#fff"/>
<path d="M140 128 V98 Q160 84 180 98 V128" fill="#fff"/></g><path d="M268 128 V20" stroke="#3f2a22" stroke-width="4"/><circle cx="268" cy="44" r="8" fill="#ffd43b" stroke="#3f2a22" stroke-width="2.5"/></svg>""",
    "bali": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#e6fcf5"/><circle cx="260" cy="34" r="16" fill="#ffd43b"/><path d="M0 110 H320 V150 H0Z" fill="#4dabf7"/>
<g stroke="#3f2a22" stroke-width="2.5" fill="#868e96"><path d="M70 110 V70 L100 40 L130 70 V110Z"/><path d="M190 110 V70 L220 40 L250 70 V110Z"/></g>
<path d="M130 110 L130 90 L190 90 L190 110" fill="none" stroke="#3f2a22" stroke-width="2.5"/><path d="M40 110 Q50 70 60 110" fill="#40c057"/></svg>""",
    "kl": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#edf2ff"/><path d="M0 132 H320 V150 H0Z" fill="#adb5bd"/>
<g stroke="#3f2a22" stroke-width="2.5" fill="#dee2e6"><path d="M110 132 V50 L120 20 L130 50 V132Z"/><path d="M170 132 V50 L180 20 L190 50 V132Z"/><rect x="130" y="76" width="40" height="8" fill="#fff"/>
<path d="M250 132 V60" fill="none"/><ellipse cx="250" cy="56" rx="14" ry="8" fill="#fff"/></g><path d="M250 132 V64" stroke="#3f2a22" stroke-width="5"/></svg>""",
    "phuket": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#e7f5ff"/><path d="M0 100 H320 V150 H0Z" fill="#3bc9db"/>
<g stroke="#3f2a22" stroke-width="2.5" fill="#69db7c"><path d="M40 100 Q60 20 90 40 Q110 60 120 100Z"/><path d="M220 100 Q236 40 260 44 Q284 60 290 100Z"/></g>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M130 112 Q170 126 214 112 L206 122 Q170 132 138 122Z" fill="#e8590c"/></g><path d="M200 112 V92" stroke="#3f2a22" stroke-width="2.5"/></svg>""",
    "jeju": """<svg viewBox="0 0 320 150" aria-hidden="true"><rect width="320" height="150" fill="#fff9db"/><circle cx="160" cy="34" r="14" fill="#ff922b"/><path d="M0 116 H320 V150 H0Z" fill="#4dabf7"/>
<g stroke="#3f2a22" stroke-width="2.5"><path d="M80 116 Q100 56 160 56 Q220 56 240 116Z" fill="#8ce99a"/><path d="M130 60 Q160 70 190 60" fill="none"/></g>
<g stroke="#3f2a22" stroke-width="2.5" fill="#adb5bd"><ellipse cx="44" cy="116" rx="12" ry="20"/></g><circle cx="40" cy="108" r="2" fill="#3f2a22"/><circle cx="48" cy="108" r="2" fill="#3f2a22"/></svg>""",
}


def load():
    return json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"guides": []}


DEALS = ROOT / "tools_data" / "travel_deals.json"


def load_deals() -> dict:
    return json.loads(DEALS.read_text(encoding="utf-8")) if DEALS.exists() else {"dests": {}}


def deal_rows(items) -> str:
    out = []
    for d in items:
        note = f'<p>{e(d["notes"][0])}</p>' if d.get("notes") else ""
        out.append(f'<a class="tdeal" href="{e(d["link"])}" target="_blank" rel="noopener nofollow">'
                   f'<span class="ag">{e(d["agency"])}</span><div><b>{e(d["title"])}</b>{note}</div>'
                   f'<small>{e(d["dest"])}・{e(d["date"])}</small></a>')
    return "".join(out)


def stat(label, value):
    return f'<div class="st"><small>{e(label)}</small><b>{e(value)}</b></div>'


def index_page(head, foot, T, data) -> str:
    rel = "../"
    deals = load_deals()
    allx = [d for v in deals.get("dests", {}).values() for d in v]
    allx.sort(key=lambda d: d["date"], reverse=True)
    latest_block = (f'<section class="tdeals"><h2>✈️ {T("旅行社最新優惠", "Latest agency deals")}'
                    f'<small>{T("每天自動整理近 30 天的旅行社與旅遊平台方案", "Auto-collected daily")}</small></h2>'
                    f'{deal_rows(allx[:10])}</section>') if allx else ""
    countries = sorted({g["country"] for g in data["guides"]})
    chips = f'<button class="chip on" data-c="">{T("全部", "All")}</button>' + "".join(
        f'<button class="chip" data-c="{e(c)}">{e(c)}</button>' for c in countries)
    cards = "".join(f"""<a class="guide" href="{g['slug']}/" data-c="{e(g['country'])}">
<div class="gart">{ART.get(g['art'], '')}</div><div class="gbd"><small>{e(g['region'])}</small><h2>{e(g['title'])}</h2>
<p>{e(g['summary'])}</p><div class="gtags">{''.join(f'<span>{e(t)}</span>' for t in g['tags'])}</div>
<div class="gstats">{stat('建議天數', g['days'])}{stat('票券價格', g['pass'])}</div>
<div class="gfoot">{T("查看旅遊攻略", "Read guide")}<span>→</span></div></div></a>""" for g in data["guides"])
    return head("旅遊攻略｜每日好康懶人包", rel, "票券怎麼用最划算的旅遊攻略") + f"""
<section class="page-h"><h1>{T("旅遊攻略", "Travel Guides")}</h1><p>{T("票券怎麼買、景點怎麼排，把錢花在刀口上。", "Which passes to buy and how to route your day.")}</p></section>
<div class="chips">{chips}</div><p class="note">共 {len(data['guides'])} 篇攻略</p>
<div class="guides">{cards}</div>
{latest_block}
<script>
document.querySelectorAll('.chip').forEach(function(b){{b.onclick=function(){{
document.querySelectorAll('.chip').forEach(function(x){{x.classList.remove('on')}});b.classList.add('on');
document.querySelectorAll('.guide').forEach(function(g){{g.style.display=(!b.dataset.c||g.dataset.c===b.dataset.c)?'':'none'}});}}}});
</script>""" + foot(rel)


def guide_page(head, foot, T, g, updated) -> str:
    rel = "../../"
    plan = "".join(f'<li><span class="pt">{e(p["t"])}</span><div><b>{e(p["n"])}</b><p>{e(p["d"])}</p></div></li>' for p in g["plan"])
    tips = "".join(f"<li>{e(t)}</li>" for t in g["tips"])
    return head(f"{g['title']}｜旅遊攻略", rel, g["summary"]) + f"""
<nav class="pager"><a class="pg" href="../">‹ {T("旅遊攻略", "Travel Guides")}</a><span></span><span></span></nav>
<article class="gpage"><div class="gart big">{ART.get(g['art'], '')}</div>
<small class="greg">{e(g['region'])}</small><h1>{e(g['title'])}</h1><p class="lead">{e(g['summary'])}</p>
<div class="gstats">{stat('建議天數', g['days'])}{stat('票券價格', g['pass'])}{stat(g["stat3"][0], g["stat3"][1])}</div>
<h2>{T("行程怎麼排", "Suggested route")}</h2><ol class="plan">{plan}</ol>
<h2>{T("出發前提醒", "Before you go")}</h2><ul class="tips">{tips}</ul>
<h2>{T("旅行社方案比一比", "Agency packages")}</h2>
<p class="note">{T("近 30 天旅行社、旅遊平台針對這個目的地的優惠，每天自動更新。跟團或機加酒有時比自由行划算，可以一起比較。", "Recent agency offers for this destination, updated daily.")}</p>
<div class="tdeals">{deal_rows(load_deals().get("dests", {}).get(g["art"], [])) or '<p class="empty">近 30 天還沒找到這個目的地的旅行社優惠。</p>'}</div>
{f'<a class="tbtn" href="{g["tool"]}">{T("用試算工具算算看", "Try the calculator")} ↗</a>' if "tools/pass" in g["tool"] else ''}
<p class="fine">本文依官方與旅遊平台公開資訊整理（整理日 {e(updated)}），票價與營業時間以官方公告為準。</p></article>""" + foot(rel)


def build(write, docs: pathlib.Path, head, foot, T):
    data = load()
    if not data["guides"]:
        return
    write(docs / "travel" / "index.html", index_page(head, foot, T, data))
    for g in data["guides"]:
        write(docs / "travel" / g["slug"] / "index.html", guide_page(head, foot, T, g, data["updated"]))
