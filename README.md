# Family board

A simple always-on kitchen display for an old iPad mini 2. It shows:

- a large digital clock and the date
- a forecast every 3 hours for the next 24 hours (8 boxes) in Westminster, London, with a short tip (umbrella, coat and so on)
- Louis Shen's ECF and FIDE rapid ratings (current month and change from last month)
- a darker theme from 7pm to 7am

The page is plain HTML, CSS and older-style JavaScript, so it runs in Safari on iOS 12.5.7, the last version the iPad mini 2 supports.

## Files

| File | What it is |
| --- | --- |
| `index.html` | The board itself (this is the home page of the site) |
| `reminders.json` | Important dates. Shown on the board and sent as GitHub reminders |
| `scripts/remind.py` / `.github/workflows/reminders.yml` | Daily job (07:03 UTC) that opens a GitHub issue when a date is due |
| `sales.json` / `scripts/update_sales.py` / `.github/workflows/sales.yml` | Daily check (06:41 UTC) of HM Land Registry sold prices for Maunsel Street SW1P, Nottingham One NG1 and Cross Street SW13 0PS. New sales show on the board for 2 days, with habitable rooms and floor area from the EPC register (needs the `EPC_API_KEY` secret). Nottingham One alerts only for flats with 4+ habitable rooms (about 3 bedrooms) |
| `fide.json` / `scripts/update_fide.py` | Latest FIDE rapid ratings (from ratings.fide.com), refreshed by the same daily job. FIDE publishes one list a month, so the site is only asked until this month's row is saved |
| `ecf.json` | Latest ECF rapid ratings, read by the board |
| `scripts/update_ecf.py` | Fetches the ratings from the ECF website |
| `.github/workflows/ecf.yml` | Runs both rating scripts every day at 06:17 UTC. Saves whichever site worked, then turns the run red if a site couldn't be read |
| `scripts/watchdog.py` / `.github/workflows/watchdog.yml` | After each data job: if it has failed twice in a row, opens one `board-problem` issue (GitHub notifies you); the next good run closes it |
| `README.md` | This file |

## Settings

Open `index.html` and edit the `CONFIG` section near the top of the script:

```js
var CONFIG = {
  place: 'Westminster',   // name shown with the weather
  latitude: 51.4975,      // location for the forecast
  longitude: -0.1357,
  nightFrom: 19,          // dark theme starts (24-hour clock)
  nightUntil: 7           // dark theme ends
};
```

## Important-date reminders

Edit `reminders.json`. Each entry:

```json
{ "title": "Mum's birthday", "date": "2027-08-04", "repeat": "yearly", "remind_days": 7 }
{ "title": "Dishwasher clean", "date": "2027-02-18", "repeat": "quarterly", "remind_days": 0 }
```

- `date`: the first (or next) date, `YYYY-MM-DD`.
- `repeat`: `yearly` (default), `quarterly` (every 3 months) or `none`.
- `remind_days`: days before to remind (0 = on the day only; default 7).
- `note` (optional): extra detail, e.g. how to book. It goes in the GitHub reminder; the board shows only the title.
- The board shows the next 3 dates (within 60 days, or within `remind_days` if longer). Anything happening today is shown in bold.
- **Tick off a reminder** on the board: tap it, then tap again within 5 seconds (an undo link shows for 10 seconds). This hides it on that screen only.
- **Tick off everywhere**: close its GitHub issue (from the email or the GitHub app). A job (`reminder-done.yml`) adds it to `done.json`, so it disappears on every screen and no more reminders are sent for that date. Reopen the issue to undo.
- Repeating items (yearly / quarterly) only hide the current occurrence; the next one comes back as normal.
- Every morning a GitHub job opens an issue labelled `reminder` when a date is `remind_days` away and again on the day. GitHub notifies you by email or in the GitHub app (depending on your notification settings).

## Publishing with GitHub Pages

1. Upload all three files to the root of this repository.
2. Go to **Settings → Pages**, choose **Deploy from a branch**, select `main` and `/ (root)`, then **Save**.
3. Open the site address shown on that page. Changes can take a few minutes to appear.

## Setting up the iPad

1. Open the site address in Safari and choose **Share → Add to Home Screen**.
2. **Settings → Display & Brightness → Auto-Lock → Never**, and keep the iPad plugged in.
3. **Settings → General → Accessibility → Guided Access**: turn it on, set a passcode, and set its Display Auto-Lock to Never.
4. Open the board from the Home Screen, triple-click the Home button and tap **Start**.

To leave the board, triple-click the Home button and enter the Guided Access passcode.

## How it keeps itself fresh

- The weather updates every 15 minutes, and retries every 5 minutes if the connection drops.
- The chess rating is re-read every 6 hours; GitHub refreshes `ecf.json` from the ECF website once a day.
- The air pollution forecast (London Air, via the TfL API) is read every hour. A pill appears next to the weather tip only when today or tomorrow is forecast Moderate or worse.
- If the chess card gets too full, the least urgent lines are hidden with a "+N more" note, so the forecast always stays on screen.
- The page reloads itself at 3am each day.

## Privacy

On GitHub's free plan this repository is public, so anyone can read these files. Don't add names, addresses or private calendar links.

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Air pollution forecast from [London Air](https://londonair.org.uk/LondonAir/Forecast/) (Imperial College London). Powered by TfL Open Data.
Room counts: Energy Performance of Buildings Data, MHCLG, [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
House prices: HM Land Registry Price Paid Data, © Crown copyright and database right, [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Chess ratings from the [English Chess Federation](https://rating.englishchess.org.uk/).
Font: [Fredoka](https://fonts.google.com/specimen/Fredoka) from Google Fonts.
