"""Zeichnet board.svg (letzte 12 Monate) und board-2027.svg aus dem GitHub-Contribution-Kalender."""
import datetime as dt, json, os, urllib.request

LOGIN = "lhencke1"
YEAR = 2027
# Feste Stufen statt GitHubs relativer Skala, damit starke Tage den Rest nicht verblassen lassen.
STEPS = (1, 5, 15, 40)
COLORS = ("#161b22", "#0e4429", "#006d32", "#26a641", "#39d353")
CELL, GAP, X0, Y0 = 11, 3, 52, 84

query = """query($l:String!,$from:DateTime!,$to:DateTime!){user(login:$l){
rolling:contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount}}}}
year:contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
variables = {"l": LOGIN, "from": f"{YEAR}-01-01T00:00:00Z", "to": f"{YEAR}-12-31T23:59:59Z"}
req = urllib.request.Request(
    "https://api.github.com/graphql",
    json.dumps({"query": query, "variables": variables}).encode(),
    {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "contribution-board"},
)
data = json.load(urllib.request.urlopen(req, timeout=30))
if data.get("errors"):
    raise SystemExit(data["errors"])
user = data["data"]["user"]
rolling, current = user["rolling"]["contributionCalendar"], user["year"]["contributionCalendar"]
if not rolling["totalContributions"]:
    raise SystemExit("Keine Contributions erhalten, Grafiken bleiben unverändert")

def draw(path, weeks, title):
    """Eine Kalendergrafik: Spalten sind Wochen, Zeilen Wochentage."""
    step = CELL + GAP
    W, H = X0 + len(weeks) * step - GAP + 24, Y0 + 7 * step + 38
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
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(o) + "\n")
    print(title)

# Das Kalenderjahr immer komplett zeichnen, noch ausstehende Tage bleiben leer.
counts = {d["date"]: d["contributionCount"] for w in current["weeks"] for d in w["contributionDays"]}
year_weeks, day = [], dt.date(YEAR, 1, 1)
while day.year == YEAR:
    weekday = day.isoweekday() % 7  # 0 = Sonntag, wie bei GitHub
    if not year_weeks or weekday == 0:
        year_weeks.append({"contributionDays": []})
    year_weeks[-1]["contributionDays"].append(
        {"date": day.isoformat(), "weekday": weekday, "contributionCount": counts.get(day.isoformat(), 0)})
    day += dt.timedelta(days=1)

draw("board.svg", rolling["weeks"], f"{rolling['totalContributions']:,} contributions in the last year")
n = current["totalContributions"]
draw(f"board-{YEAR}.svg", year_weeks, f"{n:,} contribution{'' if n == 1 else 's'} in {YEAR}")
