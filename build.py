#!/usr/bin/env python3
"""Builds the site from content/*.json into _site/.

Run: python3 build.py            (uses the domain in content/settings.json)
     python3 build.py --local    (relative links only, for a local preview)
     python3 build.py --local --drafts   (also builds unpublished case study pages, marked DRAFT)
Needs Pillow for image optimisation: pip install pillow
"""
import html, json, os, re, shutil, sys, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
OUT = os.path.join(ROOT, "_site")
LOCAL = "--local" in sys.argv
DRAFTS = "--drafts" in sys.argv

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

S = load("content/settings.json")
HOME, ABOUT, CONTACT = load("content/home.json"), load("content/about.json"), load("content/contact.json")
WORKP, NOTESP = load("content/work-page.json"), load("content/notes-page.json")
WORK = sorted([dict(load(p), slug=os.path.basename(p)[:-5]) for p in glob.glob("content/work/*.json")], key=lambda x: x.get("order", 99))
WORK = [w for w in WORK if w.get("published", True)]
NOTES = sorted([load(p) for p in glob.glob("content/notes/*.json")], key=lambda x: x.get("order", 99))
NOTES = [n for n in NOTES if n.get("published", True)]
DRAFT_PAGES = set()

def has_story(w):
    st = w.get("story") or {}
    return bool(st.get("sections")) and (st.get("published") or DRAFTS)

def story_file(w):
    return f'case-{w["slug"]}.html'

DOMAIN = "" if LOCAL else (S.get("domain") or "").rstrip("/")
NAME = S["name"]

def e(t):
    return html.escape(str(t or ""), quote=True)

def clean_path(p):
    """CMS image paths may start with '/'; the site lives in a sub-folder, so keep them relative."""
    return (p or "").lstrip("/")

ARROW = '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 12 12 2M5 2h7v7" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'

def btn(t):
    return f'<span>{e(t)}</span><span class="pa">{ARROW}</span>'

def lines(ls):
    return "".join(f'<span class="ln">{e(l)}</span>' for l in ls)

# ---------- images: WebP variants + srcset ----------
IMGS = {}
def image_variants(src):
    """Make 800px and up-to-1600px WebP copies of a source image. Returns (srcset list, width, height)."""
    src = clean_path(src)
    if src in IMGS:
        return IMGS[src]
    try:
        from PIL import Image, ImageOps
    except ImportError:
        IMGS[src] = None
        return None
    if not os.path.exists(src) or not src.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        IMGS[src] = None
        return None
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    base = os.path.splitext(src)[0]
    out = []
    for w in (800, 1600):
        if w == 1600 and im.width <= 800:
            continue
        tw = min(w, im.width)
        dest = os.path.join(OUT, f"{base}-{w}.webp")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        t = im if tw == im.width else im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
        t.save(dest, quality=78, method=6)
        out.append((f"{base}-{w}.webp", t.width))
    IMGS[src] = (out, im.width, im.height)
    return IMGS[src]

def best(src):
    v = image_variants(src)
    return v[0][-1][0] if v else clean_path(src)

def img(src, alt, cls="", eager=False, sizes="(max-width: 760px) 100vw, 50vw", style=""):
    src = clean_path(src)
    v = image_variants(src)
    a = f' class="{cls}"' if cls else ""
    st = f' style="{e(style)}"' if style else ""
    load_attr = ' loading="eager" fetchpriority="high"' if eager else ' loading="lazy"'
    if not v:
        return f'<img src="{e(src)}" alt="{e(alt)}"{a}{st}{load_attr} decoding="async">'
    out, w, h = v
    srcset = ", ".join(f"{p} {pw}w" for p, pw in out)
    return f'<img src="{out[-1][0]}" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" alt="{e(alt)}"{a}{st}{load_attr} decoding="async">'

# ---------- shared page frame ----------
def page(fn, title, desc, body, ld=""):
    nav = S["nav"]
    navl = "".join(f'<a href="{e(n["page"])}"{" aria-current=page" if n["page"] == fn else ""}>{e(n["label"])}</a>' for n in nav)
    ovl = "".join(f'<li><a href="{e(n["page"])}">{e(n["label"])} <small>{e(n.get("menu_note", ""))}</small></a></li>' for n in nav)
    ovl += f'<li><a href="contact.html">{e(S["header_cta"])} <small>{e(S.get("menu_cta_note", ""))}</small></a></li>'
    full_title = S.get("home_title") or f'{NAME} | {S["role"]}' if fn == "index.html" else f"{title} | {NAME}"
    url = (DOMAIN + "/" + ("" if fn == "index.html" else fn)) if DOMAIN else ""
    share = clean_path(S.get("share_image") or "assets/og.jpg")
    og_img = f"{DOMAIN}/{share}" if DOMAIN else share
    canon = f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n' if DOMAIN else ""
    p = S.get("person", {})
    same = [S.get("linkedin")] + [l.get("url") for l in S.get("other_links", [])]
    person = {"@context": "https://schema.org", "@type": "Person", "name": NAME, "alternateName": p.get("alternate_names", []),
              "jobTitle": p.get("job_title", ""), "description": p.get("description", ""),
              "worksFor": {"@type": "Organization", "name": p.get("works_for", "")},
              "alumniOf": {"@type": "CollegeOrUniversity", "name": p.get("alumni_of", "")},
              "homeLocation": {"@type": "Place", "name": S.get("location", "")},
              "sameAs": [s for s in same if s], "knowsAbout": p.get("knows_about", [])}
    if DOMAIN:
        person["url"] = DOMAIN + "/"
    person_ld = json.dumps(person, ensure_ascii=False).replace("</", "<\\/")
    extra_ld = f'<script type="application/ld+json">{ld}</script>\n' if ld else ""
    links = [f'<li><a href="{e(S["linkedin"])}">LinkedIn</a></li>'] if S.get("linkedin") else []
    links += [f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in S.get("other_links", []) if l.get("url")]
    return f'''<!DOCTYPE html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="profile">
<meta property="og:image" content="{e(og_img)}">
<meta name="twitter:card" content="summary_large_image">
{canon}<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<script>document.documentElement.classList.remove('no-js')</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@300;400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
<script type="application/ld+json">{person_ld}</script>
{extra_ld}</head>
<body>
<div class="curtain" aria-hidden="true"></div>
<a class="skip" href="#main">Skip to content</a>
<header id="hd">
 <div class="wrap">
  <a class="logo" href="index.html" aria-label="{e(NAME)}, home"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21 12 3l9 18h-5.2L12 13.2 8.2 21z" fill="currentColor"/></svg>{e(S.get("logo_text", NAME))}</a>
  <div class="hr">
   <nav class="navl" aria-label="Main">{navl}</nav>
   <a class="pill" href="contact.html">{btn(S["header_cta"])}</a>
   <button class="menu-b" id="mb" aria-expanded="false" aria-controls="ov"><span class="mbt">Menu</span><span class="dots" aria-hidden="true">{"<i></i>" * 9}</span></button>
  </div>
 </div>
</header>
<nav class="ov" id="ov" aria-label="Menu">
 <div class="wrap">
  <ul>{ovl}</ul>
  <div class="meta"><span>{e(NAME)}</span><span>{e(S.get("location", "").split(",")[0])} <span class="clk" data-tz="{e(S.get("timezone", "Asia/Dhaka"))}">--:--</span></span></div>
 </div>
</nav>
<main id="main">
{body}
</main>
<footer>
 <div class="wrap">
  <div class="fc">
   <div><h2>{e(S["footer_heading"])}</h2><a class="pill" href="contact.html">{btn(S["footer_cta"])}</a></div>
   <div><div class="t">Pages</div><ul>{"".join(f'<li><a href="{e(n["page"])}">{e(n["label"])}</a></li>' for n in nav)}</ul></div>
   <div><div class="t">Elsewhere</div><ul>{"".join(links)}<li>{e(S.get("location", ""))}</li><li>Local time <span class="clk">--:--</span></li></ul></div>
  </div>
  <div class="word" id="word" aria-hidden="true"><span>{e(S.get("footer_name") or NAME)}</span></div>
  <div class="fb2"><span>© 2026 {e(NAME)}</span><span>{e(S.get("credits", ""))}</span></div>
 </div>
</footer>
<script src="js/gsap.min.js" defer></script>
<script src="js/ScrollTrigger.min.js" defer></script>
<script src="js/SplitText.min.js" defer></script>
<script src="assets/site.js" defer></script>
</body>
</html>
'''

def phero(label, heading_lines, lead="", cls="", style=""):
    st = f' style="{style}"' if style else ""
    c = f' class="{cls}"' if cls else ""
    ld = f'\n  <p class="lead hin">{e(lead)}</p>' if lead else ""
    return f'''<section class="phero" aria-labelledby="h1"{st}>
 <div class="wrap">
  <span class="k hin">{e(label)}</span>
  <h1 id="h1"{c}>{lines(heading_lines)}</h1>{ld}'''

def notes_list(items):
    return '<ul class="notes">' + "".join(
        f'<li class="rv"><a href="{e(n.get("link") or S.get("linkedin"))}"><h3>{e(n["title"])}</h3><p>{e(n["summary"])}</p><span class="tg">{e(n.get("tag", ""))}</span></a></li>'
        for n in items) + "</ul>"

# ---------- home ----------
def home():
    h = HOME
    fields = '<ul class="idx">' + "".join(
        f'<li class="rv"><div class="ir"><h3>{e(f["title"])}</h3><div class="th">{img(f["image"], "", sizes="120px")}</div><p>{e(f["text"])}</p><span class="pf"><a href="work.html">See work</a></span></div></li>'
        for f in h["fields"]) + "</ul>"
    cards = "".join(
        f'<a class="card rv{" dark" if c.get("dark") else ""}" href="work.html#{e(c["case_study"])}"><div class="cm">{img(c["image"], c["alt"], sizes="(max-width: 760px) 100vw, 33vw")}</div><div class="cb"><div><span class="k">{e(c["kicker"])}</span><h3>{e(c["title"])}</h3></div><span class="ar">{ARROW}</span></div></a>'
        for c in h["featured"])
    cap = f'\n   <span class="cap">{e(h["hero_caption"])}</span>' if h.get("hero_caption") else ""
    body = f'''<section class="hero" id="top" aria-labelledby="h1">
 <div class="wrap">
  <div class="htop">
   <h1 id="h1" class="free">{e(h["headline"])}</h1>
   <div class="side hin">
    <p><strong style="font-weight:500">{e(h["intro_lead"])}</strong> {e(h["intro"])}</p>
    <a class="pill ghost" href="about.html">{btn(h["button"])}</a>
   </div>
  </div>
  <div class="media" id="hm">
   {img(h["hero_image"], h["hero_alt"], eager=True, sizes="100vw", style="object-position:" + (h.get("hero_focus") or "50% 50%"))}{cap}
  </div>
 </div>
</section>
<section class="st" aria-labelledby="qh">
 <div class="wrap">
  <h2 id="qh" class="k" style="justify-content:center;margin-bottom:28px">{e(h["questions_title"])}</h2>
  <ul class="qs">{"".join(f'<li class="rv">{e(q)}</li>' for q in h["questions"])}</ul>
 </div>
</section>
<section class="sec" aria-labelledby="fh">
 <div class="wrap">
  <div class="sh"><h2 id="fh" class="sp">{e(h["fields_title"])}</h2><p>{e(h["fields_subtitle"])}</p></div>
  {fields}
 </div>
</section>
<section class="sec" aria-labelledby="wh">
 <div class="wrap">
  <div class="sh"><h2 id="wh" class="sp">{e(h["work_title"])}</h2><p>{e(h["work_subtitle"])}</p></div>
  <div class="cards">{cards}</div>
 </div>
</section>
<section class="sec" aria-labelledby="nh">
 <div class="wrap">
  <div class="sh"><h2 id="nh" class="sp">{e(h["notes_title"])}</h2><p><a href="notes.html" style="text-decoration:underline;text-underline-offset:3px">All notes</a></p></div>
  {notes_list(NOTES[:int(h.get("notes_count", 3))])}
 </div>
</section>'''
    return page("index.html", "Home", h["seo_description"], body)

# ---------- work ----------
def cs_columns(w, mb=False):
    def col(t, txt, fallback=""):
        txt = txt or fallback
        return f'<div><h3>{t}</h3><p>{e(txt)}</p></div>' if txt else ""
    st = ' style="margin-bottom:clamp(28px,4vh,48px)"' if mb else ""
    return f'<div class="cs rv"{st}>{col("Context", w.get("context"))}{col("What I did", w.get("what_i_did"))}{col("Result", w.get("result"), WORKP.get("empty_result", ""))}</div>'

def gallery(w):
    g = w.get("gallery") or []
    if not g:
        return ""
    if w.get("gallery_style") == "posters":
        return '<div class="pgrid">' + "".join(
            f'<figure class="pst rv">{img(x["image"], x["alt"], sizes="(max-width: 760px) 50vw, 25vw")}<figcaption>{e(x.get("caption"))}<span>{e(x.get("subcaption"))}</span></figcaption></figure>'
            for x in g) + "</div>"
    out = '<div class="afg">' + "".join(
        f'<figure class="rv{" af-w" if x.get("wide") else ""}">{img(x["image"], x["alt"], sizes="100vw" if x.get("wide") else "(max-width: 560px) 100vw, 50vw")}</figure>'
        for x in g) + "</div>"
    if w.get("gallery_note"):
        out += f'<p class="afc">{e(w["gallery_note"])}</p>'
    return out

def promo(p):
    if not p or not p.get("video"):
        return ""
    frames = "".join(img(f["image"], f["alt"], sizes="120px") for f in p.get("frames", []))
    facts = "".join(f'<div><dt>{e(f["label"])}</dt><dd>{e(f["value"])}</dd></div>' for f in p.get("facts", []))
    return f'''<div class="fg" style="margin-top:clamp(16px,2vw,28px)">
   <div class="vcard rv"><video src="{e(clean_path(p["video"]))}" poster="{best(p.get("poster"))}" controls muted playsinline loop preload="none" aria-label="{e(p.get("label"))}"></video></div>
   <div class="info rv">
    <div><span class="k">{e(p.get("kicker"))}</span><h3>{e(p.get("title"))}</h3><p>{e(p.get("text"))}</p></div>
    {f'<div class="strip">{frames}</div>' if frames else ""}
    {f"<dl>{facts}</dl>" if facts else ""}
   </div>
  </div>'''

def case_section(w, i):
    sid, hid = e(w["slug"]), f"w{i}"
    if w.get("layout") == "essay":
        steps = "".join(f"<li>{e(s)}</li>" for s in w.get("steps", []))
        link = f'<p><a href="{e(w["link"])}" style="text-decoration:underline;text-underline-offset:3px">{e(w.get("link_label") or "Read more")}</a></p>' if w.get("link") else ""
        return f'''<section class="sec" id="{sid}" aria-labelledby="{hid}">
 <div class="wrap">
  <div class="case">
   <div class="rv"><div class="media" style="aspect-ratio:4/5">{img(w["image"], w.get("image_alt"))}</div></div>
   <div class="body rv">
    <span class="k">{e(w.get("meta"))}</span>
    <h2 id="{hid}" style="margin:14px 0 24px">{e(w["title"])}</h2>
    {f'<p>{e(w["context"])}</p>' if w.get("context") else ""}
    {f'<h3>{e(w["steps_title"])}</h3><ul class="steps">{steps}</ul>' if steps else ""}
    {f'<p class="pull">{e(w["pull_quote"])}</p>' if w.get("pull_quote") else ""}
    {f'<p>{e(w["body_after"])}</p>' if w.get("body_after") else ""}
    {link}
   </div>
  </div>
 </div>
</section>'''
    video = ""
    if w.get("video"):
        video = f'<div class="wide rv"><video src="{e(clean_path(w["video"]))}" poster="{best(w.get("video_poster"))}" controls playsinline preload="none"{"" if w.get("video_has_sound", True) else " muted"} aria-label="{e(w.get("video_label"))}"></video></div>'
    gal = gallery(w)
    return f'''<section class="sec" id="{sid}" aria-labelledby="{hid}">
 <div class="wrap">
  <div class="sh"><h2 id="{hid}" class="sp">{e(w["title"])}</h2><p>{e(w.get("meta"))}</p></div>
  {video}
  {cs_columns(w, mb=not video)}
  {story_link(w)}
  {gal}
  {promo(w.get("promo"))}
 </div>
</section>'''

def story_link(w):
    if not has_story(w):
        return ""
    return f'<p class="rv" style="margin:0 0 clamp(28px,4vh,48px)"><a class="pill ghost" href="{story_file(w)}">{btn((w.get("story") or {}).get("link_label") or "Read the full case study")}</a></p>'

# ---------- full case study pages ----------
def rich(t):
    """Escape, then show [[...]] as a highlighted 'to confirm' marker (drafts only)."""
    t = e(t)
    return re.sub(r"\[\[(.+?)\]\]", r'<mark class="tbc">\1</mark>', t)

def paras(t):
    return "".join(f"<p>{rich(x.strip())}</p>" for x in re.split(r"\n\s*\n", t or "") if x.strip())

def story_page(w):
    st = w["story"]
    draft = not st.get("published")
    facts = "".join(f'<div><dt>{e(f["label"])}</dt><dd>{rich(f["value"])}</dd></div>' for f in st.get("facts", []))
    secs = ""
    for i, sec in enumerate(st.get("sections", [])):
        fig = ""
        if sec.get("image"):
            cap = f'<figcaption>{e(sec["caption"])}</figcaption>' if sec.get("caption") else ""
            fig = f'<figure class="sfig rv">{img(sec["image"], sec.get("image_alt", ""), sizes="(max-width: 760px) 100vw, 60vw")}{cap}</figure>'
        secs += f'''<section class="ss rv" aria-labelledby="s{i}"><h2 id="s{i}">{e(sec["heading"])}</h2><div class="sb">{paras(sec.get("body"))}{fig}</div></section>'''
    banner = '<div class="dbanner">Draft, not published. Highlighted text still needs a real fact.</div>' if draft else ""
    nxt = f'<a class="pill ghost" href="work.html#{e(w["slug"])}">{btn("Back to all work")}</a>'
    body = banner + phero(st.get("label") or "Case study", [w["title"]], st.get("dek") or w.get("context")) + f'''
  {f'<dl class="sfacts hin">{facts}</dl>' if facts else ""}
 </div>
</section>
<section class="sec" aria-label="Case study">
 <div class="wrap story">
  {secs}
  {gallery(w)}
  {promo(w.get("promo"))}
  <p style="margin-top:clamp(40px,6vh,72px)">{nxt}</p>
 </div>
</section>'''
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": w["title"], "description": st.get("dek") or w.get("context", ""),
          "author": {"@type": "Person", "name": NAME}}
    if st.get("date"):
        ld["datePublished"] = st["date"]
    desc = st.get("seo_description") or st.get("dek") or w.get("context", "")
    return page(story_file(w), w["title"] + " case study", desc, body, json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"))

def work():
    vids = []
    for w in WORK:
        for v in ([{"video": w.get("video"), "poster": w.get("video_poster"), "name": w["title"], "description": w.get("video_description") or w.get("context"), "duration": w.get("video_duration")}] if w.get("video") else []) + \
                 ([{"video": w["promo"]["video"], "poster": w["promo"].get("poster"), "name": w["title"] + " promo", "description": w["promo"].get("text"), "duration": w["promo"].get("duration")}] if (w.get("promo") or {}).get("video") else []):
            pre = DOMAIN + "/" if DOMAIN else ""
            d = {"@context": "https://schema.org", "@type": "VideoObject", "name": v["name"], "description": v["description"] or v["name"],
                 "thumbnailUrl": pre + best(v["poster"]), "contentUrl": pre + clean_path(v["video"]), "uploadDate": "2026-12-11",
                 "creator": {"@type": "Person", "name": NAME}}
            if v.get("duration"):
                d["duration"] = v["duration"]
            vids.append(d)
    ld = json.dumps(vids, ensure_ascii=False).replace("</", "<\\/") if vids else ""
    body = phero(WORKP["label"], WORKP["heading_lines"], WORKP.get("lead")) + "\n </div>\n</section>\n" + "\n".join(case_section(w, i) for i, w in enumerate(WORK))
    return page("work.html", "Work", WORKP["seo_description"], body, ld)

# ---------- about ----------
def timeline(items):
    out = '<ul class="tl">'
    for t in items:
        pts = "".join(f"<li>{e(p)}</li>" for p in t.get("points", []))
        out += f'<li class="rv"><span class="when">{e(t["when"])}</span><div><h3>{e(t["title"])}</h3><div class="org">{e(t["org"])}</div></div><div><p>{e(t.get("text"))}</p>{f"<ul>{pts}</ul>" if pts else ""}</div></li>'
    return out + "</ul>"

def about():
    a = ABOUT
    body = phero(a["label"], a["heading_lines"]) + f'''
 </div>
</section>
<section class="sec" aria-label="Introduction">
 <div class="wrap">
  <div class="ag">
   <div class="portrait rv">{img(a["portrait"], a["portrait_alt"], sizes="(max-width: 760px) 100vw, 40vw")}</div>
   <div class="rv">{"".join(f"<p>{e(p)}</p>" for p in a["intro"])}</div>
  </div>
 </div>
</section>
<section class="st" aria-label="Statement" style="padding-top:0">
 <div class="wrap"><p class="scrub">{e(a["statement"])}</p></div>
</section>
<section class="sec" aria-labelledby="eh">
 <div class="wrap">
  <div class="sh"><h2 id="eh" class="sp">{e(a["experience_title"])}</h2><p>{e(a["experience_subtitle"])}</p></div>
  {timeline(a["experience"])}
 </div>
</section>
<section class="sec" aria-labelledby="edh">
 <div class="wrap">
  <div class="sh"><h2 id="edh" class="sp">{e(a["education_title"])}</h2><p>{e(a["education_subtitle"])}</p></div>
  {timeline(a["education"])}
 </div>
</section>
<section class="sec" aria-labelledby="th">
 <div class="wrap">
  <div class="sh"><h2 id="th" class="sp">{e(a["thoughts_title"])}</h2><p>{e(a["thoughts_subtitle"])}</p></div>
  <div class="pg">{"".join(f'<div class="rv"><b>{e(t["title"])}</b><span>{e(t["text"])}</span></div>' for t in a["thoughts"])}</div>
 </div>
</section>
<section class="sec" aria-labelledby="ph">
 <div class="wrap">
  <div class="sh"><h2 id="ph" class="sp">{e(a["principles_title"])}</h2><p>{e(a["principles_subtitle"])}</p></div>
  <div class="chips rv">{"".join(f"<span>{e(p)}</span>" for p in a["principles"])}</div>
 </div>
</section>'''
    return page("about.html", "About", a["seo_description"], body)

def notes():
    body = phero(NOTESP["label"], NOTESP["heading_lines"], NOTESP.get("lead")) + f'''
 </div>
</section>
<section class="sec" aria-label="All notes">
 <div class="wrap">{notes_list(NOTES)}</div>
</section>'''
    return page("notes.html", "Notes", NOTESP["seo_description"], body)

def contact():
    c = CONTACT
    rows = []
    if S.get("linkedin"):
        handle = S["linkedin"].rstrip("/").split("/")[-1]
        rows.append(f'<a href="{e(S["linkedin"])}"><span><small>LinkedIn</small>{e(handle)}</span>{ARROW}</a>')
    if S.get("email"):
        rows.append(f'<a href="mailto:{e(S["email"])}"><span><small>Email</small>{e(S["email"])}</span>{ARROW}</a>')
    for l in S.get("other_links", []):
        if l.get("url"):
            rows.append(f'<a href="{e(l["url"])}"><span><small>{e(l["label"])}</small>{e(l.get("handle") or l["label"])}</span>{ARROW}</a>')
    rows.append(f'<div><span><small>Based in</small>{e(S.get("location"))}</span><span class="clk" style="font-size:15px;color:var(--mute)">--:--</span></div>')
    body = phero(c["label"], c["heading_lines"], c.get("lead"), cls="big-cta", style="padding-bottom:clamp(90px,14vh,160px)") + f'''
  <div class="clinks rv">{"".join(rows)}</div>
 </div>
</section>'''
    return page("contact.html", "Contact", c["seo_description"], body)

# ---------- write ----------
def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    for d in ("assets", "js", "admin"):
        if os.path.isdir(d):
            shutil.copytree(d, os.path.join(OUT, d))
    for v in glob.glob("work/*.mp4") + glob.glob("media/*.mp4") + glob.glob("img/uploads/*.mp4"):
        os.makedirs(os.path.join(OUT, os.path.dirname(v)), exist_ok=True)
        shutil.copy(v, os.path.join(OUT, v))
    pages = {"index.html": home(), "work.html": work(), "about.html": about(), "notes.html": notes(), "contact.html": contact()}
    for w in WORK:
        if has_story(w):
            pages[story_file(w)] = story_page(w)
            if not w["story"].get("published"):
                DRAFT_PAGES.add(story_file(w))
    for fn, h in pages.items():
        with open(os.path.join(OUT, fn), "w", encoding="utf-8") as f:
            f.write(h)
    share = clean_path(S.get("share_image") or "assets/og.jpg")
    if os.path.exists(share) and not os.path.exists(os.path.join(OUT, share)):
        os.makedirs(os.path.join(OUT, os.path.dirname(share)), exist_ok=True)
        shutil.copy(share, os.path.join(OUT, share))
    robots = "# Search engines and AI search assistants are welcome.\nUser-agent: *\nAllow: /\nDisallow: /admin/\n"
    if DOMAIN:
        robots += f"\nSitemap: {DOMAIN}/sitemap.xml\n"
        urls = "".join(f"<url><loc>{DOMAIN}/{'' if fn == 'index.html' else fn}</loc></url>" for fn in pages if fn not in DRAFT_PAGES)
        with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
            f.write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write(robots)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    print(f"built {len(pages)} pages, {len([v for v in IMGS.values() if v])} images -> _site/")

if __name__ == "__main__":
    main()
