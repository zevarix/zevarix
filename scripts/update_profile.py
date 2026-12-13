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
    ("retro-fetcher", "Retro Fetcher", "Find and verify missing files", "in retro game collections.", "RUST / DESKTOP + CLI"),
    ("arcade-builders", "Arcade Builders", "Design measured arcade", "controller layouts.", "TYPESCRIPT / DESIGN"),
    ("pantheon-local-tools", "Pantheon Local Tools", "Repeatable Pantheon workflows", "with DDEV and Lando.", "CLI / DEVELOPER TOOLS"),
    ("themes", "Zevarix Themes", "Explore and share open", "interface color palettes.", "UI / DESIGN SYSTEMS"),
    ("rust-coding-standards", "Rust Coding Standards", "Practical standards for correct,", "maintainable Rust software.", "RUST / ENGINEERING"),
    ("skills", "Zevarix Skills", "Reusable workflows for", "software engineering agents.", "AI / ENGINEERING"),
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


# Original, compact line icons drawn for the featured project cards.
PROJECT_ICONS = {
    "retro-fetcher": '<path d="M6 7h12a4 4 0 0 1 4 4l1 5a2 2 0 0 1-3 2l-4-3H8l-4 3a2 2 0 0 1-3-2l1-5a4 4 0 0 1 4-4Z"/><path d="M7 9v6M4 12h6M16 10h.01M19 13h.01"/>',
    "arcade-builders": '<path d="M12 9v7M8 16h8M4 16h16l2 3v2H2v-2l2-3Z"/><circle cx="12" cy="5" r="4"/><path d="M17 19h2"/>',
    "pantheon-local-tools": '<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m6 9 4 3-4 3M13 15h5"/>',
    "themes": '<path d="M12 2a10 10 0 0 0 0 20h1a2 2 0 0 0 1-4c-.9-.7-.3-2 1-2h3a4 4 0 0 0 4-4A10 10 0 0 0 12 2Z"/><circle cx="6.5" cy="10" r="1"/><circle cx="10" cy="6" r="1"/><circle cx="15" cy="6" r="1"/><circle cx="19" cy="10" r="1"/>',
    "rust-coding-standards": '<path d="M12 2 21 6v6c0 5-4 8-9 10-5-2-9-5-9-10V6l9-4Z"/><path d="m8 12 3 3 5-6"/>',
    "skills": '<rect x="2" y="2" width="7" height="6" rx="1.5"/><rect x="15" y="16" width="7" height="6" rx="1.5"/><rect x="15" y="2" width="7" height="6" rx="1.5"/><path d="M9 5h6M5.5 8v7a4 4 0 0 0 4 4H15"/>',
}


def project_icon(slug, color):
    return (
        f'<g transform="translate(19 17)" fill="none" stroke="{color}" '
        'stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
        f'{PROJECT_ICONS[slug]}</g>'
    )


def header(p):
    parts = [
        rect(1, 1, 878, 188, p["bg"], p["border"], 14),
        rect(24, 26, 5, 138, p["accent"], radius=2),
        '<style>.signal{animation:pulse 3s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.5}}@media(prefers-reduced-motion:reduce){.signal{animation:none}}</style>',
    ]
    # A quiet pixel texture, rather than a second panel competing with the name.
    for x in range(715, 866, 16):
        for y in range(18, 177, 16):
            opacity = round((x - 690) / 250, 2)
            parts.append(f'<rect x="{x}" y="{y}" width="2" height="2" fill="{p["muted"]}" opacity="{opacity}"/>')
    parts += [
        f'<circle class="signal" cx="51" cy="39" r="3" fill="{p["accent"]}"/>',
        t(62, 43, "ZEVARIX  /  ENGINEERING", p["accent"], 13, 700, True),
        t(45, 95, "Peder Klockmann", p["text"], 46, 750),
        t(48, 128, "Application Developer & Open-Source Builder", p["muted"], 21, 500),
        t(48, 163, "BUILD  /  REFINE  /  SHIP", p["accent"], 12, 600, True),
    ]
    return svg(880, 190, "Peder Klockmann — Application Developer and Open-Source Builder", "".join(parts))


def project_card(p, project, repo):
    slug, name, first, second, category = project
    stars = repo["stargazers_count"]
    star_label = f"{stars} star" if stars == 1 else f"{stars} stars"
    parts = [
        rect(1, 1, 428, 143, p["panel"], p["border"], 10),
        rect(14, 12, 34, 34, p["dim"], radius=7),
        project_icon(slug, p["accent"]),
        t(58, 36, name, p["text"], 21, 700),
        t(16, 65, first, p["muted"], 16),
        t(16, 86, second, p["muted"], 16),
        f'<path d="M16 103H414" stroke="{p["border"]}"/>',
        t(16, 125, category, p["accent"], 11, 700, True),
        t(414, 125, star_label, p["muted"], 12, 500, True, "end"),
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
