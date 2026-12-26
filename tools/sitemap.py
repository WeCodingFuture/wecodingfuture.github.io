"""Write sitemap.xml: every index.html, with lastmod = the page's last commit date (today if it has uncommitted changes)."""
import datetime
import subprocess
from xml.sax.saxutils import escape


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()


def first_date(root, file):
    """Day the page was first committed (today for a page that is new)."""
    return (git(root, "log", "--diff-filter=A", "--format=%cs", "--", file).splitlines() or [datetime.date.today().isoformat()])[-1]


def write(root, base):
    today = datetime.date.today().isoformat()
    rows = []
    for page in sorted(root.rglob("index.html"), key=lambda p: p.parent.relative_to(root).as_posix()):
        path = page.parent.relative_to(root).as_posix()
        file = page.relative_to(root).as_posix()
        date = today if git(root, "status", "--porcelain", "--", file) else git(root, "log", "-1", "--format=%cs", "--", file) or today
        rows.append(f"<url><loc>{escape(base + '/' + ('' if path == '.' else path + '/'))}</loc><lastmod>{date}</lastmod></url>\n")
    (root / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(rows) + "</urlset>\n", encoding="utf-8")
    return len(rows)
