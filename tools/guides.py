#!/usr/bin/env python3
"""Build the Clinical Hours Log guide pages, the calculator, the free log template, sitemap.xml and robots.txt.

Every number comes from the app's verified preset files (studio repo), so the site and the app can't disagree.
Usage: python3 tools/guides.py   (run again after presets change; also refreshes sitemap.xml)
"""
import datetime
import json
import pathlib
import re
import zipfile
from html import escape as e

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = ROOT.parent / "apps" / "clinical-hours-log"
OUT = ROOT / "clinical-hours-log"
BASE = "https://wecodefuture.net"
APP_ID = "6842353155"

# preset id: (slug, page name, people it is for, title)
PAGES = {
    "ca-bbs-amft": ("california-amft-hours", "California AMFT hours", "AMFTs working toward the LMFT", "California AMFT hours: 3,000-hour breakdown and calculator"),
    "ca-bbs-apcc": ("california-apcc-hours", "California APCC hours", "APCCs working toward the LPCC", "California APCC hours: 3,000-hour breakdown and calculator"),
    "ca-bbs-asw": ("california-asw-hours", "California ASW hours", "ASWs working toward the LCSW", "California ASW hours for LCSW: 3,000-hour breakdown"),
    "tx-bhec-lpc-associate": ("texas-lpc-associate-hours", "Texas LPC Associate hours", "LPC Associates in Texas", "Texas LPC Associate hours: 3,000 hours, 18 months, explained"),
    "us-ny-lmhc": ("new-york-lmhc-hours", "New York LMHC hours", "limited permit holders working toward the LMHC", "New York LMHC hours: 3,000 hours, 1,500 direct, explained"),
    "us-fl-rmhci": ("florida-registered-intern-hours", "Florida registered mental health counselor intern hours", "registered interns working toward the LMHC", "Florida mental health counselor intern hours: 1,500 + 100"),
    "us-pa-lpc": ("pennsylvania-lpc-hours", "Pennsylvania LPC hours", "supervisees working toward the LPC", "Pennsylvania LPC hours: 3,000 supervised hours explained"),
    "us-il-lcpc": ("illinois-lcpc-hours", "Illinois LCPC hours", "LPCs working toward the LCPC", "Illinois LCPC hours: 3,360 supervised hours explained"),
    "us-nc-lcmhca": ("north-carolina-lcmhca-hours", "North Carolina LCMHCA hours", "LCMHCAs working toward the LCMHC", "North Carolina LCMHCA hours: 3,000 hours, 2,000 direct"),
    "us-wa-lmhca": ("washington-lmhc-associate-hours", "Washington LMHC Associate hours", "associates working toward the LMHC", "Washington LMHCA hours: 3,000 hours, 1,200 direct"),
    "us-cacrep-2024-practicum": ("counseling-practicum-hours", "Counseling practicum hours", "counseling students in practicum", "Counseling practicum hours: 100 total, 40 direct (2024 standards)"),
    "us-cacrep-2024-internship": ("counseling-internship-hours", "Counseling internship hours", "counseling students in internship", "Counseling internship hours: 600 total, 240 direct"),
    "ca-on-crpo-rp": ("ontario-rp-qualifying-hours", "Ontario RP (Qualifying) hours", "RP (Qualifying) registrants in Ontario", "Ontario RP Qualifying hours: 450 client hours, 100 supervision"),
    "ca-on-crpo-independent": ("ontario-independent-practice-hours", "Ontario RP independent practice hours", "RPs working toward independent practice", "Ontario RP independent practice: 1,000 + 150 hours explained"),
    "gb-bacp-accredited-r1": ("uk-bacp-accreditation-hours", "BACP accreditation hours (Route 1)", "counsellors applying for BACP accreditation through Route 1", "BACP accreditation hours: 450 supervised practice hours explained"),
    "au-pacfa-clinical": ("australia-pacfa-clinical-hours", "PACFA Clinical registration hours", "PACFA members applying for Clinical registration", "PACFA Clinical registration: 750 client hours, 75 supervision"),
}
GROUPS = [("United States", [k for k in PAGES if k.startswith(("ca-bbs", "tx-", "us-")) and "cacrep" not in k]),
          ("Students", [k for k in PAGES if "cacrep" in k]),
          ("Canada", [k for k in PAGES if k.startswith("ca-on")]),
          ("United Kingdom and Australia", ["gb-bacp-accredited-r1", "au-pacfa-clinical"])]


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
    return [found[k] for k in PAGES if k in found]


def live():
    products = json.loads((ROOT / "tools/products.json").read_text(encoding="utf-8"))["products"]
    return any(p["status"] == "live" and p.get("appStoreId") == APP_ID for p in products)


def shell():
    """Header and footer of the existing pages, so the design stays in one place."""
    page = (ROOT / "elektrik-limiti/support/index.html").read_text(encoding="utf-8")
    header = page[page.index('<header class="wrap site-header">'):page.index("</header>") + 9]
    nav = ('<nav class="nav" aria-label="Guides"><a href="/clinical-hours-log/">/app</a><a href="/clinical-hours-log/hours/">/hours</a>'
           '<a href="/clinical-hours-log/calculator/">/calculator</a><a href="/clinical-hours-log/template/">/template</a></nav>')
    header = header[:header.index("<nav")] + nav + "\n</header>"
    return header.replace('href="/"', 'href="/en/"', 1), page[page.index('<footer class="site-footer">'):page.index("</footer>") + 9]


HEADER, FOOTER = shell()
BUILT = []


def write(slug, title, desc, body, crumb, faq=None, script=""):
    url = f"{BASE}/clinical-hours-log/{slug}/"
    crumbs = [("Clinical Hours Log", f"{BASE}/clinical-hours-log/")]
    if slug not in ("hours", "calculator", "template"):
        crumbs.append(("Hours by license", f"{BASE}/clinical-hours-log/hours/"))
    crumbs.append((crumb, url))
    graph = [{"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)]}]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
        body += '<section class="doc-section"><h2>Common questions</h2>' + "".join(
            f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>"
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
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{BASE}/assets/img/og-clinical-hours-log.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/style.css?v=4">
<link rel="stylesheet" href="/clinical-hours-log/guides.css?v=1">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{HEADER}

<main class="doc">
<p class="trail mono">{trail}</p>
{body}
</main>

{FOOTER}
{script}</body></html>
"""
    (OUT / slug).mkdir(parents=True, exist_ok=True)
    (OUT / slug / "index.html").write_text(html, encoding="utf-8")
    BUILT.append(slug)


def cta(campaign, text):
    if live():
        link = f'<a class="btn btn-primary" href="https://apps.apple.com/app/id{APP_ID}?ct={campaign}">Download on the App Store</a>'
    else:
        link = '<a class="btn btn-ghost" href="/clinical-hours-log/">See the iPhone app we are building</a>'
    return f'<section class="doc-section"><h2>Keep the count on your iPhone</h2><p>{text}</p><p>{link}</p></section>'


def calculator(total=3000, months=0, weeks=0):
    floor = ""
    if weeks:
        floor = f'<label>Supervised weeks so far (minimum {weeks})<input id="c-done" type="number" min="0" value="0" inputmode="numeric"></label>'
    elif months:
        floor = f'<label>Months so far (minimum {months})<input id="c-done" type="number" min="0" value="0" inputmode="numeric"></label>'
    return f"""<form class="calc" data-weeks="{weeks}" data-months="{months}" onsubmit="return false">
<label>Hours you need<input id="c-total" type="number" min="1" value="{num(total).replace(',', '')}" inputmode="decimal"></label>
<label>Hours so far<input id="c-now" type="number" min="0" value="0" inputmode="decimal"></label>
<label>Hours per week you log<input id="c-week" type="number" min="1" value="20" inputmode="decimal"></label>
{floor}
<output id="c-out" aria-live="polite"></output>
</form>
<p class="muted small">An estimate from the numbers you type. Nothing you type leaves this page.</p>"""


CALC_JS = '<script src="/clinical-hours-log/calculator.js?v=1" defer></script>\n'

RULES = {
    "maxCreditedHoursRollingDays": lambda r: f"At most {num(r['hours'])} hours are credited in any {r['days']} consecutive days, all settings combined.",
    "maxCreditedSupervisionPerWeek": lambda r: f"At most {num(r['hours'])} hours of supervision are credited in a week.",
    "minSupervisionUnitPerWeekPerSite": lambda r: f"Each week in each work setting needs at least one unit of supervision (1 hour individual or triadic, or 2 hours group), plus one more unit when direct counseling there passes {num(r['extraUnitIfDirectHoursInSiteWeekExceed'])} hours.",
    "minWeeksWithIndividualOrTriadicSupervision": lambda r: f"At least {r['weeks']} weeks must include individual or triadic supervision.",
    "maxHourAgeYearsAtApplication": lambda r: f"Hours older than {r['years']} years when the board receives the application are not accepted; check the source for exceptions.",
    "minSupervisionHoursPerMonth": lambda r: f"At least {num(r['hours'])} hours of supervision are required each month.",
    "minCalendarMonths": lambda r: f"The hours must be spread over at least {r['months']} months.",
}


def clean_note(note):
    """Keep the fact, drop what is about our app or our own checking."""
    if re.search(r"weekly log", note):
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


def guide(p):
    slug, name, who, title = PAGES[p["id"]]
    total = p["totalHoursTarget"]
    top = [c for c in p["categories"] if not c["parentId"]]
    rows = [("<strong>Total</strong>", f"<strong>{num(total)} hours</strong>")]
    for c in top:
        kids = [k for k in p["categories"] if k["parentId"] == c["id"]]
        for item, depth in [(c, 0)] + [(k, 1) for k in kids if k["minHours"] or k["maxHours"]]:
            need = (f"at least {num(item['minHours'])} hours" if item["minHours"] else
                    f"at most {num(item['maxHours'])} hours" if item["maxHours"] else "no minimum listed")
            if depth == 0 and item["countsTowardTotal"] is False:
                need += " (not part of the total)"
            rows.append((("<span class=\"sub\">" if depth else "<span>") + e(item["name"]) + "</span>", need))
    if p.get("minSupervisedWeeks"):
        rows.append(("Supervised weeks", f"at least {p['minSupervisedWeeks']}"))
    if p.get("minMonths"):
        rows.append(("Time", f"at least {p['minMonths']} months"))
    table = "<table><tbody>" + "".join(f"<tr><th scope=\"row\">{a}</th><td>{b}</td></tr>" for a, b in rows) + "</tbody></table>"
    rules = [RULES[r["type"]](r) for r in p["rules"] if r["type"] in RULES and r["type"] != "minCalendarMonths"]
    notes = [t for t in map(clean_note, p["informationalOnly"]) if t]
    items = "".join(f"<li>{e(t)}</li>" for t in rules + notes)
    sources = []
    for u in [p["sourceURL"]] + [c["sourceURL"] for c in p["categories"]] + [r["sourceURL"] for r in p["rules"]]:
        if u not in sources:
            sources.append(u)
    src = "".join(f'<li><a href="{e(u)}" rel="nofollow">{e(source_name(u))}</a></li>' for u in sources)
    direct = next((c for c in p["categories"] if c.get("role") == "direct" and not c["parentId"]), None)
    faq = [(f"How many hours do {who} need?", f"{num(total)} hours in total" + (f", with at least {num(direct['minHours'])} of direct client work" if direct and direct['minHours'] and direct['minHours'] != total else "") + f", according to the {p['board']} (checked {date(p['verifiedOn'])}).")]
    if p.get("minSupervisedWeeks"):
        faq.append(("What is the shortest time to finish?", f"At least {p['minSupervisedWeeks']} supervised weeks, however many hours you log each week."))
    elif p.get("minMonths"):
        faq.append(("What is the shortest time to finish?", f"At least {p['minMonths']} months, however many hours you log each week."))
    weekly = 20
    faq.append((f"How long do {num(total)} hours take at {weekly} hours a week?", f"About {round(total / weekly)} weeks, if every hour counts and you take no breaks." + (f" The minimum time above can make it longer." if p.get("minSupervisedWeeks") or p.get("minMonths") else "")))
    body = f"""<section class="doc-section">
<h1>{e(name)}</h1>
<p>What the {e(p['board'])} publishes for {e(who)}, in one table. <strong>Rules last checked: {date(p['verifiedOn'])}.</strong></p>
{table}
{'<h2>Also good to know</h2><ul>' + items + '</ul>' if items else ''}
<h2>Sources</h2><ul class="sources">{src}</ul>
<p class="muted small">A summary, not legal advice. Rules change and your own path can differ, so confirm with the organization itself. We are not affiliated with or endorsed by it.</p>
</section>
<section class="doc-section"><h2>When could you finish?</h2>{calculator(total, p.get('minMonths') or 0, p.get('minSupervisedWeeks') or 0)}</section>
{cta('guide-' + slug[:20], 'Clinical Hours Log tracks these categories, shows an estimated finish date and gives you a PDF your supervisor signs on screen. No account and no client data.')}"""
    need = f"{num(total)} hours" + (f", {num(direct['minHours'])} direct" if direct and direct["minHours"] and direct["minHours"] != total else "")
    desc = f"{name}: {need}. Breakdown, time limits and a finish date calculator, with the official source."
    write(slug, title, desc, body, name, faq, CALC_JS)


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


def main():
    presets = load()
    for p in presets:
        guide(p)
    by_id = {p["id"]: p for p in presets}

    hub = '<section class="doc-section"><h1>Supervised hours by license</h1><p>How many hours you need, what counts as direct work and how long it has to take. Each page links to the official source and shows the date we checked it.</p></section>'
    for group, ids in GROUPS:
        rows = "".join(f'<tr><th scope="row"><a href="/clinical-hours-log/{PAGES[i][0]}/">{e(PAGES[i][1])}</a></th><td>{num(by_id[i]["totalHoursTarget"])} hours</td></tr>' for i in ids if i in by_id)
        hub += f'<section class="doc-section"><h2 class="first">{e(group)}</h2><table><tbody>{rows}</tbody></table></section>'
    hub += cta("guide-hub", "Not on the list? The app's general mode lets you set your own categories and goals.")
    write("hours", "Supervised clinical hours by state and country (therapist licensure)",
          "Compare the supervised hours required for AMFT, APCC, ASW, LPC, LMHC and LCPC licensure, plus Ontario, the UK and Australia. Official sources linked.", hub, "Hours by license")

    write("calculator", "Clinical hours calculator: when will you finish your supervised hours?",
          "Type your goal, your hours so far and your weekly pace to see an estimated finish date. Free, with no sign-up.",
          f'<section class="doc-section"><h1>Clinical hours calculator</h1><p>See when you could finish your supervised hours at your current pace.</p>{calculator()}<p>Your license may also set a minimum time or a weekly limit. <a href="/clinical-hours-log/hours/">Check the hours for your license</a>.</p></section>'
          + cta("guide-calc", "Clinical Hours Log updates this date for you, based on your last 8 weeks."), "Calculator",
          [("How do I work out when I will finish my hours?", "Take the hours you still need and divide by the hours you log in a typical week. That gives the number of weeks left, before holidays and any minimum time your license sets."),
           ("How many hours a week is realistic?", "It depends on your caseload. Use the average of your last two months, because a single busy week makes the date look too early.")], CALC_JS)

    xlsx(OUT / "template" / "clinical-hours-log-template.xlsx") if (OUT / "template").exists() else ((OUT / "template").mkdir(), xlsx(OUT / "template" / "clinical-hours-log-template.xlsx"))
    (OUT / "template" / "clinical-hours-log-template.csv").write_text("Date,Hours,Category,Supervisor,Site\r\n", encoding="utf-8")
    write("template", "Free clinical hours log template (Excel, Google Sheets, CSV)",
          "Download a free clinical hours log spreadsheet with automatic totals by category. Works in Excel, Google Sheets and Numbers. No sign-up.",
          """<section class="doc-section"><h1>Free clinical hours log template</h1>
<p>A simple spreadsheet for supervised hours. Type the date, hours and category; the second sheet adds up each category and shows what is left to your goal.</p>
<p><a class="btn btn-primary" href="clinical-hours-log-template.xlsx" download>Download for Excel and Google Sheets</a></p>
<p><a href="clinical-hours-log-template.csv" download>Plain CSV version</a></p>
<h2>How to use it</h2>
<ol><li>On the Totals sheet, rename the three categories to match your license and type your goals.</li><li>On the Log sheet, add one row per session or per day.</li><li>Keep client names and any other client details out of it.</li></ol>
<p>Not sure which categories you need? <a href="/clinical-hours-log/hours/">Find your license</a>.</p></section>"""
          + cta("guide-template", "When the spreadsheet gets long, Clinical Hours Log can import it: save the Log sheet as CSV and open it in the app."), "Template",
          [("Can my supervisor sign a spreadsheet?", "Many boards have their own form for signatures. Use the spreadsheet to keep your totals, then copy them to the form your board asks for."),
           ("What should a clinical hours log include?", "At least the date, the number of hours, the type of hours, the supervisor and the work setting. Some boards want a separate log for each supervisor and each setting.")])

    pages = sorted(p.parent.relative_to(ROOT).as_posix() for p in ROOT.rglob("index.html"))
    urls = [BASE + "/" + ("" if p == "." else p + "/") for p in pages]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{e(u)}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"{len(BUILT)} guide pages, {len(urls)} urls in sitemap, live={live()}")


if __name__ == "__main__":
    main()
