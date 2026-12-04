# Premier League relegation simulator

Plays out the rest of the Premier League season 1,000 times in the browser, using this season's results and EA Sports FC 27 squad ratings. Built by ClearCut Insights.

## How it updates

`.github/workflows/update.yml` runs twice a day. It calls football-data.org for finished matches, rewrites `data/results.json` if anything has changed, and republishes the site on GitHub Pages.

It needs one repository secret, `FOOTBALL_DATA_KEY`, holding a free key from https://www.football-data.org/client/register.

To run an update straight away: Actions tab > "Update results and publish" > Run workflow.

## Files

- `index.html`: the simulator page
- `data/results.json`: results so far (updated automatically)
- `data/squads.json`: EA FC 27 launch ratings (static; edit by hand to refresh)
- `scripts/update_results.py`: the updater (Python standard library only)

Data provided by football-data.org.
