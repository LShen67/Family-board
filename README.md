# Family board

A simple always-on kitchen display for an old iPad mini 2. It shows:

- a large digital clock and the date
- a forecast every 3 hours for the next 24 hours (8 boxes), with a short tip (umbrella, coat and so on)
- ECF and FIDE rapid chess ratings (current month and change from last month), once the screen is unlocked
- school holiday countdowns, the next bank holiday (from [GOV.UK](https://www.gov.uk/bank-holidays), by itself) and the next important dates
- the dates when both children are off school together (`BOTH_OFF` in `index.html`; add new ones when the schools publish them)
- a darker theme from 7pm to 7am

The page is plain HTML, CSS and older-style JavaScript, so it runs in Safari on iOS 12.5.7, the last version the iPad mini 2 supports.

## Files

| File | What it is |
| --- | --- |
| `index.html` | The board itself (this is the home page of the site) |
| `reminders.json` | Important dates: an id, the date and a general label for each. Shown on the board and sent as GitHub reminders |
| `private/` | The private details, encrypted: names, chess ratings and the real reminder titles (see **Privacy**) |
| `scripts/vault.py` / `scripts/private_seed.py` | Open and seal the private files while a job runs |
| `scripts/remind.py` / `.github/workflows/reminders.yml` | Daily job (07:03 UTC) that opens a GitHub issue when a date is due |
| `sales.json` / `scripts/update_sales.py` / `.github/workflows/sales.yml` | Daily check (06:41 UTC) of HM Land Registry sold prices for the places in `sales_watch.json`. New sales show on the board for 2 days and stay in the file for 30 days (no older history here), with habitable rooms and floor area from the EPC register (needs the `EPC_API_KEY` secret). A place with "min_rooms" alerts only for homes with that many habitable rooms |
| `scripts/update_fide.py` / `scripts/update_ecf.py` | Fetch the latest rapid ratings from ratings.fide.com and the ECF website into private files. FIDE publishes one list a month, so that site is only asked until this month's row is saved |
| `.github/workflows/ecf.yml` | Opens the private files, runs both rating scripts (06:17 and 12:47 UTC), seals them again and saves the encrypted result. Turns the run red if a site couldn't be read |
| `scripts/watchdog.py` / `.github/workflows/watchdog.yml` | After each data job: if it has failed twice in a row, opens one `board-problem` issue (GitHub notifies you); the next good run closes it |
| `README.md` | This file |

## Settings

The weather's place is in `board_settings.json` (name, latitude, longitude). For the rest, open `index.html` and edit the `CONFIG` section near the top of the script:

```js
var CONFIG = {
  nightFrom: 19,          // dark theme starts (24-hour clock)
  nightUntil: 7           // dark theme ends
};
```

## Important-date reminders

`reminders.json` is public, so each entry holds only an id, its dates and a general label:

```json
{ "id": "r07", "date": "2027-08-04", "repeat": "yearly", "public": "Birthday", "remind_days": 7 }
```

The real title ("Mum's birthday") and any note live in the private details under the same id, and show on the board once it is unlocked. GitHub reminders use the general label.

- `date`: the first (or next) date, `YYYY-MM-DD`.
- `repeat`: `yearly` (default), `quarterly` (every 3 months), a number of weeks such as `11 weeks`, or `none`.
- `remind_days`: days before to remind (0 = on the day only; default 7).
- The board shows the next 3 dates (within 60 days, or within `remind_days` if longer). Anything happening today is shown in bold.
- **Tick off a reminder** on the board: tap it, then tap again within 5 seconds (an undo link shows for 10 seconds). With the sharing token below it then disappears on every screen within a few minutes, and no more reminders are sent for that date; without it, only on that screen.
- **Sharing ticks between screens:** once the undo link has gone, the board leaves a note (`done r07|2027-02-13`) on the locked issue labelled `ticks`. A job (`tick-sync.yml`, `scripts/sync_ticks.py`) adds it to `done.json` and deletes the note; every screen re-reads `done.json` every 5 minutes. Only the owner's notes count. Set-up, once: create a [fine-grained token](https://github.com/settings/personal-access-tokens/new) for this repository only, with **Issues: Read and write** and nothing else, and save it as the repository secret `BOARD_SYNC_TOKEN`. The next run of the chess job puts it in the encrypted details, so every unlocked screen has it. When it expires the board says so; make a new one and update the secret.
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
- The private details (names, chess ratings, reminder titles) are re-read every 6 hours; GitHub refreshes the ratings once a day.
- The air pollution forecast (London Air, via the TfL API) is read every hour. A pill appears next to the weather tip only when today or tomorrow is forecast Moderate or worse.
- If the chess card gets too full, the least urgent lines are hidden with a "+N more" note, so the forecast always stays on screen.
- The page reloads itself at 3am each day. If there is no connection then, it keeps running and tries again every 10 minutes.

## Privacy

This repository and its page are public, so nothing personal is kept in them in readable form.

- **Private details** (who the holiday countdowns are for, whose chess ratings these are and the ratings themselves, the real reminder titles and notes; the bank balance; and, once the passphrase is set, the house sales, the streets watched and the weather's place) are stored only as ciphertext in `private/`: AES-256-GCM with a key made from a passphrase (PBKDF2-SHA256, 600,000 rounds).
- **The passphrase** is the `PRIVATE_PASSPHRASE` repository secret. Type the same passphrase once on the board (the box under "Coming up"); the screen keeps only the key made from it. Until then the board shows general labels ("Child 1", "Birthday") and no chess ratings.
- **Filling them in:** paste the details as one line of JSON into the `BOARD_PRIVATE` secret (the shape is described in `scripts/private_seed.py`). The next run of the chess job encrypts them. After that the secret can be deleted.
- **Public on purpose:** reminder dates with a general label, and which occurrences are ticked off (`done.json`), so GitHub can still send reminders.
- Search engines are asked not to list the page (`noindex`).

Don't add names, addresses or private calendar links to any readable file here.

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Air pollution forecast from [London Air](https://londonair.org.uk/LondonAir/Forecast/) (Imperial College London). Powered by TfL Open Data.
Room counts: Energy Performance of Buildings Data, MHCLG, [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
House prices: HM Land Registry Price Paid Data, © Crown copyright and database right, [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Chess ratings from the [English Chess Federation](https://rating.englishchess.org.uk/).
Font: [Fredoka](https://fonts.google.com/specimen/Fredoka) from Google Fonts.
