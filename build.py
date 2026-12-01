#!/usr/bin/env python3
"""Static site generator for the Fullo site. No dependencies. Run: python3 build.py"""
import csv, json, html, os, re, shutil, unicodedata, datetime
from decimal import Decimal, ROUND_HALF_UP

SITE = "https://yondaime0.github.io/fullo-site"   # change when the site moves to its own domain
GSC = ""                                           # Google Search Console verification token (optional)
CONTACT = os.environ.get("FULLO_CONTACT", "")      # optional contact address shown in the footer
PLAY = "https://play.google.com/store/apps/details?id=app.fullo"
V = "3"                                            # bump to bust the CSS/JS cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = re.sub(r"^https?://[^/]+", "", SITE)        # "/fullo-site" or ""
TODAY = datetime.date.today().isoformat()

LANGS = {
    "uk": dict(prefix="", calc="kalkulyator-kaloriy", food="kaloriynist", hl="uk", dec=",", th=" ", shots="uk", loc="uk_UA"),
    "en": dict(prefix="en", calc="calorie-calculator", food="calories", hl="en", dec=".", th=",", shots="en", loc="en_US"),
    "de": dict(prefix="de", calc="kalorienrechner", food="kalorien", hl="de", dec=",", th=".", shots="en", loc="de_DE"),
    "pl": dict(prefix="pl", calc="kalkulator-kalorii", food="kalorie", hl="pl", dec=",", th=" ", shots="en", loc="pl_PL"),
    "es": dict(prefix="es", calc="calculadora-de-calorias", food="calorias", hl="es", dec=",", th="", shots="en", loc="es_ES"),
    "fr": dict(prefix="fr", calc="calculateur-de-calories", food="calories", hl="fr", dec=",", th=" ", shots="en", loc="fr_FR"),
    "it": dict(prefix="it", calc="calcolatore-calorie", food="calorie", hl="it", dec=",", th="", shots="en", loc="it_IT"),
    "pt": dict(prefix="pt", calc="calculadora-de-calorias", food="calorias", hl="pt-BR", dec=",", th=".", shots="en", loc="pt_BR"),
}
XDEFAULT = "en"
POPULAR = ["buckwheat", "oats_dry", "rice_white_dry", "chicken_breast_raw", "egg", "cottage_cheese", "banana", "avocado"]
T = {l: json.load(open(os.path.join(HERE, "src/i18n", l + ".json"), encoding="utf-8")) for l in LANGS}

e = lambda s: html.escape(str(s), quote=True)

UK = dict(zip("абвгґдежзийклмнопрстуфхцчшщьюяєії", ["a","b","v","h","g","d","e","zh","z","y","i","k","l","m","n","o","p","r","s","t","u","f","kh","ts","ch","sh","shch","","iu","ia","ie","i","i"]))
def slugify(s):
    s = s.lower().replace("ß", "ss").replace("ł", "l").replace("ø", "o").replace("æ", "ae").replace("œ", "oe")
    s = "".join(UK.get(ch, ch) for ch in s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def num(l, x, d=1):
    s = str(Decimal(str(x)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
    if "." in s: s = s.rstrip("0").rstrip(".")
    return s.replace(".", LANGS[l]["dec"])
def integer(l, n):
    n = int(Decimal(str(n)).quantize(Decimal(1), rounding=ROUND_HALF_UP)); th = LANGS[l]["th"]
    return f"{n:,}".replace(",", th) if th else str(n)

# ---------- data ----------
names = {}
for line in open(os.path.join(HERE, "src/names.tsv"), encoding="utf-8"):
    p = line.rstrip("\n").split("|")
    names[p[0]] = dict(zip(["de", "pl", "es", "fr", "it", "pt"], p[1:]))
FOODS = []
for r in csv.DictReader(open(os.path.join(HERE, "src/foods.csv"), encoding="utf-8")):
    ports = [(p["label_uk"], float(p["grams"])) for p in json.loads(r["portions"] or "[]") if float(p["grams"]) > 0]
    FOODS.append(dict(id=r["slug"], cat=r["category"], kcal=float(r["kcal_100"]), p=float(r["protein_100"]), f=float(r["fat_100"]), c=float(r["carbs_100"]),
                      ports=ports, aka=[a for a in r["aliases_uk"].split("|") if a],
                      name=dict(uk=r["name_uk"], en=r["name_en"], **names[r["slug"]])))
BYID = {f["id"]: f for f in FOODS}
SLUG = {}
for l in LANGS:
    seen = set()
    for f in FOODS:
        s = slugify(f["name"][l]) or f["id"].replace("_", "-")
        if s in seen: s = s + "-" + f["id"].replace("_", "-")
        seen.add(s); SLUG[(l, f["id"])] = s
CATS = list(dict.fromkeys(f["cat"] for f in FOODS))

# ---------- urls ----------
def home(l): return ROOT + ("/" + LANGS[l]["prefix"] if LANGS[l]["prefix"] else "") + "/"
def calc(l): return home(l) + LANGS[l]["calc"] + "/"
def table(l): return home(l) + LANGS[l]["food"] + "/"
def food(l, fid): return table(l) + SLUG[(l, fid)] + "/"
def absu(u): return SITE + u[len(ROOT):]
def play(l, where): return f"{PLAY}&hl={LANGS[l]['hl']}&referrer=utm_source%3Dsite%26utm_medium%3D{where}%26utm_campaign%3D{l}"
def legal(l, page): return f"{ROOT}/{page}.html" + ("#uk" if l == "uk" else "")
def img(name): return f"{ROOT}/assets/img/{name}"
def plabel(l, lab): return lab if l == "uk" else T[l]["ports"].get(lab, lab)

WRITTEN = []
def write(url, content):
    path = os.path.join(HERE, url[len(ROOT):].lstrip("/"), "index.html") if url.endswith("/") else os.path.join(HERE, url[len(ROOT):].lstrip("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(content)

def ld(obj): return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
def faq_ld(items): return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}
def crumbs_ld(items): return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": absu(u)} for i, (n, u) in enumerate(items)]}

GP_ICON = '<svg width="22" height="24" viewBox="0 0 22 24" aria-hidden="true"><path d="M2 2 20 12 2 22Z" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/></svg>'
def gp(l, where): return f'<a class="gp" href="{e(play(l, where))}" rel="noopener">{GP_ICON}<span><small>{e(T[l]["gp_small"])}</small><b>Google Play</b></span></a>'

def page(l, url, alts, title, desc, body, lds, current="", js=False, og="website"):
    t = T[l]
    if url != home(l) and len(title) <= 52: title += " | Fullo"
    head = [
        '<!doctype html>', f'<html lang="{l}">', '<head>', '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>{e(title)}</title>', f'<meta name="description" content="{e(desc)}">',
        f'<link rel="canonical" href="{absu(url)}">',
    ]
    head += [f'<link rel="alternate" hreflang="{k}" href="{absu(alts[k])}">' for k in LANGS]
    head += [f'<link rel="alternate" hreflang="x-default" href="{absu(alts[XDEFAULT])}">',
        f'<meta property="og:type" content="{og}">', '<meta property="og:site_name" content="Fullo">',
        f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{absu(url)}">', f'<meta property="og:locale" content="{LANGS[l]["loc"]}">',
        f'<meta property="og:image" content="{SITE}/assets/img/og-{LANGS[l]["shots"]}.jpg">',
        '<meta property="og:image:width" content="1024">', '<meta property="og:image:height" content="500">',
        '<meta name="twitter:card" content="summary_large_image">', '<meta name="theme-color" content="#22B35E">',
        f'<link rel="icon" type="image/png" href="{img("favicon.png")}">', f'<link rel="apple-touch-icon" href="{img("icon-192.png")}">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">', '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500;600;700;800&amp;display=swap">',
        f'<link rel="stylesheet" href="{ROOT}/assets/site.css?v={V}">']
    if GSC: head.append(f'<meta name="google-site-verification" content="{GSC}">')
    head.append(f'<script defer src="{ROOT}/assets/app.js?v={V}"></script>')
    head += [ld(x) for x in lds] + ['</head>', '<body>']
    cur = lambda k: ' aria-current="page"' if current == k else ""
    header = f'''<a class="skip" href="#main">↓</a>
<header class="wrap top">
<a class="brand" href="{home(l)}"><img src="{img("icon-96.webp")}" alt="" width="40" height="40">Fullo</a>
<nav class="nav" aria-label="Menu">
<a href="{calc(l)}"{cur("calc")}>{e(t["nav_calc"])}</a>
<a href="{table(l)}"{cur("table")}>{e(t["nav_table"])}</a>
<a class="x" href="{home(l)}#faq">{e(t["nav_faq"])}</a>
<a class="x" href="#langs">{e(t["lang_name"])}</a>
<a class="btn" href="{e(play(l, "header"))}" rel="noopener">{e(t["download"])}</a>
</nav>
</header>'''
    langs = "".join(f'<a href="{alts[k]}" hreflang="{k}" lang="{k}">{e(T[k]["lang_name"])}</a>' for k in LANGS)
    contact = f'\n<a href="mailto:{e(CONTACT)}">{e(CONTACT)}</a>' if CONTACT else ""
    footer = f'''<footer>
<div class="wrap">
<div class="foot">
<div><b>Fullo</b><span>{e(t["disclaimer"])}</span></div>
<nav aria-label="Footer">
<a href="{calc(l)}">{e(t["nav_calc"])}</a>
<a href="{table(l)}">{e(t["nav_table"])}</a>
<a href="{legal(l, "privacy")}">{e(t["privacy"])}</a>
<a href="{legal(l, "terms")}">{e(t["terms"])}</a>
<a href="{legal(l, "delete-account")}">{e(t["delete"])}</a>{contact}
</nav>
</div>
<div class="langs" id="langs"><span>{e(t["lang_label"])}:</span>{langs}</div>
</div>
</footer>
</body>
</html>
'''
    write(url, "\n".join(head) + "\n" + header + "\n" + body + "\n" + footer)
    WRITTEN.append(url)

def food_rows(l, ids):
    out = []
    for fid in ids:
        f = BYID[fid]
        out.append(f'<tr><td><a href="{food(l, fid)}">{e(f["name"][l])}</a></td><td class="k">{num(l, f["kcal"], 0)}</td><td>{num(l, f["p"])}</td><td>{num(l, f["f"])}</td><td>{num(l, f["c"])}</td></tr>')
    return "\n".join(out)
def thead(l, first):
    t = T[l]
    d = lambda c: f'<span class="dot" style="background:{c}"></span>'
    return f'<thead><tr><th>{e(first)}</th><th>{e(t["kcal"])}</th><th>{d("#FF8A1F")}{e(t["protein"])}, {t["g"]}</th><th>{d("#F0436B")}{e(t["fat"])}, {t["g"]}</th><th>{d("#22B35E")}{e(t["carbs"])}, {t["g"]}</th></tr></thead>'
def faq_html(items, open_=False):
    return "\n".join(f'<details{" open" if open_ else ""}><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in items)

# ---------- home ----------
def build_home(l):
    t = T[l]; s = LANGS[l]["shots"]; dot = lambda c: f'<span class="dot" style="background:{c}"></span>'
    row = lambda c, name, a, b: f'<div><span class="l">{dot(c)}{e(name)}</span><span><b>{a}</b> <span class="l">/ {b} {t["g"]}</span></span></div>'
    cards = [
        ("#E3F7EA", f'<div class="l"><b>{e(t["i_left"])}</b><span>{e(t["i_of"])}</span></div><div style="justify-content:flex-start;align-items:baseline;gap:6px"><b style="font-size:36px;font-weight:800;letter-spacing:-.03em;line-height:1">581</b><b class="l">{t["kcal"]}</b></div><div class="bar" style="gap:4px"><span style="flex:22;background:#FF8A1F"></span><span style="flex:15;background:#F0436B"></span><span style="flex:38;background:#22B35E"></span><span style="flex:22;background:#ECEFED"></span></div>', "f1"),
        ("#FFF0E0", f'<span class="bc"></span><div><b>{e(t["i_yogurt"])}</b><b style="color:#A35200;white-space:nowrap">66 {t["kcal"]}</b></div>', "f2"),
        ("#FFE6EC", row("#FF8A1F", t["protein"], 71, 139) + row("#F0436B", t["fat"], 39, 62) + row("#22B35E", t["carbs"], 195, 185), "f3"),
        ("#EEEAFE", f'<svg viewBox="0 0 260 64" style="width:100%;height:64px;display:block"><g fill="#CFC6FA"><circle cx="8" cy="14" r="3"/><circle cx="34" cy="22" r="3"/><circle cx="60" cy="12" r="3"/><circle cx="86" cy="28" r="3"/><circle cx="112" cy="24" r="3"/><circle cx="138" cy="38" r="3"/><circle cx="164" cy="30" r="3"/><circle cx="190" cy="46" r="3"/><circle cx="216" cy="40" r="3"/><circle cx="244" cy="52" r="3"/></g><path d="M8 14C60 16 100 26 138 33S210 46 244 50" class="ln" pathLength="1" fill="none" stroke="#6E56F0" stroke-width="3" stroke-linecap="round"/></svg><div><span class="l">{e(t["i_trend"])}</span><b style="color:#4A36C4">{e(t["i_trend_v"])}</b></div>', "f4"),
        ("#E3F1FF", '<span class="gl">' + '<span class="on"></span>' * 5 + '<span></span>' * 3 + f'</span><div><span class="l">{e(t["i_water"])}</span><span><b style="color:#1D5FAE">{e(t["i_water_n"])}</b> <span class="l">{e(t["i_water_v"])}</span></span></div>', "f5"),
        ("#FFF5CC", f'<div><span class="l">{e(t["i_steps"])}</span><b>{e(t["i_steps_v"])}</b></div><div><span class="l">{e(t["i_workout"])}</span><b>{e(t["i_workout_v"])}</b></div><div style="border-top:1px solid #EEF0EF;padding-top:10px"><span class="l">{e(t["i_added"])}</span><b style="color:#136C3A">+210 {t["kcal"]}</b></div>', "f6"),
    ]
    cards_html = "\n".join(f'<article class="card" style="background:{bg}"><div class="ill" aria-hidden="true">{ill}</div><h3>{e(t[k + "h"])}</h3><p>{e(t[k + "p"])}</p></article>' for bg, ill, k in cards)
    body = f'''<main id="main">
<section class="wrap hero">
<div class="hero-t">
<span class="badge">{e(t["badge"])}</span>
<h1>{e(t["h1"])}</h1>
<p class="lead">{e(t["lead"])}</p>
<div class="row">{gp(l, "hero")}<a class="ghost" href="{calc(l)}">{e(t["cta_calc"])}</a></div>
<ul class="ticks"><li>{e(t["tick1"])}</li><li>{e(t["tick2"])}</li><li>{e(t["tick3"])}</li></ul>
</div>
<div class="hero-v">
<img src="{img(f"today-{s}.webp")}" alt="{e(t["alt_today"])}" width="720" height="909" fetchpriority="high">
<div class="chip chip1" aria-hidden="true"><i></i><span>{e(t["chip_food"])}<small>{e(t["chip_meta"])}</small></span><b>166</b></div>
<div class="chip chip2" aria-hidden="true"><svg width="14" height="18" viewBox="0 0 14 18"><path d="M7 1C8 5 13 7 13 12A6 6 0 0 1 1 12C1 9 3 8 4 6 5 8 6 8 7 1Z" fill="#FF7A1A"/></svg>{e(t["chip_streak"])}</div>
</div>
</section>
<section class="wrap sec">
<div class="teaser">
<div><h2>{e(t["t_h"])}</h2><p>{e(t["t_p"])}</p></div>
<div class="ex">
<span class="sm dim">{e(t["t_ex"])}</span>
<div class="kc"><span class="big">{integer(l, 1650)}</span><span class="dim" style="font-size:18px">{e(t["t_perday"])}</span></div>
<div class="bar" aria-hidden="true"><span style="flex:520;background:#FF8A1F"></span><span style="flex:459;background:#F0436B"></span><span style="flex:672;background:#22B35E"></span></div>
<div class="row dim" style="gap:6px 16px;font-size:15px"><span>{e(t["protein"])} <b style="color:#fff">130 {t["g"]}</b></span><span>{e(t["fat"])} <b style="color:#fff">51 {t["g"]}</b></span><span>{e(t["carbs"])} <b style="color:#fff">168 {t["g"]}</b></span></div>
<a class="cta-g" href="{calc(l)}">{e(t["t_btn"])}</a>
</div>
</div>
</section>
<section class="wrap sec">
<div class="head"><h2>{e(t["f_h"])}</h2><p>{e(t["f_p"])}</p></div>
<div class="grid">
{cards_html}
</div>
</section>
<section class="white">
<div class="wrap how">
<div class="shots">
<div style="background:#FFF1E2"><img src="{img(f"search-{s}.webp")}" alt="{e(t["alt_search"])}" width="480" height="641" loading="lazy"></div>
<div style="background:#FDE8EF"><img src="{img(f"progress-{s}.webp")}" alt="{e(t["alt_progress"])}" width="480" height="641" loading="lazy"></div>
</div>
<div class="steps">
<h2>{e(t["how_h"])}</h2>
<ol>
<li><div><h3>{e(t["s1h"])}</h3><p>{e(t["s1p"])}</p></div></li>
<li><div><h3>{e(t["s2h"])}</h3><p>{e(t["s2p"])}</p></div></li>
<li><div><h3>{e(t["s3h"])}</h3><p>{e(t["s3p"])}</p></div></li>
</ol>
</div>
</div>
</section>
<section class="wrap" style="padding-top:80px;padding-bottom:80px">
<div class="between"><div class="head"><h2>{e(t["tb_h"])}</h2><p>{e(t["tb_p"])}</p></div><a href="{table(l)}" style="font-weight:600">{e(t["tb_all"])}</a></div>
<div class="tw"><table>{thead(l, t["th_product"])}<tbody>
{food_rows(l, POPULAR)}
</tbody></table></div>
</section>
<section class="white" id="faq">
<div class="wrap"><div class="faq"><h2>{e(t["faq_h"])}</h2>
{faq_html(t["faq"])}
</div></div>
</section>
<section class="wrap" style="padding-top:80px;padding-bottom:80px">
<div class="final">
<div><img src="{img("icon-192.png")}" alt="" width="72" height="72" loading="lazy"><div><h2>{e(t["cta_h"])}</h2><p>{e(t["cta_p"])}</p></div></div>
{gp(l, "footer_cta")}
</div>
</section>
</main>'''
    app = {"@context": "https://schema.org", "@type": "MobileApplication", "name": "Fullo", "operatingSystem": "Android", "applicationCategory": "HealthApplication",
           "description": t["h_desc"], "url": absu(home(l)), "installUrl": PLAY, "image": SITE + "/assets/img/icon-192.png", "inLanguage": ["en", "uk"],
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    site = {"@context": "https://schema.org", "@type": "WebSite", "name": "Fullo", "url": absu(home(l)), "inLanguage": l}
    page(l, home(l), {k: home(k) for k in LANGS}, t["h_title"], t["h_desc"], body, [app, site, faq_ld(t["faq"])])

# ---------- calculator ----------
def build_calc(l):
    t = T[l]
    opt = lambda k, v, lab, on=False, hint="": f'<button type="button" class="opt" data-k="{k}" data-v="{v}" aria-pressed="{"true" if on else "false"}">{e(lab)}{f"<small>{e(hint)}</small>" if hint else ""}</button>'
    tile = lambda c, name, i, v: f'<div class="tile"><small><span class="dot" style="background:{c}"></span>{e(name)}</small><b><span id="{i}">{v}</span> {t["g"]}</b></div>'
    body = f'''<main class="wrap page" id="main">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{home(l)}">{e(t["home"])}</a> / {e(t["nav_calc"])}</nav>
<div><h1>{e(t["c_h1"])}</h1><p class="lead">{e(t["c_lead"])}</p></div>
<div class="two" id="calc" data-n-lose="{e(t["n_lose"])}" data-n-keep="{e(t["n_keep"])}" data-n-gain="{e(t["n_gain"])}">
<form class="panel" onsubmit="return false">
<fieldset><legend>{e(t["sex"])}</legend><div class="opts">{opt("sex", "f", t["female"], True)}{opt("sex", "m", t["male"])}</div></fieldset>
<div class="f3">
<label>{e(t["age"])}<input id="age" type="number" inputmode="numeric" min="14" max="90" value="30"></label>
<label>{e(t["height"])}<input id="height" type="number" inputmode="numeric" min="120" max="230" value="168"></label>
<label>{e(t["weight"])}<input id="weight" type="number" inputmode="decimal" min="35" max="250" value="72"></label>
</div>
<fieldset><legend>{e(t["activity"])}</legend><div class="opts g2">{opt("act", "1.2", t["a1"], False, t["a1h"])}{opt("act", "1.375", t["a2"], True, t["a2h"])}{opt("act", "1.55", t["a3"], False, t["a3h"])}{opt("act", "1.725", t["a4"], False, t["a4h"])}</div></fieldset>
<fieldset><legend>{e(t["goal"])}</legend><div class="opts">{opt("goal", "lose", t["lose"], True)}{opt("goal", "keep", t["keep"])}{opt("goal", "gain", t["gain"])}</div></fieldset>
</form>
<section class="res" aria-live="polite">
<h2>{e(t["res_h"])}</h2>
<div class="kc"><span class="big" id="r-kcal">{integer(l, 1650)}</span><span class="dim">{t["kcal"]}</span></div>
<p class="dim" id="r-note" style="font-size:16px">{e(t["n_lose"])}</p>
<div class="bar" style="height:10px" aria-hidden="true"><span id="b-p" style="flex:520;background:#FF8A1F"></span><span id="b-f" style="flex:459;background:#F0436B"></span><span id="b-c" style="flex:672;background:#22B35E"></span></div>
<div class="tiles">{tile("#FF8A1F", t["protein"], "r-p", 130)}{tile("#F0436B", t["fat"], "r-f", 51)}{tile("#22B35E", t["carbs"], "r-c", 168)}</div>
<div class="kv"><div><span>{e(t["bmr"])}</span><b><span id="r-bmr">{integer(l, 1459)}</span> {t["kcal"]}</b></div><div><span>{e(t["tdee"])}</span><b><span id="r-tdee">{integer(l, 2006)}</span> {t["kcal"]}</b></div></div>
<a class="cta-g" href="{e(play(l, "calc_result"))}" rel="noopener">{e(t["res_cta"])}</a>
</section>
</div>
<section class="prose">
<h2>{e(t["ch_h"])}</h2><p>{e(t["ch_p1"])}</p><p>{e(t["ch_p2"])}</p>
<h3>{e(t["ch_h3"])}</h3><p>{e(t["ch_p3"])}</p>
</section>
<section class="prose"><h2>{e(t["faq_h"])}</h2>
{faq_html(t["c_faq"], True)}
</section>
<section><h2 style="font-size:26px;margin-bottom:16px">{e(t["useful"])}</h2>
<div class="pills"><a class="pill" href="{table(l)}">{e(t["tb_h"])}</a><a class="pill v" href="{home(l)}">Fullo: {e(t["f1h"])}</a></div></section>
<p class="sm" style="max-width:760px">{e(t["disclaimer"])}</p>
</main>'''
    app = {"@context": "https://schema.org", "@type": "WebApplication", "name": t["c_h1"], "url": absu(calc(l)), "applicationCategory": "HealthApplication", "operatingSystem": "Any",
           "description": t["c_desc"], "inLanguage": l, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    page(l, calc(l), {k: calc(k) for k in LANGS}, t["c_title"], t["c_desc"], body,
         [app, crumbs_ld([(t["home"], home(l)), (t["nav_calc"], calc(l))]), faq_ld(t["c_faq"])], current="calc", js=True)

# ---------- food table ----------
def build_table(l):
    t = T[l]; n = len(FOODS)
    chips = "".join(f'<a href="#{slugify(t["cats"][c])}">{e(t["cats"][c])}</a>' for c in CATS)
    secs = []
    for c in CATS:
        ids = [f["id"] for f in FOODS if f["cat"] == c]
        secs.append(f'<section class="cat" id="{slugify(t["cats"][c])}"><h2>{e(t["cats"][c])}</h2><div class="tw"><table>{thead(l, t["th_product"])}<tbody>\n{food_rows(l, ids)}\n</tbody></table></div></section>')
    body = f'''<main class="wrap page" id="main">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{home(l)}">{e(t["home"])}</a> / {e(t["nav_table"])}</nav>
<div><h1>{e(t["x_h1"])}</h1><p class="lead">{e(t["x_lead"].format(n=n))}</p></div>
<nav class="cats" aria-label="{e(t["nav_table"])}">{chips}</nav>
{chr(10).join(secs)}
<div class="pills"><a class="pill" href="{calc(l)}">{e(t["nav_calc"])}</a></div>
<p class="sm" style="max-width:760px">{e(t["fd_note"])}</p>
</main>'''
    page(l, table(l), {k: table(k) for k in LANGS}, t["x_title"], t["x_desc"].format(n=n), body,
         [crumbs_ld([(t["home"], home(l)), (t["nav_table"], table(l))])], current="table")

# ---------- food page ----------
def build_food(l, f):
    t = T[l]; name = f["name"][l]; g = t["g"]
    kcal, p, fa, c = f["kcal"], f["p"], f["f"], f["c"]
    v = dict(name=name, kcal=num(l, kcal, 0), p=num(l, p), f=num(l, fa), c=num(l, c))
    presets = []
    for lab, gr in f["ports"]:
        if all(abs(gr - x[1]) > 0.01 for x in presets): presets.append((plabel(l, lab), gr))
    if all(abs(x[1] - 100) > 0.01 for x in presets): presets.append((f"100 {g}", 100.0))
    main_p = next((x for x in presets if abs(x[1] - 100) > 0.01), None)
    dg = main_p[1] if main_p else 100.0
    k = dg / 100
    gs = lambda x: num(l, x, 0) if abs(x - round(x)) < 0.01 else num(l, x)
    is100 = lambda lab: lab.startswith("100")
    btn = lambda lab, gr: f'<button type="button" class="opt" data-g="{gs(gr).replace(",", ".")}" aria-pressed="{"true" if gr == dg else "false"}">{e(lab) if is100(lab) else e(lab) + " · " + gs(gr) + " " + g}</button>'
    mk = p * 4 + fa * 9 + c * 4
    wp, wf, wc = (round(p * 4 / mk * 100), round(fa * 9 / mk * 100), round(c * 4 / mk * 100)) if mk > 0 else (0, 0, 0)
    mrow = lambda col, lab, i, val, w, wid: f'<div><div><span class="dim"><span class="dot" style="background:{col}"></span>{e(lab)}</span><b><span id="{i}">{num(l, val * k)}</span> {g}</b></div><i><u id="{wid}" style="width:{w}%;background:{col}"></u></i></div>'
    prow = "\n".join(f'<tr><td>{e(lab)}</td><td>{gs(gr)} {g}</td><td class="k">{integer(l, kcal * gr / 100)}</td><td>{num(l, p * gr / 100)}</td><td>{num(l, fa * gr / 100)}</td><td>{num(l, c * gr / 100)}</td></tr>' for lab, gr in presets)
    share = ""
    if mk > 1 and f["cat"] != "алкоголь" and kcal > 0:
        share = f'<p class="mut" style="margin-top:16px;max-width:860px">{e(t["share_p"].format(cp=wc, pp=wp, fp=wf, d=num(l, kcal / 20, 0)))}</p>'
    a1 = t["fa1"].format(kcal=v["kcal"], label=main_p[0] if main_p else "", g=gs(dg), pk=integer(l, kcal * k))
    if not main_p: a1 = a1.split(". ")[0] + "."
    faqs = [(t["fq1"].format(name=name), a1), (t["fq2"].format(name=name), t["fa2"].format(**v))]
    same = [x["id"] for x in FOODS if x["cat"] == f["cat"]]
    i = same.index(f["id"])
    sim = [same[(i + d) % len(same)] for d in (1, 2, 3, -1, -2, -3, 4, -4) if len(same) > 1]
    sim = list(dict.fromkeys(x for x in sim if x != f["id"]))[:8]
    if len(sim) < 4:
        sim += [x for x in POPULAR if x != f["id"] and x not in sim][: 6 - len(sim)]
    sim_html = "".join(f'<a href="{food(l, x)}">{e(BYID[x]["name"][l])}<span><b>{num(l, BYID[x]["kcal"], 0)}</b> {t["kcal"]}</span></a>' for x in sim)
    cat_name = t["cats"][f["cat"]]; cat_url = table(l) + "#" + slugify(cat_name)
    aka = f'<p class="sm" style="margin-top:8px">{e(t["aka"])}: {e(", ".join(f["aka"]))}</p>' if l == "uk" and f["aka"] else ""
    body = f'''<main class="wrap page" id="main">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{home(l)}">{e(t["home"])}</a> / <a href="{table(l)}">{e(t["nav_table"])}</a> / <a href="{cat_url}">{e(cat_name)}</a> / {e(name)}</nav>
<div><h1>{e(t["fd_h1"].format(**v))}</h1><p class="lead">{e(t["fd_lead"].format(**v))}</p>{aka}</div>
<div class="two" id="food" data-kcal="{kcal}" data-p="{p}" data-f="{fa}" data-c="{c}">
<section class="panel">
<h2 style="font-size:22px;letter-spacing:0">{e(t["per100"])}</h2>
<div class="kc"><span class="big">{v["kcal"]}</span><span class="mut">{t["kcal"]}</span></div>
<div class="tiles"><div class="tile" style="background:#FFF0E0"><small style="color:#A35200">{e(t["protein"])}</small><b>{v["p"]} {g}</b></div><div class="tile" style="background:#FFE6EC"><small style="color:#A3203F">{e(t["fat"])}</small><b>{v["f"]} {g}</b></div><div class="tile" style="background:#E3F7EA"><small style="color:#136C3A">{e(t["carbs"])}</small><b>{v["c"]} {g}</b></div></div>
<div style="border-top:1px solid #EEF0EF;padding-top:24px"><label class="lbl" for="grams">{e(t["port_q"])}</label>
<div class="gin"><input id="grams" type="number" inputmode="decimal" min="0" max="5000" value="{gs(dg).replace(",", ".")}">{"".join(btn(a, b) for a, b in presets)}</div></div>
</section>
<section class="res" aria-live="polite">
<h2>{e(t["port_h"])} <span id="p-g">{gs(dg)}</span> {g}</h2>
<div class="kc"><span class="big" id="p-kcal">{integer(l, kcal * k)}</span><span class="dim">{t["kcal"]}</span></div>
<div class="mb">{mrow("#FF8A1F", t["protein"], "p-p", p, wp, "w-p")}{mrow("#F0436B", t["fat"], "p-f", fa, wf, "w-f")}{mrow("#22B35E", t["carbs"], "p-c", c, wc, "w-c")}</div>
<a class="cta-g" href="{e(play(l, "food"))}" rel="noopener">{e(t["fd_cta"])}</a>
<p class="sm dim">{e(t["fd_cta_note"])}</p>
</section>
</div>
<section><h2 style="font-size:26px;margin-bottom:16px">{e(t["pt_h"])}</h2>
<div class="tw"><table>{thead(l, t["th_portion"]).replace("</th><th>", f"</th><th>{e(t['th_weight'])}</th><th>", 1)}<tbody>
{prow}
</tbody></table></div>{share}</section>
<section class="prose"><h2>{e(t["faq_h"])}</h2>
{faq_html(faqs, True)}
</section>
<section><h2 style="font-size:26px;margin-bottom:16px">{e(t["similar_h"])}</h2>
<div class="sim">{sim_html}</div>
<div class="pills" style="margin-top:20px"><a class="pill" href="{calc(l)}">{e(t["nav_calc"])}</a><a class="pill v" href="{cat_url}">{e(cat_name)}</a></div></section>
<p class="sm" style="max-width:760px">{e(t["fd_note"])}</p>
</main>'''
    url = food(l, f["id"])
    page(l, url, {k2: food(k2, f["id"]) for k2 in LANGS}, t["fd_title"].format(**v), t["fd_desc"].format(**v), body,
         [crumbs_ld([(t["home"], home(l)), (t["nav_table"], table(l)), (name, url)]), faq_ld(faqs)], current="table", js=True, og="article")

def main():
    for l in LANGS:   # remove previous output
        for d in ([LANGS[l]["prefix"]] if LANGS[l]["prefix"] else [LANGS[l]["calc"], LANGS[l]["food"]]):
            shutil.rmtree(os.path.join(HERE, d), ignore_errors=True)
    for l in LANGS:
        build_home(l); build_calc(l); build_table(l)
        for f in FOODS: build_food(l, f)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{absu(u)}</loc><lastmod>{TODAY}</lastmod></url>" for u in WRITTEN] + ["</urlset>"]
    open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
    open(os.path.join(HERE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    links = "".join(f'<li><a href="{home(k)}" lang="{k}">{e(T[k]["lang_name"])}</a></li>' for k in LANGS)
    open(os.path.join(HERE, "404.html"), "w", encoding="utf-8").write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>404 | Fullo</title><link rel="stylesheet" href="{ROOT}/assets/site.css?v={V}"></head><body><main class="wrap page"><h1>404</h1><p class="lead">Page not found · Сторінку не знайдено</p><ul>{links}</ul></main></body></html>\n')
    print(len(WRITTEN), "pages")

if __name__ == "__main__":
    main()
