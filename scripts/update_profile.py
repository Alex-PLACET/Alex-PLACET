# Renders contributions.svg (3D chart of the last year) and github.svg (numbers), each with a
# -narrow variant for phones, and the recent pull requests list in README.md.
# Run by .github/workflows/contributions.yml: python3 scripts/update_profile.py
# Static SVG (nothing to animate or decode). Needs an authenticated `gh`.
import json, os, re, subprocess
from collections import Counter
from datetime import date
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])  # outputs live at the repository root
USER = "Alex-PLACET"
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""
S, HMAX = 14, 90
TOPS = ["#8b949e", "#1d4f8f", "#2f74d0", "#7c6cf0", "#db61a2"]

cal = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"u={USER}"]))
cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = [w["contributionDays"] for w in cal["weeks"]]
days = [d for w in weeks for d in w]
peak = max(d["contributionCount"] for d in days) or 1
best = max(days, key=lambda d: d["contributionCount"])
streak = longest = 0
for d in days:
    streak = streak + 1 if d["contributionCount"] else 0
    longest = max(longest, streak)


def pt(x, y, z=0):
    return f"{(x - y) * S * .866 + 6.2 * S:.1f},{(x + y) * S * .5 - z + HMAX + 10:.1f}"


def tint(color, k):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


W = round((len(weeks) + 7) * S * .866 + 20)
H = round((len(weeks) + 7) * S * .5 + HMAX + 30)
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
       'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">']
cells = [(x, d) for x, week in enumerate(weeks) for d in week]
for x, d in sorted(cells, key=lambda c: c[0] + c[1]["weekday"]):   # back to front
    y, count = d["weekday"], d["contributionCount"]
    a, b, c, e = x, x + .85, y, y + .85
    if not count:
        out.append(f'<polygon fill="#8b949e" opacity=".22" points="{pt(a, c)} {pt(b, c)} {pt(b, e)} {pt(a, e)}"/>')
        continue
    ratio = (count / peak) ** .5                      # sqrt keeps quiet days visible
    h, color = 4 + ratio * HMAX, TOPS[min(4, 1 + int(ratio * 4))]
    for k, face in (
        (.6, [pt(a, e), pt(b, e), pt(b, e, h), pt(a, e, h)]),
        (.8, [pt(b, c), pt(b, e), pt(b, e, h), pt(b, c, h)]),
        (1, [pt(a, c, h), pt(b, c, h), pt(b, e, h), pt(a, e, h)]),
    ):
        out.append(f'<polygon fill="{tint(color, k)}" points="{" ".join(face)}"/>')

bars = out[1:]
best_day = date.fromisoformat(best["date"]).strftime("%d %b %Y")
stats = [(f'{cal["totalContributions"]:,}', "contributions in the last year"),
         (f"{longest} days", "longest streak"),
         (str(best["contributionCount"]), f"best day, {best_day}")]
for i, (value, label) in enumerate(stats):
    yy = 30 + i * 46
    out.append(f'<text x="{W - 10}" y="{yy}" text-anchor="end" font-size="24" font-weight="700" fill="#58a6ff">{value}</text>'
               f'<text x="{W - 10}" y="{yy + 17}" text-anchor="end" font-size="13" fill="#8b949e">{label}</text>')
open("contributions.svg", "w").write("".join(out) + "</svg>")

# phones: same chart, the three figures in a large row above it
PAD = 90
narrow = [out[0].replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 -{PAD} {W} {H + PAD}"')] + bars
short = ["contributions", "longest streak", f"best day, {best_day[:-5]}"]
for i, ((value, _), label) in enumerate(zip(stats, short)):
    x = W * (2 * i + 1) / 6
    narrow.append(f'<text x="{x:.0f}" y="-44" text-anchor="middle" font-size="40" font-weight="700" fill="#58a6ff">{value}</text>'
                  f'<text x="{x:.0f}" y="-12" text-anchor="middle" font-size="24" fill="#8b949e">{label}</text>')
open("contributions-narrow.svg", "w").write("".join(narrow) + "</svg>")


# github.svg: activity in numbers
def gh(*args):
    return json.loads(subprocess.check_output(["gh", "api", *args]))


q = """query($u:String!){user(login:$u){contributionsCollection{totalCommitContributions
  totalPullRequestContributions totalPullRequestReviewContributions totalIssueContributions
  totalRepositoriesWithContributedCommits}}}"""
year = gh("graphql", "-f", f"query={q}", "-f", f"u={USER}")["data"]["user"]["contributionsCollection"]
pages = gh("--paginate", "--slurp", f"search/issues?q=author:{USER}+type:pr+is:merged+is:public+-user:{USER}&per_page=100")
merged = Counter(i["repository_url"].split("/repos/")[1] for p in pages for i in p["items"])
merged["sparrow-org/sparrow"] += merged.pop("man-group/sparrow", 0)  # same library, two homes
top = merged.most_common(4)

tiles = [(year["totalCommitContributions"], "commits"),
         (year["totalPullRequestContributions"], "pull requests"),
         (year["totalPullRequestReviewContributions"], "code reviews"),
         (year["totalIssueContributions"], "issues"),
         (year["totalRepositoriesWithContributedCommits"], "repositories"),
         (pages[0]["total_count"], "merged PRs, all time")]
W = 720
H = 250 + 34 * len(top)
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
       'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" fill="#8b949e">']
for i, (value, label) in enumerate(tiles):
    x, y = (i % 3) * 244, (i // 3) * 96
    color = TOPS[2 + i % 3]
    out.append(f'<rect x="{x + 1}" y="{y + 1}" width="230" height="84" rx="10" fill="none" stroke="#8b949e" stroke-opacity=".35"/>'
               f'<text x="{x + 116}" y="{y + 45}" text-anchor="middle" font-size="32" font-weight="700" fill="{color}">{value:,}</text>'
               f'<text x="{x + 116}" y="{y + 69}" text-anchor="middle" font-size="13">{label}</text>')
out.append('<text x="1" y="222" font-size="13">Last 12 months, except merged PRs. Top projects by merged PRs, all time:</text>')
for i, (repo, n) in enumerate(top):
    y = 240 + i * 34
    out.append(f'<text x="1" y="{y + 15}" font-size="14">{repo}</text>'
               f'<rect x="250" y="{y}" width="{420 * n / top[0][1]:.0f}" height="20" rx="4" fill="{TOPS[2 + i % 3]}"/>'
               f'<text x="{258 + 420 * n / top[0][1]:.0f}" y="{y + 15}" font-size="14">{n}</text>')
open("github.svg", "w").write("".join(out) + "</svg>")

# phones: two tiles per row, bar labels above the bars
W, H = 360, 334 + 46 * len(top)
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
       'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" fill="#8b949e">']
for i, (value, label) in enumerate(tiles):
    x, y = (i % 2) * 182, (i // 2) * 92
    out.append(f'<rect x="{x + 1}" y="{y + 1}" width="176" height="84" rx="10" fill="none" stroke="#8b949e" stroke-opacity=".35"/>'
               f'<text x="{x + 89}" y="{y + 45}" text-anchor="middle" font-size="32" font-weight="700" fill="{TOPS[2 + i % 3]}">{value:,}</text>'
               f'<text x="{x + 89}" y="{y + 69}" text-anchor="middle" font-size="15">{label}</text>')
out.append('<text x="1" y="298" font-size="14">Last 12 months, except merged PRs.</text>'
           '<text x="1" y="318" font-size="14">Top projects by merged PRs, all time:</text>')
for i, (repo, n) in enumerate(top):
    y = 334 + i * 46
    out.append(f'<text x="1" y="{y + 14}" font-size="15">{repo}</text>'
               f'<text x="{W - 1}" y="{y + 14}" text-anchor="end" font-size="15">{n}</text>'
               f'<rect x="1" y="{y + 22}" width="{(W - 2) * n / top[0][1]:.0f}" height="12" rx="4" fill="{TOPS[2 + i % 3]}"/>')
open("github-narrow.svg", "w").write("".join(out) + "</svg>")


# README.md: recently merged pull requests, rewritten between the two markers
recent, per_repo = [], Counter()
for pr in sorted((i for p in pages for i in p["items"]), key=lambda i: i["pull_request"]["merged_at"], reverse=True):
    repo = pr["repository_url"].split("/repos/")[1]
    key = "sparrow-org/sparrow" if repo == "man-group/sparrow" else repo
    if per_repo[key] < 2:  # keeps one busy repository from filling the list
        per_repo[key] += 1
        recent.append(pr)
    if len(recent) == 5:
        break
lines = []
for pr in recent:
    title = re.sub(r"([\\`*_\[\]<>])", r"\\\1", pr["title"])
    repo = pr["repository_url"].split("/repos/")[1]
    day = date.fromisoformat(pr["pull_request"]["merged_at"][:10]).strftime("%d %b %Y")
    lines.append(f"- [{title}]({pr['html_url']}) in `{repo}`, {day}")
readme = Path("README.md").read_text(encoding="utf-8")
block = "<!-- recent-prs -->\n" + "\n".join(lines) + "\n<!-- /recent-prs -->"
readme, found = re.subn(r"<!-- recent-prs -->.*?<!-- /recent-prs -->", lambda _: block, readme, flags=re.S)
assert found == 1, "recent-prs markers missing from README.md"
Path("README.md").write_text(readme, encoding="utf-8")
