# SANTEH Auto Bot — Community Edition

A standalone vehicle-auction screening assistant derived from the SANTEH_AUTO_BOT project. This edition uses an offline, user-supplied JSON catalog; it has no dependency on the maintainer's Telegram, Apify, Gemini, Cloudflare or GitHub credentials. The command engine runs locally, or responds to its own Telegram owner when explicitly enabled.

**Status:** Early public release (MIT). This is an independently runnable edition, not a hosted service. The original production system is separate. External usage has not yet been established. Start with the synthetic offline catalog below.

## Quick start (offline)

Python 3.12; standard library only. Clone this repository or download its source ZIP, then open a terminal in the project root and run:

```sh
git clone https://github.com/maak3305/SANTEH_AUTO_BOT_Community.git
cd SANTEH_AUTO_BOT_Community
```

Run the following examples (commands and output are currently in Russian):

```sh
python community_bot.py --command '/cars'
python community_bot.py --command '/cars --max-km 80000 --run-drive'
python community_bot.py --command '/car DEMO-1'
python community_bot.py --command '/calc 4000 500 300 1000 400 600 5000 1000 0 0'
python community_bot.py --command '/maxbid 15000 500 3 300 1000 400 600 5000 1000 0'
```

All examples use invented vehicles and sample cost inputs. No network request is performed unless Telegram mode is explicitly selected. Run `python community_bot.py` for interactive terminal mode. All numeric costs must use the same currency. Cost component names reflect the original import route; customs and repair figures are supplied by the user, not computed from assumed legal privileges or tariff tables.

## Use your own catalog

`python community_bot.py --catalog local-data/my-catalog.json --command '/cars sedan'`

Provide a JSON list of up to 1,000 objects (maximum 2 MiB). Each object has a unique `id`, a `title`, and optionally `year`, `_mileage_km` (kilometres), `start_code`, `primary_damage` and `loss_type`. Unknown fields are ignored. Missing mileage is not considered a match for a maximum-mileage filter. Only source data you have permission to use should be imported. Never commit your private catalog or production state; the sample `examples/catalog.json` is synthetic.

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
