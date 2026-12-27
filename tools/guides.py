#!/usr/bin/env python3
"""Build the Clinical Hours Log guide pages, the calculator, the free log template, sitemap.xml and robots.txt.

Hour rules come from the app's verified preset files (studio repo), so the site and the app can't disagree. The few facts that
are only in the official source are in MN_RULE and TRAINEE_FAQ below, each with its source and check date. The build stops if an
answer or FAQ contains a number that is in neither (see `guard`).
Usage: python3 tools/guides.py   (run again after presets change; also refreshes sitemap.xml)
"""
import sitemap
import datetime
import json
import math
import pathlib
import re
import zipfile
from html import escape as e

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = ROOT.parent / "apps" / "clinical-hours-log"
OUT = ROOT / "clinical-hours-log"
BASE = "https://wecodefuture.net"
APP_ID = "6842353155"
UPDATED = "2026-12-26"  # last edit of the guide texts (JSON-LD dateModified); change it when the wording changes
MN = "us-mn"            # one page for two presets: us-mn-lpc and us-mn-lpcc

# preset id: (slug, page name, people it is for, title)
PAGES = {
    "ca-bbs-amft": ("california-amft-hours", "California AMFT hours", "AMFTs working toward the LMFT", "California AMFT and MFT Trainee hours: the 3,000 explained"),
    "ca-bbs-apcc": ("california-apcc-hours", "California APCC hours", "APCCs working toward the LPCC", "California APCC hours: 3,000-hour breakdown and calculator"),
    "ca-bbs-asw": ("california-asw-hours", "California ASW hours", "ASWs working toward the LCSW", "California ASW hours for LCSW: 3,000-hour breakdown"),
    "tx-bhec-lpc-associate": ("texas-lpc-associate-hours", "Texas LPC Associate hours", "LPC Associates in Texas", "Texas LPC Associate hours: 3,000 hours, 18 months, explained"),
    "us-ny-lmhc": ("new-york-lmhc-hours", "New York LMHC hours", "limited permit holders working toward the LMHC", "New York LMHC hours: 3,000 hours, 1,500 direct, explained"),
    "us-fl-rmhci": ("florida-registered-intern-hours", "Florida registered mental health counselor intern hours", "registered interns working toward the LMHC", "Florida mental health counselor intern hours: 1,500 + 100"),
    "us-pa-lpc": ("pennsylvania-lpc-hours", "Pennsylvania LPC hours", "supervisees working toward the LPC", "Pennsylvania LPC hours: 3,000 supervised hours explained"),
    "us-il-lcpc": ("illinois-lcpc-hours", "Illinois LCPC hours", "LPCs working toward the LCPC", "Illinois LCPC hours: 3,360 supervised hours explained"),
    MN: ("minnesota-lpc-lpcc-hours", "Minnesota LPC and LPCC hours", "counselors working toward the LPC or LPCC", "Minnesota LPC and LPCC hours: 2,000 and 4,000 explained"),
    "us-nc-lcmhca": ("north-carolina-lcmhca-hours", "North Carolina LCMHCA hours", "LCMHCAs working toward the LCMHC", "North Carolina LCMHCA hours: 3,000 hours, 2,000 direct"),
    "us-wa-lmhca": ("washington-lmhc-associate-hours", "Washington LMHC Associate hours", "associates working toward the LMHC", "Washington LMHCA hours: 3,000 hours, 1,200 direct"),
    "us-cacrep-2024-practicum": ("counseling-practicum-hours", "Counseling practicum hours", "counseling students in practicum", "Counseling practicum hours: 100 total, 40 direct (CACREP)"),
    "us-cacrep-2024-internship": ("counseling-internship-hours", "Counseling internship hours", "counseling students in internship", "Counseling internship hours: 600 total, 240 direct (CACREP)"),
    "ca-on-crpo-rp": ("ontario-rp-qualifying-hours", "Ontario RP (Qualifying) hours", "RP (Qualifying) registrants in Ontario", "Ontario RP (Qualifying) hours: 450 client, 100 supervision"),
    "ca-on-crpo-independent": ("ontario-independent-practice-hours", "Ontario RP independent practice hours", "RPs working toward independent practice", "Ontario RP independent practice: 1,000 + 150 hours explained"),
    "gb-bacp-accredited-r1": ("uk-bacp-accreditation-hours", "BACP accreditation hours (Route 1)", "counsellors applying for BACP accreditation through Route 1", "BACP accreditation hours: how the 450 practice hours work"),
    "au-pacfa-clinical": ("australia-pacfa-clinical-hours", "PACFA Clinical registration hours", "PACFA members applying for Clinical registration", "PACFA Clinical registration: 750 client hours explained"),
}
GROUPS = [("California", [k for k in PAGES if k.startswith("ca-bbs")]),
          ("Other US states", [k for k in PAGES if k.startswith(("tx-", "us-")) and "cacrep" not in k]),
          ("Students", [k for k in PAGES if "cacrep" in k]),
          ("Canada", [k for k in PAGES if k.startswith("ca-on")]),
          ("United Kingdom and Australia", ["gb-bacp-accredited-r1", "au-pacfa-clinical"])]

# One search description per page (no shared template text).
DESCS = {
    "ca-bbs-amft": "How the 3,000 AMFT hours split in California: 1,750 direct, 500 with couples and families, 104 weeks, and the 1,300 you can bring as an MFT Trainee.",
    "ca-bbs-apcc": "What counts toward the 3,000 APCC hours in California: 1,750 direct counseling, the limit on non-clinical work and 104 supervised weeks, from the BBS.",
    "ca-bbs-asw": "ASW to LCSW in California: 3,000 hours, at least 2,000 clinical, and the part that must be psychotherapy. Weekly limits and the BBS chart in one place.",
    "tx-bhec-lpc-associate": "Texas LPC Associates need 3,000 supervised hours, 1,500 of them direct, over at least 18 months. Monthly supervision and the BHEC source explained.",
    "us-ny-lmhc": "Working on a limited permit in New York? How the 3,000 LMHC hours break down, why 1,500 must be direct contact, and when you could finish.",
    "us-fl-rmhci": "Registered mental health counselor interns in Florida: 1,500 hours of face-to-face psychotherapy and 100 hours of supervision, with the official source.",
    "us-pa-lpc": "Pennsylvania LPC supervised experience: 3,000 hours, half of them direct. See the table, then estimate your finish date from your weekly pace.",
    "us-il-lcpc": "From LPC to LCPC in Illinois: 3,360 supervised hours, 1,680 of them direct service to clients. What counts, how long it takes and the state source.",
    MN: "Minnesota supervised practice: 2,000 hours for the LPC, 4,000 for the LPCC with 1,800 of client contact. Supervision, time limits and state sources.",
    "us-nc-lcmhca": "LCMHCA in North Carolina: 3,000 hours with at least 2,000 direct counseling. Supervision rules and a calculator for your own finish date.",
    "us-wa-lmhca": "Washington associates need 3,000 hours, 1,200 of them direct counseling. See what else counts and work out your finish date.",
    "us-cacrep-2024-practicum": "Counseling practicum under the 2024 standards: 100 clock hours, 40 with clients. What students log each week and how to plan the term.",
    "us-cacrep-2024-internship": "Counseling internship: 600 clock hours, 240 direct. See how many hours a week that means for your semester plan.",
    "ca-on-crpo-rp": "RP (Qualifying) in Ontario: 450 direct client contact hours and 100 hours of clinical supervision. What to record for CRPO.",
    "ca-on-crpo-independent": "Independent practice for Ontario RPs: 1,000 direct client contact hours and 150 hours of clinical supervision, with the CRPO source.",
    "gb-bacp-accredited-r1": "Applying for BACP accreditation through Route 1? How the 450 supervised practice hours work and when you could reach them.",
    "au-pacfa-clinical": "PACFA Clinical registration: 750 client contact hours and 75 hours of supervision. See the table and plan your finish date.",
}

# Not in the preset file. Minnesota Rules, part 2150.5010, subpart 4, items C, D, E, H, I and J.
MN_RULE = {"url": "https://www.revisor.mn.gov/rules/2150.5010/", "checked": "2026-12-26",
           "months": {"us-mn-lpc": (12, 36), "us-mn-lpcc": (24, 72)}, "live": 75, "phone": 25, "planDays": 30}
# Not in the preset file. BBS MFT FAQ (rev. 02/2025), questions 5, 7 and 9.
TRAINEE_FAQ = {"checked": "2026-12-26", "practicumHours": 150, "breakDays": 90}

# The direct answer at the top and the questions people actually ask, per page. Every number is checked against the preset.
COPY = {
    "ca-bbs-amft": ("You need 3,000 hours of supervised experience over at least 104 supervised weeks. At least 1,750 of them must be direct clinical counseling, and 500 of those with couples, families or children. Up to 1,300 can come from before your degree.", [
        ("Do hours from before my degree count?", "Yes, up to 1,300 hours earned as an MFT Trainee. At most 750 of those can be counseling and supervision together. The rest can only be non-clinical experience."),
        ("How much supervision do I need in a normal week?", "One hour of individual or triadic supervision, or two hours of group, in every setting where you claim hours that week. If you do more than 10 hours of direct counseling in a setting, you need one more unit there in the same week."),
        ("Do my hours expire?", "Yes. The BBS does not accept hours older than 6 years when it receives your application. The exception is up to 500 practicum hours from your time as a trainee."),
        ("Can I count a 50-hour week?", "Only 40 hours of it. That is the most you can be credited in any 7 consecutive days, across all your settings.")]),
    "ca-bbs-apcc": ("You need 3,000 hours of supervised experience over at least 104 supervised weeks, all of them after your degree. At least 1,750 must be direct clinical counseling, and at most 1,250 can be non-clinical.", [
        ("Do practicum hours count toward the 3,000?", "No. All 3,000 hours must be earned after the degree. That is different from the AMFT path, where some hours from before the degree count."),
        ("Does supervision count toward my hours?", "It is logged as non-clinical experience, so it counts inside the 1,250-hour maximum. No more than 6 hours of supervision are credited in one week."),
        ("Do my hours expire?", "Yes. The BBS does not accept hours older than 6 years when it receives your application for licensure.")]),
    "ca-bbs-asw": ("You need 3,000 hours of supervised experience over at least 104 supervised weeks. At least 2,000 must be clinical, and 750 of those must be face-to-face psychotherapy. No more than 1,000 can be non-clinical.", [
        ("Does my supervisor have to be an LCSW?", "For part of the time, yes. An LCSW must supervise at least 1,700 of your hours, and 13 of the 52 weeks with individual or triadic supervision."),
        ("How much supervision do I need in a normal week?", "One hour of individual or triadic supervision, or two hours of group. If you do more than 10 hours of direct clinical counseling in a setting that week, you need one more unit there."),
        ("Can I count more than 40 hours in a week?", "No. At most 40 hours are credited in any 7 consecutive days.")]),
    "tx-bhec-lpc-associate": ("You need 3,000 clock-hours of supervised experience as an LPC Associate, at least 1,500 of them direct client counseling. You can't finish in less than 18 months, even if you reach the hours sooner.", [
        ("How much supervision do I need each month?", "At least 4 hours of direct supervision every month."),
        ("Can I have two supervisors at the same time?", "Yes, up to two LPC supervisors at a time. Your supervisor records your hours in BHEC's online system, and hours can't be added after the supervisory relationship ends. Compare your own log with theirs before you part ways."),
        ("Do hours from before my associate license count?", "No. The experience has to be earned after the LPC Associate license is issued.")]),
    "us-ny-lmhc": ("You need 3,000 hours of supervised experience after your master's degree, and at least 1,500 of them must be direct contact with clients. In New York you earn them under a limited permit issued for a specific setting and supervisor.", [
        ("What if I split my hours between two settings?", "When you finish fewer than 3,000 hours in one setting, at least half of the hours there must be direct contact."),
        ("How much supervision do I need?", "On average 1 hour a week, or 2 hours every other week, in person. It can be individual or group."),
        ("Which form proves my hours?", "Each supervisor verifies your experience on the state's Form 4B. Your own log makes that form quick to fill in.")]),
    "us-fl-rmhci": ("You need 1,500 hours of face-to-face psychotherapy and 100 hours of supervision, over at least two years after your master's degree.", [
        ("Can I get the supervision done early?", "No. The 100 hours must be spread over at least 100 weeks, with at least 1 hour every two weeks."),
        ("Can all of my supervision be in a group?", "No. Each hour of group supervision must alternate with an hour of individual supervision."),
        ("How long is my intern registration valid?", "It is valid for 5 years and cannot be renewed, apart from a one-time hardship extension.")]),
    "us-pa-lpc": ("With a master's degree you need 3,000 hours of supervised clinical experience, and at least half of them, 1,500 hours, in client services. It takes no less than 2 years and no more than 6.", [
        ("How many hours can I count in a year?", "No more than 1,800 and no fewer than 500 in any 12-month period."),
        ("Do part-time jobs count?", "Yes, with a floor. A setting counts when you work there 30 to 40 hours a week for at least 3 months, or at least 15 hours a week for at least 6 months."),
        ("What if I have a doctoral degree?", "With a qualifying doctorate the total is 2,400 hours, 1,200 of them after the degree.")]),
    "us-il-lcpc": ("You need 3,360 hours of supervised experience after your counseling degree, and at least 1,680 of them must be direct service to clients. The shortest path is 2 years.", [
        ("Why 3,360 hours?", "Illinois counts one year of full-time experience as 1,680 clock hours, earned in no less than 52 weeks. Two of those years make 3,360."),
        ("How much supervision do I need?", "At least 4 hours per month on average."),
        ("What should I keep for each job?", "Separate totals. A separate VE-LCPC form is submitted for each site, each supervisor and each experience.")]),
    "us-nc-lcmhca": ("You need 3,000 hours of supervised practice, and at least 2,000 of them must be direct counseling. You also need at least 100 hours of clinical supervision, 75 of them individual.", [
        ("How much supervision goes with a full-time week?", "For every 40 hours of practice, at least 1 hour of individual or 2 hours of group supervision. At least three-quarters of all supervision hours must be individual."),
        ("Can I work faster than full time?", "No. Experience is gained at no more than 40 hours per week."),
        ("What if I change jobs?", "Each work setting needs its own supervision contract, and supervisors file a report each quarter.")]),
    "us-wa-lmhca": ("You need 3,000 hours of postgraduate experience, including at least 1,200 hours of direct counseling and 100 hours of immediate supervision. The rule also accepts 36 months of full-time counseling instead of the 3,000 hours.", [
        ("Does a CACREP degree shorten the path?", "Yes. Graduates of a CACREP-accredited program are credited with 50 hours of supervision and 500 hours of experience. Ask the Department of Health how that applies to your direct hours."),
        ("I worked as a substance use disorder professional. Does that help?", "With at least three years of that practice within the prior 10 years, you need 2,700 hours.")]),
    "us-cacrep-2024-practicum": ("The 2024 CACREP Standards ask for 100 clock hours of practicum, and at least 40 of them in direct service with clients, over an academic term of at least eight weeks. Your program can ask for more.", [
        ("How much supervision do I get during practicum?", "On average 1 hour a week of individual or triadic supervision, plus 1.5 hours a week in a group."),
        ("Does supervision count toward the 100 hours?", "Programs handle this differently. Ask yours, and log supervision separately so you can count it either way.")]),
    "us-cacrep-2024-internship": ("The 2024 CACREP Standards ask for 600 clock hours of internship, and at least 240 of them in direct service with clients. It starts after the practicum, and your program can ask for more.", [
        ("How much supervision do I get during internship?", "On average 1 hour a week of individual or triadic supervision, plus 1.5 hours a week in a group."),
        ("Does supervision count toward the 600 hours?", "Programs handle this differently. Ask yours, and log supervision separately so you can count it either way.")]),
    "ca-on-crpo-rp": ("To move from RP (Qualifying) to RP you need 450 hours of direct client contact and 100 hours of clinical supervision. At least 50 of the supervision hours must be individual or dyadic.", [
        ("Does a 50-minute session count as an hour?", "Yes. CRPO counts a standard 45- or 50-minute session as one hour."),
        ("How big can a supervision group be?", "Reported group supervision may not include more than 8 supervisees."),
        ("Do hours from my training count?", "Hours count if they took place after the education program accepted by CRPO began.")]),
    "ca-on-crpo-independent": ("To practise independently you need 1,000 hours of direct client contact and 150 hours of clinical supervision. At least 75 of the supervision hours must be individual or dyadic.", [
        ("Do I start again from zero after becoming an RP?", "No. The 150 supervision hours include the 100 hours you used to transfer to RP."),
        ("Does a 50-minute session count as an hour?", "Yes. CRPO counts a standard 45- or 50-minute session as one hour."),
        ("How often should I meet my supervisor?", "CRPO recommends about one hour every two weeks. It is a recommendation, not a minimum.")]),
    "gb-bacp-accredited-r1": ("You need at least 450 hours of supervised practice, built up over three to six years, and at least 150 of them after your core training. You also need at least 1.5 hours of supervision in every month of that period.", [
        ("When does the 150-hour count start?", "On the date on your core training award certificate."),
        ("Do the three to six years have to be consecutive?", "Not necessarily. But you must have practised for at least three years when you apply."),
        ("Is there a training requirement as well?", "Yes, at least 450 tutor contact hours of practitioner training. These are separate from your practice hours.")]),
    "au-pacfa-clinical": ("You need 750 client hours and 75 hours of supervision since you graduated, over at least two years. At least half of the supervision must be individual.", [
        ("Does peer supervision count?", "No. Peer supervision does not count toward the 75 hours."),
        ("Is the PACFA portal log enough?", "No. PACFA asks for supervisor signatures on its own verification form or a signed letter. Hours logged in its portal alone are not enough.")]),
}
# Page-specific line in the app section; the others use the default text.
APP_LINE = {
    "ca-bbs-amft": "Clinical Hours Log has separate presets for AMFT and MFT Trainee, with the BBS source linked. The trainee log reminds you when you pass the 750 or 1,300 hour maximum. Copy last week's sessions in one go and have your supervisor sign a PDF on screen. No account and no client data.",
    MN: "Clinical Hours Log has presets for both the Minnesota LPC and LPCC, with the state source linked. Log a session in a few taps, copy last week's sessions in one go and have your supervisor sign a PDF on screen. No account and no client data.",
}
APP_DEFAULT = "Clinical Hours Log has these goals built in, with the source linked. Log a session in a few taps, copy last week's sessions in one go and have your supervisor sign a PDF on screen. No account and no client data."


def num(x):
    return f"{x:,.0f}" if float(x).is_integer() else f"{x:g}"


def date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def load():
    found = {}
    for path in (APP / "research/presets-global-draft.json", APP / "Resources/Presets/presets.json"):
        if path.exists():
            found.update({p["id"]: p for p in json.loads(path.read_text(encoding="utf-8"))["presets"]})
    return found


def app_presets():
    return json.loads((APP / "Resources/Presets/presets.json").read_text(encoding="utf-8"))["presets"]


def live():
    products = json.loads((ROOT / "tools/products.json").read_text(encoding="utf-8"))["products"]
    return any(p["status"] == "live" and p.get("appStoreId") == APP_ID for p in products)


def guard(preset_id, text, facts):
    """Stop the build when a sentence has a number that is not in the preset (or in the listed official facts)."""
    known = {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", facts)}
    for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        if float(n.rstrip(",").replace(",", "")) not in known:
            raise SystemExit(f"{preset_id}: {n} is not in the preset: {text}")


def header():
    """Brand and mark of the existing pages, so the design stays in one place."""
    page = (ROOT / "elektrik-limiti/support/index.html").read_text(encoding="utf-8")
    top = page[page.index('<header class="wrap site-header">'):page.index("<nav")]
    menu = ('<button class="menu-btn" type="button" popovertarget="menu" aria-label="Open menu"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" '
            'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M3 7h16M3 15h16"/></svg></button>\n')
    nav = menu + ('<nav class="nav" id="menu" popover aria-label="Guides"><a href="/clinical-hours-log/">/app</a><a href="/clinical-hours-log/hours/">/hours</a>'
           '<a href="/clinical-hours-log/calculator/">/calculator</a><a href="/clinical-hours-log/template/">/template</a></nav>')
    return top.replace('href="/"', 'href="/en/"', 1) + nav + "\n</header>"


HEADER = header()
FOOTER = """<footer class="site-footer">
<div class="wrap">
<span>We Code Future is the studio name of independent developer Cumhur Çetinkaya. © 2026</span>
<span class="foot-links"><a href="/clinical-hours-log/">Clinical Hours Log</a><a href="/clinical-hours-log/support/#en">Support</a><a href="/clinical-hours-log/privacy/#en">Privacy</a></span>
<a class="mono" href="mailto:destek@wecodefuture.net">destek@wecodefuture.net</a>
</div>
</footer>"""
BUILT = []


def sec(html, attr=""):
    return f'<section class="doc-section"{attr}>{html}</section>\n'


def write(slug, title, desc, crumb, top, app, faq=None, tail="", script=""):
    """One page: content, the app section, questions, then related links and sources."""
    assert len(title) <= 60 and 90 <= len(desc) <= 155, (slug, len(title), len(desc))
    url = f"{BASE}/clinical-hours-log/{slug}/"
    crumbs = [("Clinical Hours Log", f"{BASE}/clinical-hours-log/")]
    if slug not in ("hours", "calculator", "template", "supervision-hours-tracker"):
        crumbs.append(("Hours by license", f"{BASE}/clinical-hours-log/hours/"))
    crumbs.append((crumb, url))
    image = f"{BASE}/assets/img/og-clinical-hours-log.png"
    studio = {"@type": "Organization", "name": "We Code Future", "url": f"{BASE}/en/"}
    graph = [{"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)]},
        {"@type": "Article", "headline": title, "description": desc, "inLanguage": "en", "mainEntityOfPage": url, "image": image,
         "datePublished": sitemap.first_date(ROOT, f"clinical-hours-log/{slug}/index.html"), "dateModified": UPDATED, "author": studio, "publisher": studio}]
    body = top + app
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
        body += sec("<h2>Common questions</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq))
    body += tail
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    banner = f'<meta name="apple-itunes-app" content="app-id={APP_ID}">\n' if live() else ""
    trail = " / ".join(f'<a href="{u[len(BASE):]}">{e(n)}</a>' for n, u in crumbs[:-1])
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#0A0E13">
{banner}<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:locale" content="en_US">
<meta property="og:site_name" content="We Code Future">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/style.css?v=6">
<link rel="stylesheet" href="/clinical-hours-log/guides.css?v=3">
<script type="application/ld+json">{ld}</script>
</head>
<body class="t-klinik">
{HEADER}

<main class="doc">
<p class="trail mono">{trail}</p>
{body}</main>

{FOOTER}
{script}</body></html>
"""
    (OUT / slug).mkdir(parents=True, exist_ok=True)
    (OUT / slug / "index.html").write_text(html, encoding="utf-8")
    BUILT.append(slug)


def cta(campaign, text):
    if live():
        link = f'<a class="btn btn-primary" href="https://apps.apple.com/app/id{APP_ID}?pt=129851323&amp;ct={campaign}&amp;mt=8">Download on the App Store</a>'
    else:
        link = '<a class="btn btn-ghost" href="/clinical-hours-log/">See the iPhone app we are building</a>'
    return sec(f"<h2>Keep the count on your iPhone</h2><p>{text}</p><p>{link}</p>")


def calculator(total=3000, months=0, weeks=0):
    floor = ""
    if weeks:
        floor = f'<label>Supervised weeks so far (minimum {weeks})<input id="c-done" type="number" min="0" value="0" inputmode="numeric"></label>'
    elif months:
        floor = f'<label>Months so far (minimum {months})<input id="c-done" type="number" min="0" value="0" inputmode="numeric"></label>'
    return f"""<form class="calc" data-weeks="{weeks}" data-months="{months}" onsubmit="return false">
<label>Hours you need<input id="c-total" type="number" min="1" value="{num(total).replace(',', '')}" inputmode="decimal"></label>
<label>Hours so far<input id="c-now" type="number" min="0" value="0" inputmode="decimal"></label>
<label>Hours per week you log<input id="c-week" type="number" min="1" value="{10 if total <= 1000 else 20}" inputmode="decimal"></label>
{floor}
<output id="c-out" aria-live="polite"></output>
</form>
<p class="muted small">An estimate from the numbers you type. Nothing you type leaves this page.</p>"""


CALC_JS = '<script src="/clinical-hours-log/calculator.js?v=1" defer></script>\n'


def span(weeks):
    months = max(1, round(weeks * 12 / 52))
    years, rest = divmod(months, 12)
    if months < 24:
        return f"{months} month" + ("s" if months > 1 else "")
    return f"{years} years" + (f" {rest} month" + ("s" if rest > 1 else "") if rest else "")


def grid(head, rows):
    return ('<div class="scroll"><table class="grid"><thead><tr>' + "".join(f'<th scope="col">{h}</th>' for h in head) + "</tr></thead><tbody>"
            + "".join(f'<tr><th scope="row">{r[0]}</th>' + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in rows) + "</tbody></table></div>")


def pace(total, direct=None, weeks=0, months=0):
    """Weekly pace against the time it takes. Plain arithmetic on the preset numbers."""
    floor = weeks or math.ceil(months * 52 / 12)
    label = f"{weeks} supervised weeks" if weeks else f"{months} months"
    clients = direct == total
    direct = None if clients else direct
    rows, steps = [], (15, 20, 25, 30, 40) if total >= 2000 else (10, 15, 20, 25) if total >= 1500 else (5, 8, 10, 15)
    if total / steps[0] <= floor:  # even the slowest step ends at the minimum time: show the range below it
        steps = (2, 3, 4, 5)
    for h in steps:
        need = math.ceil(total / h)
        time = f"{label} (the minimum)" if need <= floor else f"{need} weeks, about {span(need)}"
        rows.append([f"{h} hours"] + ([f"{math.ceil(h * direct / total)} hours"] if direct else []) + [time])
    text = "<p>At a steady pace, with every hour counting and no breaks:</p>" + grid(["Client hours a week" if clients else "You log each week"] + (["Direct, at least"] if direct else []) + ["You finish after"], rows)
    if floor:
        text += (f"<p>To finish in the minimum time of {label}, plan about {math.ceil(total / floor)} hours a week"
                 + (f", {math.ceil(direct / floor)} of them direct" if direct else "") + ".</p>")
    return text


def terms(total, direct, lengths):
    return ("<p>The same hours, spread over different terms:</p>" + grid(["Length", "Hours a week", "Direct, at least"], [
        [name, f"{total / w:.1f}".removesuffix(".0"), f"{direct / w:.1f}".removesuffix(".0")] for name, w in lengths]))


def exception(r):
    found = re.search(r"\((exception: [^)]*)\)", r["text"])
    return f" ({found[1]})" if found else ""


RULES = {
    "maxCreditedHoursRollingDays": lambda r: f"At most {num(r['hours'])} hours are credited in any {r['days']} consecutive days, all settings combined.",
    "maxCreditedSupervisionPerWeek": lambda r: f"At most {num(r['hours'])} hours of supervision are credited in a week.",
    "minSupervisionUnitPerWeekPerSite": lambda r: "Each week in each work setting needs at least one unit of supervision (1 hour individual or triadic, or 2 hours group)"
        + (f", plus one more unit when direct counseling there passes {num(r['extraUnitIfDirectHoursInSiteWeekExceed'])} hours." if r.get("extraUnitIfDirectHoursInSiteWeekExceed") else "."),
    "minWeeksWithIndividualOrTriadicSupervision": lambda r: f"At least {r['weeks']} weeks must include individual or triadic supervision.",
    "maxHourAgeYearsAtApplication": lambda r: f"Hours older than {r['years']} years when the board receives your application are not accepted{exception(r)}.",
    "minSupervisionHoursPerMonth": lambda r: f"At least {num(r['hours'])} hours of supervision are required each month.",
}


def clean_note(note):
    """Keep the fact, drop what is about our app or our own checking."""
    if re.search(r"weekly log|MFT Trainee", note):
        return ""
    note = re.sub(r"\s*\([^()]*(?:not modeled|not covered|no supervisor license|averages,|the policy speaks|a recommendation, not)[^()]*\)", "", note)
    parts = re.split(r"(?<=[.;]) (?=[A-Z])", note)
    parts = [x for x in parts if not re.search(r"\bapp\b|\bpreset\b|\bLII\b|^Source|goal alone|rolling|^Change your goals|^Log 1 hour", x)]
    text = " ".join(parts).strip().replace(", so there is no monthly reminder", "")
    return text if not text or text.endswith(".") else text + "."


def source_name(u):
    host, _, path = u.split("//")[1].partition("/")
    last = path.split("?")[0].rstrip("/").split("/")[-1]
    return host.removeprefix("www.") + (" · " + last if last and last != "readFile.asp" else "")


def source_section(urls, checked):
    links = "".join(f'<li><a href="{e(u)}" rel="nofollow">{e(source_name(u))}</a></li>' for u in dict.fromkeys(urls))
    return sec(f'<h2>Sources</h2><ul class="sources">{links}</ul><p class="muted small">Rules last checked: {date(checked)}. A summary, not legal advice. '
               "Rules change and your own path can differ, so confirm with the organization itself. We are not affiliated with or endorsed by it.</p>")


def preset_sources(p):
    return [p["sourceURL"]] + [c["sourceURL"] for c in p["categories"]] + [r["sourceURL"] for r in p["rules"]]


def direct_goal(p):
    return next((c["minHours"] for c in p["categories"] if c.get("role") == "direct" and not c["parentId"] and c["minHours"]), None)


def bullets(items):
    return "<ul>" + "".join(f"<li>{e(t)}</li>" for t in items) + "</ul>"


def guide(p, by_id):
    slug, name, who, title = PAGES[p["id"]]
    answer, faq = COPY[p["id"]]
    total, direct = p["totalHoursTarget"], direct_goal(p)
    facts = json.dumps({k: v for k, v in p.items() if k not in ("sourceURL", "unknown")}, ensure_ascii=False)
    for text in [answer, title, DESCS[p["id"]]] + [x for pair in faq for x in pair]:
        guard(p["id"], text, facts + (" 50" if "50-hour week" in text else ""))
    rows = [("<strong>Total</strong>", f"<strong>{num(total)} hours</strong>")]
    for c in [c for c in p["categories"] if not c["parentId"]]:
        kids = [k for k in p["categories"] if k["parentId"] == c["id"]]
        for item, depth in [(c, 0)] + [(k, 1) for k in kids if k["minHours"] or k["maxHours"]]:
            need = (f"at least {num(item['minHours'])} hours" if item["minHours"] else
                    f"at most {num(item['maxHours'])} hours" if item["maxHours"] else "no minimum listed")
            if depth == 0 and item["countsTowardTotal"] is False:
                need += " (not part of the total)"
            rows.append((("<span class=\"sub\">" if depth else "<span>") + e(item["name"]) + "</span>", need))
    weeks, months = p.get("minSupervisedWeeks") or 0, p.get("minMonths") or 0
    if weeks:
        rows.append(("Supervised weeks", f"at least {weeks}"))
    if months:
        rows.append(("Time", f"at least {months} months"))
    table = "<table><tbody>" + "".join(f"<tr><th scope=\"row\">{a}</th><td>{b}</td></tr>" for a, b in rows) + "</tbody></table>"
    rules = [RULES[r["type"]](r) for r in p["rules"] if r["type"] in RULES] + [t for t in map(clean_note, p["informationalOnly"]) if t]
    top = sec(f'<h1>{e(name)}</h1><p class="answer">{e(answer)}</p>\n<p class="muted small">From the {e(p["board"])}. Rules last checked: {date(p["verifiedOn"])}.</p>\n'
              f"<h2>The requirements</h2>{table}" + (f"<h2>Rules to plan around</h2>{bullets(rules)}" if rules else ""))
    if p["id"] == "ca-bbs-amft":
        top += trainee(by_id["ca-bbs-mft-trainee"])
    if "practicum" in p["id"]:
        plan = terms(total, direct, [(f"{w} weeks", w) for w in (8, 10, 12, 15)])
    elif "internship" in p["id"]:
        plan = terms(total, direct, [("One 15-week term", 15), ("Two 10-week terms", 20), ("Two 15-week terms", 30), ("Three 15-week terms", 45)])
    else:
        plan = pace(total, direct, weeks, months)
    top += sec(f"<h2>When could you finish?</h2>{plan}<h3>With your own numbers</h3>{calculator(total, months, weeks)}")
    write(slug, title, DESCS[p["id"]], name, top, cta("guide-" + slug[:20], APP_LINE.get(p["id"], APP_DEFAULT)), faq,
          related(p["id"]) + source_section(preset_sources(p), p["verifiedOn"]), CALC_JS)


def trainee(p):
    """MFT Trainee section of the AMFT page, from the ca-bbs-mft-trainee preset."""
    cap = {r["type"]: r.get("hours") for r in p["rules"]}
    total, talk = cap["maxHoursBeforeDegree"], cap["maxCounselingAndSupervisionBeforeDegree"]
    notes = [t for t in p["informationalOnly"] if not t.startswith("After the degree")]
    assert (total, talk) == (1300, 750) and len(notes) == 3, "the MFT Trainee preset changed: review this section"
    f = TRAINEE_FAQ
    items = [notes[0], f"To counsel clients you must be enrolled in a practicum course. The exception is a break shorter than {f['breakDays']} days, with practicum right before it and practicum or your degree right after it.",
             "Each week in each work setting needs one unit of supervision (1 hour individual or triadic, or 2 hours group), plus one unit for every 5 hours of direct counseling. The extra units may be averaged over your time in that setting.",
             notes[2], "The weekly limits are the same as for associates: 40 hours in any 7 consecutive days and 6 hours of supervision.",
             f"Your degree has its own practicum minimum of {f['practicumHours']} face-to-face hours. Phone sessions don't count toward it, but they can count toward licensure."]
    return sec(f"""<h2>MFT Trainee: hours before your degree</h2>
<p>Up to {num(total)} of the 3,000 hours can be earned before your degree is awarded. That is a maximum, not a target you have to reach.</p>
<table><tbody><tr><th scope="row"><strong>All hours before the degree</strong></th><td><strong>at most {num(total)} hours</strong></td></tr>
<tr><th scope="row"><span class="sub">Counseling and supervision together</span></th><td>at most {num(talk)} hours</td></tr>
<tr><th scope="row"><span class="sub">Everything above that</span></th><td>non-clinical experience only</td></tr></tbody></table>
{bullets(items)}
<p>Once you graduate, the associate rules on this page apply. With the full {num(total)} trainee hours, {num(3000 - total)} are still ahead of you.</p>
<p class="muted small">From the BBS FAQ for MFT Trainees and Associates, questions 2 to 7, 9, 26 and 37. Checked: {date(f['checked'])}.</p>""", ' id="mft-trainee"')


def minnesota(by_id):
    """One page for two presets, plus the time limits and plan rules that are only in the state rule."""
    lpc, lpcc = by_id["us-mn-lpc"], by_id["us-mn-lpcc"]
    r, slug, (_, name, _, title) = MN_RULE, PAGES[MN][0], PAGES[MN]
    sup = {p["id"]: next(c["minHours"] for c in p["categories"] if c["role"] == "supervision") for p in (lpc, lpcc)}
    client = direct_goal(lpcc)
    (a0, a1), (b0, b1) = r["months"]["us-mn-lpc"], r["months"]["us-mn-lpcc"]
    assert (lpc["totalHoursTarget"], lpcc["totalHoursTarget"], client, *sup.values()) == (2000, 4000, 1800, 100, 200), "Minnesota presets changed: review this page"
    for p, low in ((lpc, a0), (lpcc, b0)):
        assert p["minMonths"] in (None, low), "the preset and MN_RULE disagree on the minimum time"
    answer = (f"The LPC takes {num(lpc['totalHoursTarget'])} hours of supervised practice after your degree, with {num(sup['us-mn-lpc'])} hours of supervision, over {a0} to {a1} months. "
              f"The LPCC takes {num(lpcc['totalHoursTarget'])} hours, at least {num(client)} of them client contact, with {num(sup['us-mn-lpcc'])} hours of supervision, over {b0} to {b1} months.")
    table = grid(["", "LPC", "LPCC"], [
        ["Supervised practice", f"<strong>{num(lpc['totalHoursTarget'])} hours</strong>", f"<strong>{num(lpcc['totalHoursTarget'])} hours</strong>"],
        ["Clinical client contact", "no minimum listed", f"at least {num(client)} hours"],
        ["Supervision received", f"{num(sup['us-mn-lpc'])} hours", f"{num(sup['us-mn-lpcc'])} hours"],
        ["How often", "4 to 8 hours for every 160 hours of practice", "2 hours for every 40 hours of practice, spread evenly"],
        ["Individual supervision", "at least half", "at least half"],
        ["Time", f"{a0} to {a1} months in a row", f"{b0} to {b1} months in a row"]])
    rules = ["All of the practice comes after your degree, paid or volunteer, under a supervisor the board approves.",
             "You practice under a supervision plan. The board has its own form for it, and approves the plan.",
             f"A new supervisor, a new job or a big change in your work means a new plan within {r['planDays']} days.",
             "At the end your supervisor confirms on a board form that you completed the plan."]
    top = sec(f'<h1>{e(name)}</h1><p class="answer">{e(answer)}</p>\n<p class="muted small">From Minnesota Statutes and Rules for the {e(lpc["board"])}. Rules last checked: {date(r["checked"])}.</p>\n'
              f"<h2>LPC and LPCC side by side</h2>{table}<h2>Rules to plan around</h2>{bullets(rules)}")
    slow = math.ceil(lpc["totalHoursTarget"] / (a1 * 52 / 12))
    top += sec(f"<h2>When could you finish?</h2><h3>LPC: {num(lpc['totalHoursTarget'])} hours</h3>{pace(lpc['totalHoursTarget'], None, 0, a0)}"
               f"<h3>LPCC: {num(lpcc['totalHoursTarget'])} hours</h3>{pace(lpcc['totalHoursTarget'], client, 0, b0)}"
               f"<h3>With your own numbers</h3>{calculator(lpcc['totalHoursTarget'])}<p>For the LPC, type {num(lpc['totalHoursTarget'])} as your goal. The calculator does not know the minimum time, so compare the date with the tables.</p>")
    faq = [("Is there a deadline for the hours?", f"Yes. Supervision must be completed in no more than {a1} consecutive months for the LPC and {b1} for the LPCC. For either license that works out at about {slow} hours a week on average."),
           ("What happens if I change jobs or supervisors?", f"Send the board a new supervision plan within {r['planDays']} days. If you don't, the hours you work in the meantime don't count."),
           ("Can supervision be online?", f"Yes. At least {r['live']} percent must be in person or by real-time two-way video, and the board must allow you to do all of it by video. The other {r['phone']} percent may be by telephone or another audio device."),
           ("Do supervision hours count toward the total?", "The rule doesn't say it in so many words, so ask the board. Log supervision in its own category and you can answer either way.")]
    write(slug, title, DESCS[MN], name, top, cta("guide-" + slug[:20], APP_LINE[MN]), faq,
          related(MN) + source_section(preset_sources(lpc) + preset_sources(lpcc), r["checked"]), CALC_JS)


def related(page_id):
    """The nearest guides, then the tools every page links to. The full list is one click away."""
    ids = [i for _, group in GROUPS if page_id in group for i in group]
    at = ids.index(page_id)
    near = (ids[at + 1:] + ids[:at])[:4]
    links = [(f"/clinical-hours-log/{PAGES[i][0]}/", PAGES[i][1]) for i in near]
    if page_id.startswith("ca-bbs"):
        links.insert(0, ("/clinical-hours-log/bbs-weekly-log/", "How to fill in a BBS weekly log"))
    links += [("/clinical-hours-log/hours/", "Hours for every license we cover"), ("/clinical-hours-log/supervision-hours-tracker/", "Supervision hours tracker: app or spreadsheet"),
              ("/clinical-hours-log/template/", "Free log template for Excel and Google Sheets")]
    return sec("<h2>Related guides</h2><ul>" + "".join(f'<li><a href="{u}">{e(n)}</a></li>' for u, n in links) + "</ul>")


def tools(skip):
    links = [("hours", "Hours by license"), ("calculator", "Finish date calculator"), ("template", "Free log template"), ("bbs-weekly-log", "BBS weekly log, column by column"),
             ("supervision-hours-tracker", "Supervision hours tracker: app or spreadsheet")]
    return sec("<h2>Related guides</h2><ul>" + "".join(f'<li><a href="/clinical-hours-log/{s}/">{e(n)}</a></li>' for s, n in links if s != skip) + "</ul>")


def weekly_log(by_id):
    """BBS weekly log: columns and limits come from the verified California presets."""
    top = sec('''<h1>BBS weekly log: what goes in each column</h1>
<p class="answer">Direct counseling goes in column A. Everything non-clinical, including supervision, goes in column B. A plus B is C, your total for the week. A1, B1 and B2 only show part of A or B, so leave them out of the sum.</p>
<p>California associates and MFT Trainees write their supervised hours on this form. Below you can see which hours belong in which column. The official form is on the BBS website; this is a plain-language guide to it.</p>
<h2>How to fill it in</h2>
<ol><li>Use a separate log for each supervisor and for each work setting. One form has room for ten weeks, one per "Week of" space.</li><li>Write your direct hours in A and your non-clinical hours in B.</li><li>Add A and B and write the result in C.</li><li>Have your supervisor sign for each week.</li><li>Keep the logs. Do not send them to the BBS unless it asks for them.</li></ol>''')
    urls = []
    for i, heading, more in (("ca-bbs-amft", "Columns for AMFTs and MFT Trainees", "All California AMFT and MFT Trainee hours"),
                             ("ca-bbs-apcc", "Columns for APCCs", "All California APCC hours"), ("ca-bbs-asw", "Columns for ASWs", "All California ASW hours")):
        p = by_id[i]
        rows = "".join(f'<tr><th scope="row">{e(c["name"])}</th><td>{e(c["boardLogColumn"])}</td></tr>' for c in p["categories"] if c.get("boardLogColumn"))
        form = next((c["sourceURL"] for c in p["categories"] if "log" in c["sourceURL"]), p["sourceURL"])
        urls.append(form)
        top += sec(f'<h2>{heading}</h2><table><tbody>{rows}</tbody></table><p class="small"><a href="/clinical-hours-log/{PAGES[i][0]}/">{more}</a></p>')
    p = by_id["ca-bbs-amft"]
    write("bbs-weekly-log", "BBS weekly log: columns for AMFT, APCC and ASW hours", "Which hours go in column A, B and C of the California BBS weekly log, where supervision belongs, and how long to keep it. For AMFT, APCC and ASW.", "BBS weekly log",
          top, cta("guide-weekly-log", "Clinical Hours Log keeps these columns while you log, and lays out a weekly summary you can copy onto your form (Premium). It is not the official form."),
          [("Does supervision go in column A or B?", "In B. On the AMFT and APCC logs, individual or triadic supervision and group supervision are sub-categories of B. On the ASW log, direct supervisor contact is counted in B."),
           ("Do I send the weekly logs to the BBS?", "Keep them. The BBS asks you to hold on to your weekly logs unless it requests them."),
           ("Do I need a new log when I change supervisors?", "Yes. The form asks for a separate log for each supervisor and for each work setting."),
           ("How many hours can I count in one week?", f"At most {num(next(r['hours'] for r in p['rules'] if r['type'] == 'maxCreditedHoursRollingDays'))} hours in any 7 consecutive days, all settings combined.")],
          tools("bbs-weekly-log") + source_section(urls, p["verifiedOn"]))


def tracker():
    count = len(app_presets())
    top = sec(f'''<h1>Supervision hours tracker for counselors, therapists and social workers</h1>
<p class="answer">A good tracker does three things: it uses the categories of your license, it gives you a total you can trust, and it gets a signature before everyone forgets the week. Paper, a spreadsheet and an app can all do that. The difference is how much of it you do by hand.</p>
<h2>Spreadsheet or app?</h2>
''' + grid(["What you need", "Spreadsheet", "Clinical Hours Log"], [
        ["Log after a session", "Open the file, add a row", "3 taps, or tell Siri"],
        ["The same clients every week", "Copy and paste the rows", "Copy last week, uncheck what did not happen"],
        ["Categories for your license", "You set them up", f"{count} presets with the official source, or your own"],
        ["Two licenses at once", "Two files", "One entry saved to both logs (Premium)"],
        ["Finish date", "Your own formula", "Estimated from your last 8 weeks"],
        ["Supervisor signature", "Print it", "Signed on your screen, saved as PDF"],
        ["Your old hours", "Already there", "Imported from CSV, free"],
        ["Price", "Free", "Free up to 40 entries, then Premium"]]))
    top += sec('''<h2>What to write down every time</h2><ul><li>The date and how long it took.</li><li>The type of hours: direct, non-clinical, individual or group supervision.</li><li>Who supervised you and where you worked.</li></ul><p>Leave out client names and anything that could identify a client.</p>
<h2>A weekly routine that holds up</h2><ol><li>Log on the day itself. Ten sessions are hard to rebuild on Friday.</li><li>Once a week, compare your direct hours with your supervision hours. Many boards set a minimum of supervision for each week or month.</li><li>Get the week or month signed while your supervisor still remembers it.</li><li>Keep a copy somewhere else, so a lost laptop or a job you have left does not take your record with it.</li></ol>
<p>Start with the <a href="/clinical-hours-log/template/">free spreadsheet</a>, or <a href="/clinical-hours-log/hours/">find the hours for your license</a>.</p>''')
    write("supervision-hours-tracker", "Supervision hours tracker for LPC, LMFT and LCSW candidates", "Track supervised hours for LPC, LMFT, LCSW or LMHC: what to record, how a spreadsheet compares with an app, and how to get hours signed on time.", "Supervision hours tracker",
          top, cta("guide-tracker", "No account, no client data. Your first 40 entries, the finish date, one signed PDF and CSV export are free."),
          [("How do I track supervision hours for licensure?", "Write down the date, duration, type of hours, supervisor and work setting after every session, add them up by category each week, and have your supervisor sign regularly."),
           ("Will my board accept an app's PDF?", "Boards decide which forms and signatures they accept, and many have their own form. Use the PDF for your records and copy the totals onto the form your board asks for."),
           ("Can the same hours count for two licenses?", "Sometimes, but that is up to each board. Ask both before you rely on it.")],
          tools("supervision-hours-tracker"))


def xlsx(path):
    """A small real workbook: log sheet + totals with formulas. Built by hand, so no extra packages are needed."""
    def s(ref, t, st=0):
        return f'<c r="{ref}" t="inlineStr" s="{st}"><is><t>{e(t)}</t></is></c>'
    head = ["Date", "Hours", "Category", "Supervisor", "Site"]
    log = '<row r="1">' + "".join(s(f"{'ABCDE'[i]}1", h, 1) for i, h in enumerate(head)) + "</row>"
    log += "".join(f'<row r="{r}"><c r="A{r}" s="2"/><c r="B{r}" s="3"/></row>' for r in range(2, 1001))
    cats = ["Direct client hours", "Supervision", "Other hours"]
    tot = '<row r="1">' + s("A1", "Category", 1) + s("B1", "Hours", 1) + s("C1", "Goal", 1) + s("D1", "Left", 1) + "</row>"
    for r, c in enumerate(cats, 2):
        tot += f'<row r="{r}">{s(f"A{r}", c)}<c r="B{r}" s="3"><f>SUMIF(Log!C:C,A{r},Log!B:B)</f></c><c r="C{r}" s="3"/><c r="D{r}" s="3"><f>IF(C{r}="","",MAX(0,C{r}-B{r}))</f></c></row>'
    tot += f'<row r="6">{s("A6", "All hours", 1)}<c r="B6" s="3"><f>SUM(Log!B:B)</f></c></row>'
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    sheet = lambda rows, widths, extra="": f'<?xml version="1.0" encoding="UTF-8"?><worksheet {ns}><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>' + "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths, 1)) + f"</cols><sheetData>{rows}</sheetData>{extra}</worksheet>"
    valid = '<dataValidations count="1"><dataValidation type="list" allowBlank="1" sqref="C2:C1000"><formula1>Totals!$A$2:$A$4</formula1></dataValidation></dataValidations>'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
        "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<?xml version="1.0" encoding="UTF-8"?><workbook {ns} xmlns:r="{rel}"><sheets><sheet name="Log" sheetId="1" r:id="rId1"/><sheet name="Totals" sheetId="2" r:id="rId2"/></sheets><calcPr fullCalcOnLoad="1"/></workbook>',
        "xl/_rels/workbook.xml.rels": f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{rel}/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="{rel}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": f'<?xml version="1.0" encoding="UTF-8"?><styleSheet {ns}><numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy\\-mm\\-dd"/></numFmts><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="4"><xf/><xf fontId="1" applyFont="1"/><xf numFmtId="164" applyNumberFormat="1"/><xf numFmtId="2" applyNumberFormat="1"/></cellXfs></styleSheet>',
        "xl/worksheets/sheet1.xml": sheet(log, [14, 10, 30, 24, 24], valid),
        "xl/worksheets/sheet2.xml": sheet(tot, [30, 12, 12, 12]),
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def hub(by_id):
    def row(i):
        if i == MN:
            return [[f'<a href="/clinical-hours-log/{PAGES[MN][0]}/">Minnesota {k}</a>', f'{num(p["totalHoursTarget"])} hours', f'{num(direct_goal(p))} hours' if direct_goal(p) else "not listed",
                     f'{MN_RULE["months"][p["id"]][0]} months'] for k, p in (("LPC", by_id["us-mn-lpc"]), ("LPCC", by_id["us-mn-lpcc"]))]
        p = by_id[i]
        least = f'{p["minSupervisedWeeks"]} weeks' if p.get("minSupervisedWeeks") else f'{p["minMonths"]} months' if p.get("minMonths") else "not listed"
        rows = [[f'<a href="/clinical-hours-log/{PAGES[i][0]}/">{e(PAGES[i][1].removesuffix(" hours").replace(" hours (", " ("))}</a>', f'{num(p["totalHoursTarget"])} hours', f"{num(direct_goal(p))} hours", least]]
        if i == "ca-bbs-amft":
            rows.append(['<a href="/clinical-hours-log/california-amft-hours/#mft-trainee">California MFT Trainee</a>', f'up to {num(by_id["ca-bbs-mft-trainee"]["totalHoursTarget"])} hours', "not listed", "not listed"])
        return rows
    totals = {k: by_id[k]["totalHoursTarget"] for k in ("us-fl-rmhci", "us-mn-lpc", "us-mn-lpcc", "us-il-lcpc")}
    same = [i for i in PAGES if i != MN and "cacrep" not in i and by_id[i]["totalHoursTarget"] == 3000]
    top = sec(f'''<h1>Supervised hours by license</h1><p class="answer">Most US licenses on this page ask for 3,000 supervised hours ({len(same)} of the paths below). The lowest is Florida with {num(totals["us-fl-rmhci"])} hours of psychotherapy, the highest is the Minnesota LPCC with {num(totals["us-mn-lpcc"])}. Between 1,200 and 2,000 of the 3,000 must be direct work with clients.</p>
<p>Each guide shows what counts, how long it has to take, the official source and the date we checked it.</p>''')
    directs = [direct_goal(by_id[i]) for i in same]
    assert (min(directs), max(directs)) == (1200, 2000) and min(totals.values()) == totals["us-fl-rmhci"] and max(totals.values()) == totals["us-mn-lpcc"]
    for group, ids in GROUPS:
        top += sec(f"<h2>{e(group)}</h2>" + grid(["Path", "Total", "Direct, at least", "Shortest time"], [r for i in ids for r in row(i)]))
    write("hours", "Supervised clinical hours by license, state and country",
          "Compare the supervised hours for AMFT, APCC, ASW, LPC, LPCC, LMHC and LCPC licenses, plus Ontario, the UK and Australia. Official sources linked.", "Hours by license",
          top, cta("guide-hub", "Pick your license in Clinical Hours Log and these goals are already there. Not on the list? The app's general mode lets you set your own categories and goals."),
          [("Why do two states with the same total take different times?", "Because of the minimum time and the weekly limits. California credits at most 40 hours in any 7 days and asks for 104 supervised weeks. Texas asks for at least 18 months."),
           ("My license is not on the list. What now?", "Look for three numbers on your board's website: the total, the direct hours and the shortest time allowed. With those you can use the calculator or the free template."),
           ("Do hours move with me to another state?", "Every board decides that for itself. Ask the new board before you move, and keep signed records of every setting.")],
          tools("hours"))


def main():
    by_id = load()
    for i in PAGES:
        minnesota(by_id) if i == MN else guide(by_id[i], by_id)
    weekly_log(by_id)
    tracker()
    hub(by_id)

    write("calculator", "Clinical hours calculator: estimate your finish date",
          "Type your goal, your hours so far and your weekly pace to see when you could finish your supervised hours. Free, with no sign-up.", "Calculator",
          sec(f'<h1>Clinical hours calculator</h1><p class="answer">Subtract your hours so far from your goal and divide by what you log in a typical week. The result is the number of weeks left.</p>{calculator()}'
              '<p>Your license may also set a minimum time or a weekly limit. <a href="/clinical-hours-log/hours/">Check the hours for your license</a>.</p>')
          + sec(f"<h2>What 3,000 hours look like</h2>{pace(3000)}<p>Holidays, sick weeks and cancelled sessions all move the date. If you take four weeks off a year, plan for about 8 percent more time.</p>")
          + sec("<h2>Three things that push the date back</h2><ul><li><strong>Direct hours run behind.</strong> Paperwork is easy to collect, client hours are not. Check both totals.</li><li><strong>A minimum time.</strong> Some licenses ask for 18 months, two years or 104 supervised weeks, however fast you work.</li><li><strong>Weeks without supervision.</strong> Where a board asks for supervision every week, a missed week can cost you the hours of that week.</li></ul>"),
          cta("guide-calc", "Clinical Hours Log updates this date for you, based on your last 8 weeks."),
          [("How many hours a week is realistic?", "It depends on your caseload. Use the average of your last two months, because a single busy week makes the date look too early."),
           ("Does the calculator save my numbers?", "No. It runs in your browser. Nothing is sent or stored, so note the date if you want to compare it later.")], tools("calculator"), CALC_JS)

    (OUT / "template").mkdir(exist_ok=True)
    xlsx(OUT / "template" / "clinical-hours-log-template.xlsx")
    (OUT / "template" / "clinical-hours-log-template.csv").write_text("Date,Hours,Category,Supervisor,Site\r\n", encoding="utf-8")
    write("template", "Free clinical hours log template (Excel, Google Sheets)",
          "Download a free clinical hours log spreadsheet with automatic totals by category. Works in Excel, Google Sheets and Numbers. No sign-up.", "Template",
          sec("""<h1>Free clinical hours log template</h1>
<p class="answer">A simple spreadsheet for supervised hours. Type the date, hours and category on the first sheet. The second sheet adds up each category and shows what is left to your goal.</p>
<p><a class="btn btn-primary" href="clinical-hours-log-template.xlsx" download>Download for Excel and Google Sheets</a></p>
<p><a href="clinical-hours-log-template.csv" download>Plain CSV version</a></p>
<h2>What is inside</h2>""" + grid(["Column", "What to write"], [
              ["Date", "The day of the session"], ["Hours", "1.5 for ninety minutes"], ["Category", "Pick from the list: direct client hours, supervision or other hours"],
              ["Supervisor", "Who supervises these hours"], ["Site", "Where you worked"]])
              + """<h2>How to use it</h2>
<ol><li>On the Totals sheet, rename the three categories to match your license and type your goals.</li><li>On the Log sheet, add one row per session or per day.</li><li>Keep client names and any other client details out of it.</li></ol>
<p>Not sure which categories you need? <a href="/clinical-hours-log/hours/">Find your license</a>.</p>"""),
          cta("guide-template", "When the spreadsheet gets long, Clinical Hours Log can import it: save the Log sheet as CSV and open it in the app."),
          [("Can my supervisor sign a spreadsheet?", "Many boards have their own form for signatures. Use the spreadsheet to keep your totals, then copy them to the form your board asks for."),
           ("What should a clinical hours log include?", "At least the date, the number of hours, the type of hours, the supervisor and the work setting. Some boards want a separate log for each supervisor and each setting.")],
          tools("template"))

    urls = sitemap.write(ROOT, BASE)
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"{len(BUILT)} guide pages, {urls} urls in sitemap, live={live()}")


if __name__ == "__main__":
    main()
