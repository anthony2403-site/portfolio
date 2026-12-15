"""Génère une page par projet (projets/<slug>/index.html) avec son image d'aperçu (assets/og/<slug>.jpg)
et met à jour sitemap.xml. À relancer après chaque ajout de projet :  python3 tools/build-pages.py"""
import json, subprocess, re, html, datetime, shutil
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://anthonyjacquinot.fr"
items = json.loads(subprocess.check_output(["node", str(ROOT / "tools/extract-items.js")]))

# visuel d'aperçu choisi à la main quand le premier visuel du projet ne se prête pas au format paysage
OG_PICK = {"breizh-cola": "assets/breizh/banniere.webp"}

def first_image(i):
    if i["s"] in OG_PICK: return OG_PICK[i["s"]]
    if i.get("parts"): return i["parts"][0]["set"][0]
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

def clean(t):
    t = re.sub(r"<[^>]+>", "", t or ""); return re.sub(r"\s+", " ", t).strip()

def short(t, n=155):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

out_dir = ROOT / "projets"
if out_dir.exists(): shutil.rmtree(out_dir)
urls = []
for i in items:
    slug = i["s"]; src = first_image(i)
    og = f"assets/og/{slug}.jpg"
    if src: og_image(src, ROOT / og)
    elif i.get("embed"): og = None
    t = i["t"]; desc = clean(i.get("desc")); meta = short(desc) or t
    img_abs = f"{SITE}/{og}" if og else (f"https://i.ytimg.com/vi/{i['embed']}/maxresdefault.jpg" if i.get("embed") else f"{SITE}/assets/og-image.png")
    page = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(t)} · Anthony Jacquinot</title>
<meta name="description" content="{html.escape(meta)}">
<link rel="canonical" href="{SITE}/projets/{slug}/">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Anthony Jacquinot · Graphiste & designer UI">
<meta property="og:title" content="{html.escape(t)}">
<meta property="og:description" content="{html.escape(meta)}">
<meta property="og:image" content="{img_abs}">
<meta property="og:url" content="{SITE}/projets/{slug}/">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico">
<script>location.replace("/#{slug}")</script>
<style>body{{font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 16px;background:#f6f5f0;color:#121212}}img{{max-width:100%;border-radius:12px}}a{{color:#3355ff}}</style>
</head>
<body>
<p><a href="/">Anthony Jacquinot · graphiste &amp; designer UI</a></p>
<h1>{html.escape(t)}</h1>
<p>{html.escape(i.get("client",""))}{" · " + str(i["y"]) if i.get("y") else ""}</p>
{f'<img src="/{src}" alt="{html.escape(t)}">' if src else ""}
<p>{html.escape(desc)}</p>
<p><a href="/#{slug}">Voir le projet dans le portfolio →</a></p>
</body>
</html>
"""
    d = out_dir / slug; d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")
    urls.append(f"{SITE}/projets/{slug}/")

today = datetime.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
      f"  <url><loc>{SITE}/</loc><lastmod>{today}</lastmod></url>"]
sm += [f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls]
sm.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
print(len(urls), "pages")
