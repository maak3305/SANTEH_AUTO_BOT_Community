# SANTEH Auto Bot — Community Edition

Compare vehicle auction lots before bidding. Import your own CSV, Excel or JSON file, review damage flags and estimate a maximum bid from your budget. The demo runs locally with Python 3.12 and needs no account or API keys.

[Download latest release](https://github.com/maak3305/SANTEH_AUTO_BOT_Community/releases/latest) · [Калькулятор на русском](https://maak3305.github.io/SANTEH_AUTO_BOT_Community/ru.html) · [Open the browser demo](https://maak3305.github.io/SANTEH_AUTO_BOT_Community/) · [Share feedback on GitHub](https://github.com/maak3305/SANTEH_AUTO_BOT_Community/issues/new?title=Feedback+on+lot+comparison&body=Please+use+synthetic+examples+only.+Omit+VINs%2C+credentials+and+personal+information.%0A%0AWhat+I+tried+%28CLI%2C+dashboard+or+Telegram%29%0A%0AWhat+was+clear+or+confusing%0A%0AWhat+would+help+me+compare+two+lots%0A)

## What does a high score mean?

Here is a comparison from the [synthetic sample catalog](examples/catalog.json).

| Lot | Mileage | Reported damage | Condition | Data coverage | Risk |
| --- | ---: | --- | ---: | ---: | --- |
| DEMO-1 · Example Sedan | 60,000 km | Minor dents | 96/100 | 67% | Unknown |
| DEMO-2 · Example SUV | 120,000 km | Flood | 47/100 | 67% | Critical |

The sedan scores 96/100 on known criteria, but only four of six fields are available. Its risk is unknown. The SUV has both a flood disclosure and a stationary status. Neither score is a probability or a substitute for inspection.

This early MIT release runs independently of the original production system. The optional Telegram mode uses your own bot. External adoption has not yet been established.

## Quick start (offline)

Python 3.12; standard library only. Clone this repository or download its source ZIP, then open a terminal in the project root and run:

```sh
git clone https://github.com/maak3305/SANTEH_AUTO_BOT_Community.git
cd SANTEH_AUTO_BOT_Community
```

Russian is the default. Use `--lang en` for English in the terminal, Telegram and the web demo.

```sh
python community_bot.py --lang en --command '/compare DEMO-1 DEMO-2'
python community_bot.py --command '/cars'
python community_bot.py --command '/cars --max-km 80000 --run-drive'
python community_bot.py --command '/car DEMO-1'
python community_bot.py --command '/calc 4000 500 300 1000 400 600 5000 1000 0 0'
python community_bot.py --command '/maxbid 15000 500 3 300 1000 400 600 5000 1000 0'
```

All examples use invented vehicles and sample cost inputs. No network request is performed unless Telegram mode is explicitly selected. Run `python community_bot.py` for interactive terminal mode. All numeric costs must use the same currency. Cost component names reflect the original import route; customs and repair figures are supplied by the user, not computed from assumed legal privileges or tariff tables.

## Try the web demo

[Open the interactive demo](https://maak3305.github.io/SANTEH_AUTO_BOT_Community/) without installing Python. Choose a sample car, edit the costs and compare the estimated total with your budget. Start with the three synthetic lots or import a [CSV file](docs/sample.csv) or JSON array of your own. No catalog data is transmitted by the app. Use a private device if you save favorites.

- Use UTF-8, up to 2 MiB and 1,000 records. Each record needs a unique text `id` and a `title`. Optional fields are `year`, `_mileage_km`, `start_code`, `primary_damage`, `loss_type`, `bid` and `repair`. Use plain USD amounts. Missing bid and repair amounts default to zero, so enter estimates before relying on a total. For Excel files use the local Python reader.
- Star a lot to save the imported record in this browser. Saving another lot with the same ID replaces that favorite. Clear favorites before leaving a shared device. Temporary calculator edits are not saved.
- The calculator rounds the percentage fee to cents and finds the highest affordable cent. The route comparison replaces shipping and customs in the current total with the two sets of manual quotes. Route names do not select tariffs.
- Use **Print / PDF** and choose your device's Save as PDF option. The report includes the selected lot, your costs and both route totals.

The browser flags keywords in English and Russian. These screening rules can miss damage or misinterpret negation. Check disclosures independently. The illustrations are generic. The separate Python toolkit has its own risk rules and optional Telegram mode.

### Run locally with a custom catalog

Run `python community_bot.py --web --lang en` and open [the local dashboard](http://127.0.0.1:8765/).
Filter by title or Run & Drive. The page shows the first 30 matches. Compare condition
with coverage, especially when mileage or damage information is missing.
The read-only JSON endpoint [GET /api/cars?q=sedan&lang=en](http://127.0.0.1:8765/api/cars?q=sedan&lang=en)
returns all matches. Add `&drive=1` for Run & Drive. A missing score is null.
The server listens on loopback. Local processes can read the loaded catalog.
Use synthetic examples on shared machines. Stop with Ctrl+C.

## Compare routes

```sh
python community_bot.py --lang en --command '/route Poland Gdansk 250 950 200 150'
python community_bot.py --lang en --command '/route Belarus Klaipeda 250 1000 400 600'
```

The example totals are 1,550 and 2,250 using invented quotes. Enter the destination
country, port, US transport, freight, port handling and final delivery. Quote names
with spaces. The route labels do not select tariffs. Enter current quotes for each
route. Use the same four amounts individually in /calc to avoid double counting.

## Docker CLI

```sh
docker build -t santeh-community .
docker run --rm --network none santeh-community
docker run --rm --network none santeh-community --lang en --command '/compare DEMO-1 DEMO-2'
```

The image runs as a non-root user and includes the synthetic JSON example.
Use the host Python instructions for the web demo and optional Excel reader.

## Use your own catalog

`python community_bot.py --catalog local-data/my-catalog.json --command '/cars sedan'`

Provide a JSON list of up to 1,000 objects (maximum 2 MiB). Each object has a unique `id`, a `title`, and optionally `year`, `_mileage_km` (kilometres), `start_code`, `primary_damage` and `loss_type`. Unknown fields are ignored. Missing mileage is not considered a match for a maximum-mileage filter. Only source data you have permission to use should be imported. Never commit your private catalog or production state; the sample `examples/catalog.json` is synthetic.

For CSV use [the example header](examples/catalog.csv), UTF-8 and comma separators.
Try `python community_bot.py --catalog examples/catalog.csv --lang en --command '/cars'`.
For trusted local Excel workbooks install `python -m pip install -r requirements-excel.txt`
and pass `--catalog local-data/cars.xlsx`. Use the first worksheet with the same headers,
text IDs and plain values. Formulas and cell errors are rejected. Keep both table formats
within 32 columns and 1,000 data rows. See [development](DEVELOPMENT.md) for custom sources.

## Optional Telegram mode

Create a separate bot with your own BotFather token; do not reuse an active production bot or remove its webhook. Set process environment variables `TELEGRAM_BOT_TOKEN` and `TELEGRAM_ALLOWED_USER_ID` (your positive numeric Telegram ID). Both are required; the adapter ignores other users and non-private chats. The `.env.example` is documentation only; the application does not automatically load it. Keep real credentials outside the repository. Then run:

```sh
python community_bot.py --telegram
```

The bot uses only the official Telegram Bot API for `getUpdates` and `sendMessage`. It does not forward data to any other API, run a crawler, automate bids, or send messages proactively. Use the same slash commands as offline mode. If an outbound response is uncertain it is not retried within that polling session. The polling offset is not durable across restarts. Stop with Ctrl+C. Live Telegram requests were not exercised for this preview; access and transport behavior were checked locally with mocks.

## Project layout

- `community_bot.py`: input validation, catalog filters, commands, opt-in owner-only Telegram transport.
- `calculator.py`, `car_rating.py`, `risk_assessment.py`: original independently usable core logic.
- `tests/`: original 33 relevant core tests and community-specific tests. Six original photo-integration tests are out of scope because the Gemini integration was intentionally excluded.
- `examples/`: synthetic data only.

## Tests

```sh
python -m unittest discover -s tests -v
```

No dependency installation or CI service is required. The demo and tests run without paid APIs. Scores are heuristic and may omit missing information; they do not replace inspection, legal advice, or a customs estimate. No live auction fetching, production deployment, notification schedules, photo-analysis API or actual listing data are included.

## Release and contributions

This Community Edition is distributed under the MIT license (see `LICENSE`). It contains only the code and synthetic example data included in this repository; it does not license or publish the separate private production repository. Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Please include a reproducible test with synthetic data. Report security issues as described in [SECURITY.md](SECURITY.md). See the [verification report](TEST_REPORT.md) for what was and was not tested.

## License

MIT; see [LICENSE](LICENSE).
