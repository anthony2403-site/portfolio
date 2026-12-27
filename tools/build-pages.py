"""Génère une vraie page par projet (projets/<slug>/index.html), son image d'aperçu de partage
(assets/og/<slug>.jpg, 1200 × 630) et met à jour sitemap.xml.
À relancer après chaque ajout ou modification de projet :  python3 tools/build-pages.py"""
import json, subprocess, re, html, datetime, shutil
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://anthonyjacquinot.fr"
data = json.loads(subprocess.check_output(["node", str(ROOT / "tools/extract-items.js")]))
items, FMTS = data["items"], {f["id"]: f["name"] for f in data["fmts"]}

# visuel d'aperçu choisi à la main quand le premier visuel du projet ne se prête pas au format paysage
OG_PICK = {"breizh-cola": "assets/breizh/banniere.webp", "as-cannes": "assets/ascannes/couverture.webp"}

def first_image(i):
    if i["s"] in OG_PICK: return OG_PICK[i["s"]]
    if i.get("img"): return i["img"]
    if i.get("parts"): return next(u for p in i["parts"] for u in p["set"] if not u.endswith(".mp4"))
    if i.get("img"): return i["img"]
    if i.get("imgs"): return i["imgs"][0]
    if i.get("set"): return i["set"][0]
    return None

def og_image(src, out):
    im = Image.open(ROOT / src.split("?")[0]).convert("RGB")
    W, H = 1200, 630
    bg = im.copy(); r = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * r) + 1, int(bg.height * r) + 1)).crop((0, 0, W, H))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(28))).enhance(.45)
    fg = im.copy(); fg.thumbnail((W - 80, H - 60), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    out.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out, "JPEG", quality=84, optimize=True, progressive=True)

def size(src):
    try:
        with Image.open(ROOT / src.split("?")[0]) as im: return im.size
    except Exception: return None

def clean(t):
    t = re.sub(r"<[^>]+>", "", t or ""); return re.sub(r"\s+", " ", t).strip()

def short(t, n=155):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

E = html.escape

def img_tag(src, alt, eager=False):
    if src.endswith(".mp4"):
        poster = src.replace("assets/", "assets/thumbs/")[:-4] + ".webp"
        return f'<figure class="v"><video src="/{src}" poster="/{poster}" controls muted loop playsinline preload="metadata" aria-label="{E(alt)}"></video></figure>'
    wh = size(src); dims = f' width="{wh[0]}" height="{wh[1]}"' if wh else ""
    dev = " mob" if "mobile-" in src else " tab" if "tablette-" in src else ""
    return f'<figure class="v{dev}"><img src="/{src}" alt="{E(alt)}"{dims} loading="{"eager" if eager else "lazy"}" decoding="async"></figure>'

def gallery(i):
    t = i["t"]
    if i.get("embed"):
        return f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{i["embed"]}" title="{E(t)}" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy"></iframe></div>'
    if i.get("parts"):
        out = []
        for k, p in enumerate(i["parts"]):
            if p.get("embed"):
                out.append(f'<h2>{E(p["n"])}</h2><div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{p["embed"]}" title="{E(t)} · {E(p["n"])}" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy"></iframe></div>')
                continue
            out.append(f'<h2>{E(p["n"])} <small>{len(p["set"])} visuel{"s" if len(p["set"]) > 1 else ""}</small></h2>')
            out.append('<div class="g' + (" tall" if p.get("tall") else "") + (" pages" if p.get("scroll") else "") + '">' +
                       "".join(img_tag(u, f'{t} · {p["n"]} · visuel {n + 1}', eager=(k == 0 and n == 0)) for n, u in enumerate(p["set"])) + "</div>")
        return "".join(out)
    if i.get("imgs"):
        return '<div class="g duo">' + "".join(
            f'<div><span class="tag">version {"AB"[n]}</span>{img_tag(u, f"{t} · version {"AB"[n]}", eager=n == 0)}</div>' for n, u in enumerate(i["imgs"])) + "</div>"
    if i.get("set"):
        return '<div class="g' + (" tall" if i.get("tall") else "") + '">' + "".join(
            img_tag(u, f"{t} · visuel {n + 1}", eager=n == 0) for n, u in enumerate(i["set"])) + "</div>"
    if i.get("img"):
        return '<div class="g one' + (" tall" if i.get("tall") else "") + '">' + img_tag(i["img"], t, eager=True) + "</div>"
    return ""

CSS = """
:root{--paper:#f7f7f4;--ink:#121212;--muted:#5c5c58;--soft:#e8e7e2;--red:#3355ff;--on-red:#fff;
  --f-display:"Archivo","Arial Black",system-ui,sans-serif;--f-body:"Instrument Sans",system-ui,sans-serif;--f-mono:"JetBrains Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--paper:#101010;--ink:#f2f1ec;--muted:#a3a29d;--soft:#1f1f1e;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--f-body);font-size:17px;line-height:1.6}
a{color:inherit}
.wrap{width:min(1040px,100% - 32px);margin-inline:auto}
header{border-bottom:2.5px solid var(--ink);position:sticky;top:0;background:var(--paper);z-index:5}
header .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;padding-block:12px}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;font-family:var(--f-display);font-weight:800;font-size:17px;line-height:.95;letter-spacing:-.02em}
.mark{display:block;width:40px;aspect-ratio:693/644;background:currentColor;-webkit-mask:url(/assets/mark.webp) center/contain no-repeat;mask:url(/assets/mark.webp) center/contain no-repeat}
.btn{display:inline-flex;align-items:center;gap:8px;font-weight:600;font-size:15px;text-decoration:none;border:2.5px solid var(--ink);border-radius:12px;padding:9px 16px;background:none;color:var(--ink)}
.btn.fill{background:var(--ink);color:var(--paper)}
.btn.blue{background:var(--red);border-color:var(--red);color:var(--on-red)}
.nav{display:flex;gap:8px;flex-wrap:wrap}
main{padding-block:40px 64px}
.eyebrow{font-family:var(--f-mono);font-size:13px;color:var(--muted);margin:-6px 0 18px}
h1{font-family:var(--f-display);font-weight:900;font-size:clamp(34px,6vw,64px);line-height:.95;letter-spacing:-.035em;margin:10px 0 18px;text-wrap:balance}
h2{font-family:var(--f-display);font-size:24px;letter-spacing:-.02em;margin:44px 0 14px}
h2 small{font-family:var(--f-mono);font-size:13px;font-weight:400;color:var(--muted);margin-left:6px}
.views{color:var(--red);font-weight:700}
.brief{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px 26px;border-block:2.5px solid var(--ink);padding:16px 0;margin:22px 0}
.brief p{margin:0;font-size:16px;line-height:1.45}
.k{display:block;font-family:var(--f-mono);font-size:12px;color:var(--red);margin-bottom:4px}
.desc{max-width:72ch;color:var(--muted)}
.desc strong{color:var(--ink)}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px;align-items:start}
.g.one{grid-template-columns:minmax(0,760px)}
.g.tall{grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr))}
.g.one.tall{grid-template-columns:minmax(0,460px)}
.g.duo{grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}
.g.pages{grid-template-columns:minmax(0,900px);justify-content:center}
.g.pages .v.tab{width:min(100%,560px);margin-inline:auto}
.g.pages .v.mob{width:min(100%,340px);margin-inline:auto}
figure{margin:0}
.v img,.v video{display:block;width:100%;height:auto;border:2.5px solid var(--ink);border-radius:14px;background:#121212}
.tag{display:inline-block;font-family:var(--f-mono);font-size:12px;background:var(--red);color:var(--on-red);border-radius:6px;padding:2px 8px;margin-bottom:8px}
.video{aspect-ratio:16/9;border:2.5px solid var(--ink);border-radius:14px;overflow:hidden;background:#121212}
.video iframe{width:100%;height:100%;border:0;display:block}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chips span{border:2px solid var(--ink);border-radius:8px;padding:3px 10px;font-size:14px}
.chips.tools span{background:var(--red);border-color:var(--red);color:var(--on-red)}
.meta{display:grid;gap:16px;margin-top:30px}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin-top:34px}
.pn{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:48px;border-top:2.5px solid var(--ink);padding-top:18px}
.pn a{text-decoration:none;display:grid;gap:2px}
.pn a:last-child{text-align:right}
.pn small{font-family:var(--f-mono);font-size:12px;color:var(--muted)}
.pn b{font-family:var(--f-display);font-size:17px;letter-spacing:-.01em}
footer{border-top:2.5px solid var(--ink);padding-block:22px;font-size:14px;color:var(--muted)}
footer .wrap{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
:focus-visible{outline:3px solid var(--red);outline-offset:3px}
@media (max-width:560px){header .nav .btn:not(.fill){display:none}}
"""

out_dir = ROOT / "projets"
if out_dir.exists(): shutil.rmtree(out_dir)
urls = []
for n, i in enumerate(items):
    slug = i["s"]; src = first_image(i); t = i["t"]
    og = f"assets/og/{slug}.jpg"
    if src: og_image(src, ROOT / og)
    img_abs = f"{SITE}/{og}" if src else (f"https://i.ytimg.com/vi/{i['embed']}/maxresdefault.jpg" if i.get("embed") else f"{SITE}/assets/og-image.jpg")
    desc_txt = clean(i.get("desc")); meta = short(desc_txt) or t
    fmts = [i["fmt"]] if not i.get("parts") else list(dict.fromkeys(p["fmt"] for p in i["parts"]))
    fmt_txt = " + ".join(FMTS.get(f, f).lower() for f in fmts)
    eyebrow = ", ".join(x for x in [i.get("client", ""), str(i["y"]) if i.get("y") else "", fmt_txt] if x)
    B = i.get("brief") or {}
    brief = "".join(f'<div><span class="k">{k}</span><p>{E(v)}</p></div>' for k, v in [("la demande", B.get("demande")), ("mon rôle", B.get("role")), ("livré", B.get("livre"))] if v)
    role = i.get("role") if not B.get("role") else None
    views = f'<p class="views">▷ {E(i["views"])} vues sur YouTube</p>' if i.get("views") else ""
    skills = f'<div><span class="k">compétences</span><div class="chips">{"".join(f"<span>{E(x)}</span>" for x in i["skills"])}</div></div>' if i.get("skills") else ""
    tools = f'<div><span class="k">logiciels</span><div class="chips tools">{"".join(f"<span>{E(x)}</span>" for x in i["tools"])}</div></div>' if i.get("tools") else ""
    links = "".join(f'<a class="btn" href="{E(u)}" target="_blank" rel="noopener">{E(l)}</a>' for l, u in (i.get("links") or []))
    prev, nxt = items[n - 1], items[(n + 1) % len(items)]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CreativeWork", "name": t, "description": meta, "url": f"{SITE}/projets/{slug}/", "image": img_abs,
         "inLanguage": "fr", "creator": {"@type": "Person", "@id": f"{SITE}/#me", "name": "Anthony Jacquinot", "url": f"{SITE}/"},
         **({"dateCreated": str(i["y"])} if i.get("y") else {}), "keywords": ", ".join((i.get("skills") or []) + (i.get("tools") or []))},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Projets", "item": f"{SITE}/#creations"},
            {"@type": "ListItem", "position": 3, "name": t, "item": f"{SITE}/projets/{slug}/"}]}]}
    page = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(t)} · Anthony Jacquinot, graphiste à Cannes</title>
<meta name="description" content="{E(meta)}">
<link rel="canonical" href="{SITE}/projets/{slug}/">
<meta property="og:type" content="article">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Anthony Jacquinot · Graphiste & designer UI">
<meta property="og:title" content="{E(t)}">
<meta property="og:description" content="{E(meta)}">
<meta property="og:image" content="{img_abs}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:url" content="{SITE}/projets/{slug}/">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/assets/favicon.png?v=4">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/fonts/fonts.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body>
<header><div class="wrap">
  <a class="brand" href="/" aria-label="Anthony Jacquinot, accueil du portfolio"><span class="mark" aria-hidden="true"></span><span>anthony<br>jacquinot</span></a>
  <nav class="nav" aria-label="Navigation"><a class="btn" href="/#creations">tous les projets</a><a class="btn fill" href="/#contact">me contacter</a></nav>
</div></header>
<main class="wrap">
  <h1>{E(t)}</h1>
  <p class="eyebrow">{E(eyebrow)}</p>
  {views}
  {f'<div class="brief">{brief}</div>' if brief else ""}
  <p class="desc">{i.get("desc") or ""}{f'<br><strong>Mon rôle :</strong> {E(role)}' if role else ""}</p>
  {gallery(i)}
  <div class="meta">{skills}{tools}</div>
  <div class="cta"><a class="btn blue" href="/#{slug}">voir dans le portfolio</a>{links}<a class="btn" href="/#contact">me contacter</a></div>
  <nav class="pn" aria-label="Autres projets">
    <a href="/projets/{prev["s"]}/"><small>projet précédent</small><b>{E(prev["t"])}</b></a>
    <a href="/projets/{nxt["s"]}/"><small>projet suivant</small><b>{E(nxt["t"])}</b></a>
  </nav>
</main>
<footer><div class="wrap"><span>© Anthony Jacquinot, graphiste &amp; designer UI à Cannes</span><a href="/mentions-legales.html">mentions légales</a></div></footer>
</body>
</html>
"""
    # page sur mesure : même <head> (référencement, partage), mise en page propre au projet
    custom = ROOT / "tools/custom" / f"{slug}.html"
    if custom.exists():
        page = page.split("<style>")[0] + (custom.read_text(encoding="utf-8")
            .replace("__PREV_S__", prev["s"]).replace("__PREV_T__", E(prev["t"]))
            .replace("__NEXT_S__", nxt["s"]).replace("__NEXT_T__", E(nxt["t"])))
    d = out_dir / slug; d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")
    urls.append(f"{SITE}/projets/{slug}/")

# anciennes adresses de projets fusionnés : redirection vers la nouvelle page (pas de 404, pas de doublon pour Google)
REDIRECTS = {"chromatique-clip": "chromatique", "chromatique-cover": "chromatique"}
for old, new in REDIRECTS.items():
    d = out_dir / old; d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Redirection</title>
<link rel="canonical" href="{SITE}/projets/{new}/"><meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=/projets/{new}/"></head>
<body><p><a href="/projets/{new}/">Voir le projet</a></p></body></html>
""", encoding="utf-8")

today = datetime.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
      f"  <url><loc>{SITE}/</loc><lastmod>{today}</lastmod></url>"]
sm += [f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls]
sm.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
print(len(urls), "pages")
