"""Rebuilds the Featured Projects block in README.md from the user's newest repos.

Repos are ordered by last push (pinned ones first). Entries in projects.json
give a repo a nicer title, emoji, description and badges; a repo without an
entry still shows up, using its GitHub description and language.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"

# Badge style for the language of a repo that has no entry in projects.json.
LANGS = {
    "Python": ("3776AB", "python"), "C#": ("512BD4", "dotnet"), "C++": ("00599C", "cplusplus"),
    "C": ("A8B9CC", "c"), "Java": ("ED8B00", "openjdk"), "Rust": ("000000", "rust"),
    "JavaScript": ("F7DF1E", "javascript"), "TypeScript": ("3178C6", "typescript"),
    "HTML": ("E34F26", "html5"), "CSS": ("1572B6", "css3"), "Go": ("00ADD8", "go"),
    "Kotlin": ("7F52FF", "kotlin"), "Dart": ("0175C2", "dart"), "Shell": ("4EAA25", "gnubash"),
}


def fetch_repos(user):
    url = f"https://api.github.com/users/{user}/repos?type=owner&sort=pushed&per_page=100"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def badge(label, color, logo):
    text = urllib.parse.quote(label.replace("-", "--").replace("_", "__"))
    src = f"https://img.shields.io/badge/{text}-{color}?style=flat-square"
    if logo:
        src += f"&logo={logo}&logoColor=white"
    return f'<img src="{src}" alt="{label}"/>'


def card(repo, meta):
    title = meta.get("title") or repo["name"].replace("_", " ").replace("-", " ")
    emoji = meta.get("emoji", "📦")
    desc = (meta.get("description") or repo.get("description") or "").strip()
    badges = meta.get("badges")
    if badges is None:
        lang = repo.get("language")
        badges = [[lang, *LANGS.get(lang, ("8B949E", ""))]] if lang else []
    lines = [f"### {emoji} [{title}]({repo['html_url']})"]
    if desc:
        lines.append(desc + "<br/>")
    if badges:
        lines.append(" ".join(badge(*b) for b in badges))
    return "\n".join(lines)


def render(featured, more, cfg):
    out = ['<table align="center">']
    for i in range(0, len(featured), 2):
        out.append("<tr>")
        for repo in featured[i:i + 2]:
            meta = cfg["repos"].get(repo["name"], {})
            out += ['<td width="50%" valign="top">', "", card(repo, meta), "", "</td>"]
        out.append("</tr>")
    out.append("</table>")
    if more:
        links = []
        for repo in more:
            meta = cfg["repos"].get(repo["name"], {})
            name = meta.get("short") or meta.get("title") or repo["name"].replace("_", " ")
            links.append(f'<a href="{repo["html_url"]}">{name}</a>')
        out += ["", f'<p align="center"><sub>…and more: {" · ".join(links)}</sub></p>']
    return "\n".join(out)


def main():
    with open(os.path.join(ROOT, "projects.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    user = os.environ.get("GITHUB_USER", "Burak3405")
    repos = [r for r in fetch_repos(user)
             if not r["fork"] and not r["private"] and not r["archived"]
             and r["name"] not in cfg.get("exclude", [])]
    repos.sort(key=lambda r: r["pushed_at"], reverse=True)
    pinned = cfg.get("pinned", [])
    repos.sort(key=lambda r: pinned.index(r["name"]) if r["name"] in pinned else len(pinned))

    n = cfg.get("featured", 6)
    block = render(repos[:n], repos[n:n + cfg.get("more", 4)], cfg)

    path = os.path.join(ROOT, "README.md")
    with open(path, encoding="utf-8") as f:
        readme = f.read()
    if START not in readme or END not in readme:
        sys.exit("README.md is missing the PROJECTS:START / PROJECTS:END markers")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END),
                 lambda _: f"{START}\n{block}\n{END}", readme, flags=re.S)
    if new != readme:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print("README.md updated")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
