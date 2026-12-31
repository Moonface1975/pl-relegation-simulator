"""Fetch finished Premier League matches from football-data.org and write data/results.json.

Runs in GitHub Actions (see .github/workflows/update.yml). Needs the repository secret
FOOTBALL_DATA_KEY. Uses only the Python standard library.
"""
import json, os, sys, urllib.request
from pathlib import Path

SEASON = os.environ.get("SEASON", "2026")  # football-data uses the year the season starts
KEY = os.environ.get("FOOTBALL_DATA_KEY", "").strip()
OUT = Path(__file__).resolve().parent.parent / "data" / "results.json"
FIX = Path(__file__).resolve().parent.parent / "data" / "fixtures.json"

# football-data three-letter codes -> the names the simulator uses
TLA = {"ARS": "Arsenal", "AVL": "Aston Villa", "BOU": "Bournemouth", "BRE": "Brentford",
       "BHA": "Brighton", "CHE": "Chelsea", "COV": "Coventry", "CRY": "Crystal Palace",
       "EVE": "Everton", "FUL": "Fulham", "HUL": "Hull", "IPS": "Ipswich", "LEE": "Leeds",
       "LIV": "Liverpool", "MCI": "Man City", "MUN": "Man Utd", "NEW": "Newcastle",
       "NOT": "Nottm Forest", "SUN": "Sunderland", "TOT": "Tottenham"}
NAMES = {"manchester united": "Man Utd", "manchester city": "Man City", "tottenham hotspur": "Tottenham",
         "nottingham forest": "Nottm Forest", "brighton & hove albion": "Brighton", "afc bournemouth": "Bournemouth",
         "hull city": "Hull", "ipswich town": "Ipswich", "coventry city": "Coventry", "leeds united": "Leeds",
         "newcastle united": "Newcastle", "sunderland": "Sunderland"}


def team(t):
    if t.get("tla") in TLA:
        return TLA[t["tla"]]
    n = (t.get("name") or "").lower().replace(" fc", "").replace(" afc", "").strip()
    if n in NAMES:
        return NAMES[n]
    for v in TLA.values():
        if v.lower() == n:
            return v
    sys.exit(f"Unknown team from API: {t}")


def main():
    if not KEY:
        sys.exit("FOOTBALL_DATA_KEY secret is not set")
    url = f"https://api.football-data.org/v4/competitions/PL/matches?season={SEASON}"
    req = urllib.request.Request(url, headers={"X-Auth-Token": KEY})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)

    matches, fixtures = [], []
    for m in data.get("matches", []):
        if m.get("status") != "FINISHED":
            if m.get("status") in ("SCHEDULED", "TIMED", "POSTPONED"):
                fixtures.append({"md": m.get("matchday"), "date": m.get("utcDate"), "status": m.get("status"),
                                 "home": team(m["homeTeam"]), "away": team(m["awayTeam"])})
            continue
        ft = (m.get("score") or {}).get("fullTime") or {}
        if ft.get("home") is None or ft.get("away") is None:
            continue
        matches.append({"md": m.get("matchday"), "date": m.get("utcDate"),
                        "home": team(m["homeTeam"]), "away": team(m["awayTeam"]),
                        "hg": int(ft["home"]), "ag": int(ft["away"])})
    matches.sort(key=lambda x: (x["date"] or "", x["md"] or 0))

    fixtures.sort(key=lambda x: (x["date"] or "", x["md"] or 0))
    fx_old = json.loads(FIX.read_text()).get("fixtures") if FIX.exists() else None
    if fixtures != fx_old:
        FIX.write_text(json.dumps({"fixtures": fixtures}, indent=1))
        print(f"Wrote {len(fixtures)} fixtures")

    old = json.loads(OUT.read_text()) if OUT.exists() else {"matches": []}
    # Guard against a partial or empty API reply wiping good data
    if len(matches) < len(old.get("matches", [])):
        sys.exit(f"API returned {len(matches)} matches, fewer than the {len(old['matches'])} on file; not overwriting")
    pairs = {(x["home"], x["away"]) for x in matches}
    if len(pairs) != len(matches):
        sys.exit("Duplicate fixtures in API reply; not overwriting")

    key = lambda ms: [(x["home"], x["away"], x["hg"], x["ag"]) for x in ms]
    if sorted(key(matches)) == sorted(key(old.get("matches", []))) and old.get("source", "").startswith("football-data"):
        print("No new results")
        return
    from datetime import datetime, timezone
    out = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "source": "football-data.org", "matches": matches}
    OUT.write_text(json.dumps(out, indent=1))
    print(f"Wrote {len(matches)} results")


if __name__ == "__main__":
    main()
