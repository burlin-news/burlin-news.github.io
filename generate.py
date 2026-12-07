#!/usr/bin/env python3
"""Генератор отдельных страниц новостей для BURLIN NEWS.

Берёт опубликованные новости из Supabase и создаёт:
  news/<id>.html  - страница каждой новости (с превью для WhatsApp/Telegram и для поиска)
  sitemap.xml     - карта сайта для Google и Яндекса
  robots.txt
Запускается автоматически через GitHub Actions (файл build.yml).
"""
import html
import json
import os
import urllib.request
from datetime import datetime, timezone
from urllib.parse import quote

SITE = "https://burlin-news.github.io"
SUPABASE_URL = "https://doqdaizpdonkkceglesi.supabase.co"
ANON_KEY = "sb_publishable_m3PtwNBU4km6cyLw-1OMEg_lPlWq-ZA"
MONTHS = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]


def fetch_posts():
    url = (
        SUPABASE_URL
        + "/rest/v1/posts?select=*&status=eq.published&order=published_at.desc&limit=1000"
    )
    req = urllib.request.Request(
        url,
        headers={
            "apikey": ANON_KEY,
            "Authorization": "Bearer " + ANON_KEY,
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def e(x):
    return html.escape(str(x or ""), quote=True)


def when(val):
    if val is None or val == "":
        return datetime.now(timezone.utc)
    try:
        num = float(val)
        if num > 1e12:
            num = num / 1000.0
        return datetime.fromtimestamp(num, tz=timezone.utc)
    except Exception:
        try:
            s = str(val).replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            return datetime.now(timezone.utc)


PAGE = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — BURLIN NEWS</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow">
<meta property="og:type" content="article">
<meta property="og:locale" content="ru_RU">
<meta property="og:site_name" content="BURLIN NEWS">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
{og_image}<meta property="article:published_time" content="{iso}">
<meta name="twitter:card" content="{card}">
<meta name="theme-color" content="#103d2a">
<script type="application/ld+json">{ld}</script>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f5f5f2;color:#151d19;font:17px/1.65 system-ui,-apple-system,"Segoe UI",Arial,sans-serif}}
header{{background:#0e3b2b;border-bottom:3px solid #e8b320}}
header a{{display:block;max-width:760px;margin:0 auto;padding:18px;color:#fff;text-decoration:none;font:800 24px Georgia,serif}}
header span{{color:#e8b320}}
main{{max-width:760px;margin:0 auto;padding:22px 18px 40px}}
.tag{{color:#14663f;font-weight:700;font-size:14px}}
h1{{font:800 clamp(28px,6vw,42px)/1.12 Georgia,serif;margin:8px 0 10px}}
.meta{{color:#5f6c65;font-size:14px}}
img.cover{{width:100%;max-height:460px;object-fit:cover;border-radius:8px;margin:18px 0}}
.lead{{font:italic 500 20px/1.5 Georgia,serif;color:#5f6c65}}
.body p{{margin:0 0 16px}}
.btns{{display:flex;flex-wrap:wrap;gap:10px;margin-top:28px;padding-top:18px;border-top:1px solid #d9ddd6}}
.btns a{{display:inline-block;padding:11px 18px;border-radius:8px;color:#fff;text-decoration:none;font-weight:600;background:#14663f}}
.btns a.wa{{background:#1fa855}}
.btns a.tg{{background:#229ed9}}
footer{{background:#0e3b2b;color:#bcd5c6;text-align:center;padding:24px 18px;border-top:3px solid #e8b320;font-size:14px}}
</style>
</head>
<body>
<header><a href="{site}/">BURLIN <span>NEWS</span></a></header>
<main>
<article>
<div class="tag">{cat}</div>
<h1>{title}</h1>
<div class="meta">{date}</div>
{img}{lead}<div class="body">{body}</div>
</article>
<div class="btns"><a href="{site}/">Все новости на BURLIN NEWS</a><a class="wa" href="https://wa.me/?text={wa}">WhatsApp</a><a class="tg" href="https://t.me/share/url?url={tg}">Telegram</a></div>
</main>
<footer>BURLIN NEWS — новости рядом. События, которые важны.<br>© 2026 Burlin LCG. Все права защищены.</footer>
</body>
</html>
"""


def build(p):
    pid = str(p["id"])
    url = f"{SITE}/news/{pid}.html"
    title = (p.get("title") or "Без заголовка").strip()
    summary = (p.get("summary") or "").strip()
    body = (p.get("body") or "").strip()
    desc = (summary or body.replace("\n", " "))[:200]
    img = (p.get("image_url") or "").strip()
    dt = when(p.get("published_at"))
    date = f"{dt.day} {MONTHS[dt.month - 1]} {dt.year} г."
    paras = "".join(f"<p>{e(x.strip())}</p>" for x in body.splitlines() if x.strip())
    ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": title[:110],
        "datePublished": dt.isoformat(),
        "mainEntityOfPage": url,
        "description": desc,
        "author": {"@type": "Organization", "name": "Burlin LCG"},
        "publisher": {"@type": "Organization", "name": "BURLIN NEWS"},
    }
    if img:
        ld["image"] = [img]
    wa_text = quote(f"{title} — BURLIN NEWS\n{url}", safe="")
    tg_url = quote(url, safe="") + "&text=" + quote(title, safe="")
    return (
        PAGE.format(
            title=e(title),
            desc=e(desc),
            url=e(url),
            site=SITE,
            iso=dt.isoformat(),
            og_image=(f'<meta property="og:image" content="{e(img)}">\n' if img else ""),
            card="summary_large_image" if img else "summary",
            ld=json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"),
            cat=e(p.get("category") or "Новости"),
            date=date,
            img=(f'<img class="cover" src="{e(img)}" alt="{e(title)}">' if img else ""),
            lead=(f'<p class="lead">{e(summary)}</p>' if summary else ""),
            body=paras,
            wa=wa_text,
            tg=tg_url,
        ),
        url,
        dt,
    )


def main():
    posts = fetch_posts()
    os.makedirs("news", exist_ok=True)
    keep, urls = set(), []
    for p in posts:
        page, url, dt = build(p)
        name = f"{p['id']}.html"
        keep.add(name)
        with open(os.path.join("news", name), "w", encoding="utf-8") as f:
            f.write(page)
        urls.append((url, dt.strftime("%Y-%m-%d")))
    for f in os.listdir("news"):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join("news", f))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sm = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        f"<url><loc>{SITE}/</loc><lastmod>{today}</lastmod><priority>1.0</priority></url>",
    ]
    for u, d in urls:
        sm.append(f"<url><loc>{html.escape(u)}</loc><lastmod>{d}</lastmod></url>")
    sm.append("</urlset>")
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write("\n".join(sm) + "\n")
    with open("robots.txt", "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Готово: {len(posts)} новостей")


if __name__ == "__main__":
    main()
