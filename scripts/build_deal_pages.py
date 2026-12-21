#!/usr/bin/env python3
"""
Builds the deal category pages (deals/<slug>.html) from deals.html.

deals.html is the only place a card is written. Each card <li> carries a
data-deal id; this script copies those cards, unchanged, into one page per
category, with that page's own title, description, canonical URL and intro.
Category pages show every card (no "Show more").

  python3 scripts/build_deal_pages.py           write the pages
  python3 scripts/build_deal_pages.py --check   fail if a page is out of date

Run it after any edit to deals.html, and commit the pages it writes.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://quidapp.co.uk"
ARROW = '<svg class="i"><use href="#i-up"/></svg>'
APP_LINK = "https://apps.apple.com/gb/app/quid-uk-student-life/id6791167493?pt=129157769&amp;ct=web-deals&amp;mt=8"

# Cards that are not partner links (no Ad label, no commission line).
PLAIN = {
    "too-good-to-go": ("Too Good To Go", "https://www.toogoodtogo.com/en-gb",
                       "Surplus food from cafés, restaurants and shops at a reduced price, collected the same day."),
    "tesco-clubcard": ("Tesco Clubcard", "https://www.tesco.com/clubcard/",
                       "A free loyalty card. Members pay Clubcard Prices on selected items in Tesco."),
    "olio": ("OLIO", "https://olioapp.com/en/",
             "Neighbours and local shops share surplus food, often for free."),
}

# Cards built behind a flag in deals.html stay behind the same flag here.
# Remitly is a local-only preview: showRemitly is false and can only be
# switched on at localhost (see the flags script in deals.html).
FLAGGED = {"optimum-nutrition": "showOptimumNutrition", "remitly": "showRemitly", "virgin-media": "showVirginMedia"}

CATEGORIES = [
    {
        "slug": "sims-and-esims", "h1": "SIM and eSIM deals",
        "title": "SIM and eSIM deals for international students in the UK | Quid",
        "description": "UK SIM-only plans and travel eSIMs for international students: O2, EE, Lyca Mobile, Lebara, 1pMobile, Airalo, Saily, Sim Local, Breeze and Simvito.",
        "intro": "A UK phone number is one of the first things you need after landing: banks, GP surgeries, landlords and delivery apps all ask for one. "
                 "These are UK SIM-only plans that work without a contract or a UK credit history, and travel eSIMs for trips home or around Europe, "
                 "which you can set up on your phone before you fly.",
        "sections": [(None, ["o2", "ee", "lyca-mobile", "lebara", "1pmobile", "airalo", "saily", "sim-local", "breeze", "simvito"])],
    },
    {
        "slug": "tech-and-mobile", "h1": "Tech and mobile deals",
        "title": "Tech and mobile deals for international students in the UK | Quid",
        "description": "Surfshark VPN, laptops, monitors, accessories and phone plans for international students studying in the UK.",
        "intro": "Studying in the UK usually means a laptop you rely on every day, a phone plan that works from day one, and a lot of time on public Wi-Fi in "
                 "libraries, halls and cafés. These are the tech, security and phone offers we list for international students.",
        "sections": [("Security, laptops and accessories", ["surfshark", "samsung-uk", "samsung-uk-odyssey", "acer", "logitech"]), ("Phones and plans", ["o2", "ee"])],
    },
    {
        "slug": "travel", "h1": "Travel and tickets",
        "title": "Travel and ticket deals for international students in the UK | Quid",
        "description": "Railcard, TransPennine Express, hostels, hotels, flights and theatre tickets for international students in the UK, plus Airalo and Saily travel eSIMs for trips abroad.",
        "intro": "Most international students travel more than they expected: trains to other UK cities, weekends in Europe and flights home at the end of term. "
                 "A Railcard cuts eligible rail fares, and the booking sites below cover hostels, hotels and flights. For data abroad, Airalo and Saily sell "
                 "travel eSIMs you install before you leave, so you avoid roaming charges on your UK plan. "
                 "For nights out, Theatre Tickets Direct sells tickets for London and touring shows.",
        "sections": [("Getting around and places to stay", ["railcard", "transpennine-express", "hostelworld", "lastminute-com"]),
                     ("Travel eSIMs: Airalo and Saily", ["airalo", "saily"]),
                     ("Staying connected abroad", ["surfshark"]),
                     ("Going out", ["theatre-tickets-direct"])],
    },
    {
        "slug": "fitness", "h1": "Health and fitness deals",
        "title": "Health and fitness deals for international students in the UK | Quid",
        "description": "Vitamins, protein and supplements for international students in the UK, including Holland & Barrett and Myprotein.",
        "intro": "University gyms and sports clubs are one of the easiest ways to meet people in your first term, and shorter UK winter days are when a lot of "
                 "students start thinking about vitamins. These are the health stores and sports nutrition brands we list for international students.",
        "sections": [(None, ["holland-and-barrett", "myprotein", "optimum-nutrition", "boots"])],
    },
    {
        "slug": "food", "h1": "Food deals",
        "title": "Food deals for international students in the UK | Quid",
        "description": "Food for international students in the UK: Deliveroo, surplus-food apps and supermarket loyalty cards.",
        "intro": "Food is one of the biggest weekly costs for students in the UK, and one of the easiest to bring down. Surplus-food apps and supermarket "
                 "loyalty cards are free to use and save money every week. The surplus-food and supermarket links on this page are not partner links. "
                 "Theatre tickets are now on the travel and tickets page.",
        "sections": [("Takeaway", ["deliveroo"]), ("Spend less on food", ["too-good-to-go", "tesco-clubcard", "olio"])],
    },
    {
        "slug": "fashion", "h1": "Fashion deals",
        "title": "Fashion deals for international students in the UK | Quid",
        "description": "Clothes and shoes for international students in the UK, including New Look.",
        "intro": "UK weather catches out a lot of new arrivals, and a winter coat or a pair of waterproof shoes is often the first thing students buy after "
                 "landing. These are the fashion retailers we list for international students.",
        "sections": [(None, ["new-look"])],
    },
    {
        "slug": "banking", "h1": "Banking for international students",
        "title": "Bank accounts for international students in the UK | Quid",
        "description": "How Quid helps international students open a UK bank account, including accounts that work without a UK credit history.",
        "intro": "Opening a UK bank account is often the hardest early task for an international student: many banks ask for proof of a UK address or a "
                 "credit history you do not have yet. The Quid app lists accounts that work for students without UK credit history, and explains what each "
                 "one asks for. Banking offers are shown inside the app rather than on this page.",
        # Remitly first when it is switched on (local preview only for now).
        "sections": [("Sending money abroad", ["remitly"])],
        "inapp": True,
    },
]


def cards_by_id(src: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r'<li data-deal="([^"]+)"[^>]*>.*?</li>', src, re.S):
        out[m.group(1)] = m.group(0)
    return out


def plain_card(key: str) -> str:
    name, url, desc = PLAIN[key]
    return (f'<li data-deal="{key}"><a href="{url}" target="_blank" rel="noopener" class="deal-link">'
            f'<span class="n">{html.escape(name)}{ARROW}</span><span class="d">{html.escape(desc)}</span></a></li>')


def card(key: str, cards: dict[str, str]) -> str:
    if key in PLAIN:
        return plain_card(key)
    if key not in cards:
        raise SystemExit(f"deals.html has no card with data-deal=\"{key}\"")
    li = cards[key]
    if key in FLAGGED:
        return f'<template data-flag="{FLAGGED[key]}">{li}</template>'
    return li


def head_for(src_head: str, c: dict) -> str:
    url = f"{SITE}/deals/{c['slug']}"
    h = src_head
    h = re.sub(r"<title>.*?</title>", f"<title>{html.escape(c['title'])}</title>", h, count=1)
    for pat, val in [(r'(<meta name="description" content=")[^"]*', c["description"]),
                     (r'(<meta property="og:description" content=")[^"]*', c["description"]),
                     (r'(<meta name="twitter:description" content=")[^"]*', c["description"]),
                     (r'(<meta property="og:title" content=")[^"]*', c["title"]),
                     (r'(<meta name="twitter:title" content=")[^"]*', c["title"]),
                     (r'(<meta property="og:url" content=")[^"]*', url),
                     (r'(<link rel="canonical" href=")[^"]*', url)]:
        h, n = re.subn(pat, lambda m: m.group(1) + html.escape(val, quote=True), h, count=1)
        if n != 1:
            raise SystemExit(f"deals.html head is missing {pat}")
    h = h.replace('href="quid-logo-white.svg"', 'href="/quid-logo-white.svg"').replace('href="og-image.png"', 'href="/og-image.png"')
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Deals", "item": f"{SITE}/deals"},
        {"@type": "ListItem", "position": 2, "name": c["h1"], "item": url}]}
    return h.replace("</head>", f'<script type="application/ld+json">{json.dumps(crumbs)}</script>\n</head>', 1)


def page(src: str, c: dict, cards: dict[str, str]) -> str:
    head_end = src.index("</head>") + len("</head>")
    main_start = src.index('<main id="main">')
    main_end = src.index("</main>")
    flags = re.search(r"<script>/\* Flags.*?</script>", src).group(0)
    cta = re.search(r'  <section class="sec cta".*?</section>\n', src, re.S).group(0)
    parts = [
        '<main id="main">', flags,
        '  <section class="sec vh" data-theme="dark"><div class="wrap">',
        f'    <p class="kick rev"><a href="/deals">Deals</a></p>',
        f'    <h1 class="h1 rev">{html.escape(c["h1"])}</h1>',
        f'    <p class="lead rev cat-intro">{html.escape(c["intro"])}</p>',
        '    <p class="dnote first rev"><svg class="i"><use href="#i-info"/></svg>Ad. Links marked Ad are partner links. Quid is free for students and may earn a commission when you sign up or buy through one. It never changes the price you pay.</p>',
        '  </div></section>',
        '  <section class="sec" data-theme="dark" style="padding-top:0"><div class="wrap cat-list">',
    ]
    for title, ids in c["sections"]:
        # A section whose cards all sit behind one flag is wrapped in that flag
        # whole, so it never shows as an empty box while the flag is off.
        flags = {FLAGGED.get(k) for k in ids}
        whole = flags.pop() if len(flags) == 1 and None not in flags else None
        sec = ['    <article class="dcat rev" style="margin-bottom:14px">']
        if title:
            sec.append(f'      <h2>{html.escape(title)}</h2>')
        sec.append('      <ul class="deal-list" data-all>')
        sec += ["        " + (cards[k] if whole else card(k, cards)) for k in ids]
        sec.append("      </ul>")
        sec.append("    </article>")
        if whole:
            sec[0] = f'    <template data-flag="{whole}">' + sec[0].lstrip()
            sec[-1] = sec[-1] + "</template>"
        parts += sec
    if c.get("inapp"):
        parts.append(f'    <article class="dcat rev"><h2>Banking offers are in the app</h2><p class="card-sub">Open the Deals tab in Quid to see accounts that work for students without UK credit history.</p><a class="inapp" href="{APP_LINK}" target="_blank" rel="noopener">See these offers in the app {ARROW}</a></article>')
    parts.append("    <script>document.querySelectorAll('template[data-flag]').forEach(function(t){ if((window.QUID_FLAGS||{})[t.dataset.flag]) t.replaceWith(t.content.cloneNode(true)); });</script>")
    others = " ".join(f'<a href="/deals/{o["slug"]}">{html.escape(o["h1"])}{ARROW}</a>' for o in CATEGORIES if o is not c)
    parts.append(f'    <p class="dall"><a href="/deals">All deals{ARROW}</a> {others}</p>')
    parts.append("  </div></section>")
    parts.append(cta.rstrip("\n"))
    body = "\n".join(parts) + "\n"
    out = head_for(src[:head_end], c) + src[head_end:main_start] + body + src[main_end:]
    banner = "<!-- Built by scripts/build_deal_pages.py from deals.html. Do not edit by hand: edit deals.html and run the script. -->\n"
    return out.replace("<!DOCTYPE html>\n", "<!DOCTYPE html>\n" + banner, 1)


def main() -> int:
    check = "--check" in sys.argv
    src = (ROOT / "deals.html").read_text()
    cards = cards_by_id(src)
    stale = []
    (ROOT / "deals").mkdir(exist_ok=True)
    for c in CATEGORIES:
        path = ROOT / "deals" / f"{c['slug']}.html"
        new = page(src, c, cards)
        if check:
            if not path.exists() or path.read_text() != new:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(new)
    if stale:
        print("Out of date, run scripts/build_deal_pages.py:", *stale, sep="\n  ")
        return 1
    print(("checked" if check else "wrote"), len(CATEGORIES), "category pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
