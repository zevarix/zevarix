#!/usr/bin/env python3
'''Build the profile's SVG artwork and live public GitHub summary.'''
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OWNER = "zevarix"
PROJECTS = (
    ("retro-fetcher", "Retro Fetcher", "Find and verify missing files", "in retro game collections.", "RUST / DESKTOP + CLI", "01"),
    ("arcade-builders", "Arcade Builders", "Design measured arcade", "controller layouts.", "TYPESCRIPT / DESIGN", "02"),
    ("pantheon-local-tools", "Pantheon Local Tools", "Repeatable Pantheon workflows", "with DDEV and Lando.", "CLI / DEVELOPER TOOLS", "03"),
    ("themes", "Zevarix Themes", "Explore and share open", "interface color palettes.", "UI / DESIGN SYSTEMS", "04"),
    ("rust-coding-standards", "Rust Coding Standards", "Practical standards for correct,", "maintainable Rust software.", "RUST / ENGINEERING", "05"),
    ("skills", "Zevarix Skills", "Reusable workflows for", "software engineering agents.", "AI / ENGINEERING", "06"),
)
PALETTES = {
    "dark": dict(bg="#101620", panel="#17212f", border="#35465a", text="#f1f5fa", muted="#a6b7c9", accent="#76d5d2", amber="#f0b978", dim="#26394b", grid="#253445"),
    "light": dict(bg="#f5f4f0", panel="#ffffff", border="#c8d0d7", text="#162637", muted="#506477", accent="#176c70", amber="#955323", dim="#dbe8e7", grid="#d9e0e2"),
}
START = "<!-- profile:generated:start -->"
END = "<!-- profile:generated:end -->"


def api(path, *, paginate=False, missing_ok=False):
    command = ["gh", "api"]
    if paginate:
        command.extend(["--paginate", "--slurp"])
    result = subprocess.run(command + [path], text=True, capture_output=True, timeout=60)
    if result.returncode:
        if missing_ok and "(HTTP 404)" in result.stderr:
            return None
        raise RuntimeError(f"Public GitHub API request failed: {path}")
    return json.loads(result.stdout)


def t(x, y, content, color, size=16, weight=400, mono=False, anchor="start"):
    family = "ui-monospace, SFMono-Regular, Consolas, monospace" if mono else "system-ui, -apple-system, sans-serif"
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(content))}</text>'


def rect(x, y, w, h, fill, stroke="none", radius=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def svg(w, h, title, content):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>{content}</svg>\n'


def header(p):
    parts = [rect(1, 1, 878, 208, p["bg"], p["border"], 14)]
    for x in range(600, 860, 20):
        for y in range(20, 190, 20):
            parts.append(rect(x, y, 2, 2, p["grid"]))
    parts += [
        '<style>.signal{animation:pulse 3s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.5}}@media(prefers-reduced-motion:reduce){.signal{animation:none}}</style>',
        rect(24, 27, 5, 154, p["accent"], radius=2),
        t(47, 43, "ZEVARIX  /  ENGINEERING", p["accent"], 13, 700, True),
        t(45, 97, "Peder Klockmann", p["text"], 43, 750),
        t(48, 132, "Application Developer & Open-Source Builder", p["muted"], 19, 500),
        t(48, 171, "BUILD  /  REFINE  /  SHIP", p["accent"], 12, 600, True),
        rect(655, 34, 185, 143, p["panel"], p["border"], 9),
        t(672, 54, "ENGINEERING", p["muted"], 10, 600, True),
        f'<circle class="signal" cx="822" cy="50" r="4" fill="{p["accent"]}"/>',
        f'<path d="M677 73 H729 V96 H774 V73 H816 M677 135 H729 V112 H774 V135 H816" fill="none" stroke="{p["accent"]}" stroke-width="1.7"/>',
        rect(729, 87, 45, 34, p["bg"], p["accent"], 4),
        t(751, 109, "Z", p["accent"], 19, 700, True, "middle"),
        t(672, 162, "LOCAL FIRST  /  OPEN SOURCE", p["muted"], 9, 600, True),
    ]
    return svg(880, 210, "Peder Klockmann — Application Developer and Open-Source Builder", "".join(parts))


def project_card(p, project, repo):
    slug, name, first, second, category, index = project
    parts = [
        rect(1, 1, 428, 143, p["panel"], p["border"], 10),
        rect(14, 15, 32, 25, p["dim"], radius=5),
        t(30, 32, index, p["accent"], 12, 700, True, "middle"),
        t(58, 33, name, p["text"], 21, 700),
        t(16, 65, first, p["muted"], 16),
        t(16, 86, second, p["muted"], 16),
        f'<path d="M16 103H414" stroke="{p["border"]}"/>',
        t(16, 125, category, p["accent"], 11, 700, True),
        t(414, 125, f'{repo["stargazers_count"]} stars', p["muted"], 12, 500, True, "end"),
    ]
    return svg(430, 145, f"{name}: {first} {second}", "".join(parts))


def activity(p, days, counts, stars, releases, coverage_start, capped):
    total = sum(counts.values())
    maximum = max(1, max(counts.values(), default=0))
    parts = [
        rect(1, 1, 878, 218, p["bg"], p["border"], 12),
        t(22, 31, "PUBLIC ACTIVITY / LAST 30 DAYS", p["accent"], 13, 700, True),
        t(22, 54, "Public events · UTC · outlined days have unavailable history" if capped else "GitHub public event feed · UTC", p["muted"], 13),
        rect(620, 20, 238, 178, p["panel"], p["border"], 8),
        t(637, 45, "FEATURED REPOSITORIES", p["accent"], 11, 700, True),
        t(637, 82, len(PROJECTS), p["text"], 30, 700, True),
        t(694, 81, "projects", p["muted"], 14),
        t(637, 119, stars, p["text"], 30, 700, True),
        t(694, 118, "total stars", p["muted"], 14),
        t(637, 156, releases, p["text"], 30, 700, True),
        t(694, 155, "with stable releases", p["muted"], 13),
        t(637, 182, f"{total} events in feed window", p["muted"], 11, 500, True),
    ]
    for i, day in enumerate(days):
        x = 22 + i * 19.4
        count = counts[day]
        height = round(100 * count / maximum, 1)
        if capped and day <= coverage_start:
            parts.append(rect(x, 70, 15, 100, "none", p["border"], 3))
        else:
            parts.append(rect(x, 70, 15, 100, p["dim"], radius=3))
        if count:
            parts.append(rect(x, 170 - max(4, height), 15, max(4, height), p["accent"], radius=3))
    parts += [
        t(22, 194, days[0].isoformat(), p["muted"], 11, 400, True),
        t(600, 194, days[-1].isoformat(), p["muted"], 11, 400, True, "end"),
    ]
    return svg(880, 220, "Public GitHub event feed and featured repository statistics", "".join(parts))


def markdown_label(value):
    # Use a conservative character set for externally supplied release tags.
    return re.sub(r"[^A-Za-z0-9._+ /-]", "", value)[:100] or "Release"


def main():
    now = datetime.now(timezone.utc)
    days = [(now - timedelta(days=29 - i)).date() for i in range(30)]
    repos, releases = {}, []
    for project in PROJECTS:
        slug = project[0]
        repo = api(f"repos/{OWNER}/{slug}")
        if repo.get("private") is not False or repo.get("full_name") != f"{OWNER}/{slug}" or repo.get("visibility") != "public":
            raise RuntimeError(f"Refusing to publish metrics for non-public or mismatched repository: {slug}")
        repos[slug] = repo
        release = api(f"repos/{OWNER}/{slug}/releases/latest", missing_ok=True)
        if release and not release.get("draft") and not release.get("prerelease"):
            url = release.get("html_url", "")
            if re.fullmatch(rf"https://github\.com/{OWNER}/{re.escape(slug)}/releases/tag/[A-Za-z0-9._+%/-]+", url):
                releases.append((release["published_at"], project[1], release["tag_name"], url))
    pages = api(f"users/{OWNER}/events/public?per_page=100", paginate=True)
    seen = set()
    event_days = []
    counts = Counter()
    for page in pages:
        for event in page:
            if event.get("public") is not True or event["id"] in seen:
                continue
            seen.add(event["id"])
            day = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00")).date()
            event_days.append(day)
            if day in days:
                counts[day] += 1
    capped = len(seen) >= 300
    coverage_start = min(event_days, default=days[0])
    stars = sum(repo["stargazers_count"] for repo in repos.values())
    files = {}
    for mode, p in PALETTES.items():
        files[f"assets/header-{mode}.svg"] = header(p)
        files[f"assets/activity-{mode}.svg"] = activity(p, days, counts, stars, len(releases), coverage_start, capped)
        for project in PROJECTS:
            slug = project[0]
            files[f"assets/projects/{slug}-{mode}.svg"] = project_card(p, project, repos[slug])

    lines = [
        f"**{len(PROJECTS)} featured projects** · **{stars} combined stars** · **{sum(counts.values())} public events in the 30-day feed window**",
        "",
        "### Recent stable releases",
        "",
    ]
    if releases:
        for date, name, tag, url in sorted(releases, reverse=True)[:4]:
            lines.append(f"- **{name}** — [{markdown_label(tag)}]({url}) · {date[:10]}")
    else:
        lines.append("No stable releases found among the featured projects.")
    if capped and coverage_start >= days[0]:
        lines += ["", f"GitHub returned its 300-event feed limit; coverage before {coverage_start.isoformat()} is unavailable and that day may be partial."]
    lines += ["", f"Last refreshed: {now.date().isoformat()} (UTC)."]
    readme = (ROOT / "README.md").read_text()
    before, remainder = readme.split(START)
    _, after = remainder.split(END)
    files["README.md"] = before + START + "\n\n" + "\n".join(lines) + "\n\n" + END + after
    # Parse every SVG before writing any generated files.
    for path, content in files.items():
        if path.endswith(".svg"):
            ET.fromstring(content)
    for path, content in files.items():
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print(f"Generated {len(files) - 1} SVGs; {len(PROJECTS)} public projects; {len(releases)} stable releases; {sum(counts.values())} public events.")


if __name__ == "__main__":
    main()
