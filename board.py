"""Zeichnet board.svg aus dem GitHub-Contribution-Kalender (letzte 12 Monate)."""
import datetime as dt, json, os, urllib.request

LOGIN = "lhencke1"
# Feste Stufen statt GitHubs relativer Skala, damit starke Tage den Rest nicht verblassen lassen.
STEPS = (1, 5, 15, 40)
COLORS = ("#161b22", "#0e4429", "#006d32", "#26a641", "#39d353")
CELL, GAP, X0, Y0 = 11, 3, 52, 84

query = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount}}}}}}"""
req = urllib.request.Request(
    "https://api.github.com/graphql",
    json.dumps({"query": query, "variables": {"l": LOGIN}}).encode(),
    {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "contribution-board"},
)
data = json.load(urllib.request.urlopen(req, timeout=30))
if data.get("errors"):
    raise SystemExit(data["errors"])
cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks, total = cal["weeks"], cal["totalContributions"]
if not total:
    raise SystemExit("Keine Contributions erhalten, board.svg bleibt unverändert")

step = CELL + GAP
W, H = X0 + len(weeks) * step - GAP + 24, Y0 + 7 * step + 38
title = f"{total:,} contributions in the last year"
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t"><title id="t">{title}</title>',
     "<style>text{font:500 12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:#9aa7b4}.h{font-size:15px;fill:#e6edf3}"
     ".w{animation:i .3s both}@keyframes i{from{opacity:0}}@media(prefers-reduced-motion:reduce){.w{animation:none}}</style>",
     f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="#0d1117" stroke="#30363d"/>',
     f'<text x="24" y="36" class="h">{title}</text>']
for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    o.append(f'<text x="24" y="{Y0 + row*step + 10}">{name}</text>')

months, last = [], None
for i, w in enumerate(weeks):
    d = dt.date.fromisoformat(w["contributionDays"][0]["date"])
    if d.month != last:
        months.append((i, d.strftime("%b")))
        last = d.month
for n, (i, name) in enumerate(months):
    nxt = months[n + 1][0] if n + 1 < len(months) else len(weeks)
    if nxt - i >= 2:  # sonst kein Platz für den Namen
        o.append(f'<text x="{X0 + i*step}" y="{Y0 - 10}">{name}</text>')

for i, w in enumerate(weeks):
    o.append(f'<g class="w" style="animation-delay:{i*.03:.2f}s">')
    for day in w["contributionDays"]:
        level = sum(day["contributionCount"] >= s for s in STEPS)
        o.append(f'<rect x="{X0 + i*step}" y="{Y0 + day["weekday"]*step}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[level]}"/>')
    o.append("</g>")

ly, lx = H - 26, W - 24 - 34 - 5 * step
o.append(f'<text x="{lx - 8}" y="{ly + 10}" text-anchor="end">Less</text>')
for n, c in enumerate(COLORS):
    o.append(f'<rect x="{lx + n*step}" y="{ly}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>')
o.append(f'<text x="{lx + 5*step + 5}" y="{ly + 10}">More</text></svg>')
with open("board.svg", "w", encoding="utf-8") as f:
    f.write("\n".join(o) + "\n")
print(title)
