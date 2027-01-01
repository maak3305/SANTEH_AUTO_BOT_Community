# Verification report

## 0.3.0

54 Python tests passed locally. Run `node tests/catalog.test.cjs` for the standalone browser reader checks. Chromium checks covered 320, 393, 768 and 1280 px widths, sample calculations, language selection, imports, duplicates, persisted favorites, filtering and route totals. The Russian sample report printed to one A4 page. Physical iPhones were not tested.

## 0.2.0 candidate

Python 3.12.16 on Linux. All 53 tests passed with openpyxl 3.1.5.
With site packages disabled, 52 passed and the optional Excel test skipped.
The HTTP test starts a temporary loopback server and requests HTML and JSON.
CircleCI passed both Python suites on 4fab899. The separate container job builds
the image and checks the CLI without runtime networking. Check the commit status
for the result of each job. No live Telegram calls.

## 0.1.0

- Python 3.12 standard library; 45 unit tests passed (33 copied core unit cases, 12 new command/catalog/access/transport cases).
- Offline sample commands tested: `/cars`, `/car`, `/calc`, `/maxbid`; missing Telegram environment configuration fails closed.
- Telegram network transport tested with mocked requests, no live bot token or API requests.
- Source archive uses an explicit allowlist, synthetic catalog and example configuration with blank values. No Git history, cloud production configuration, financial or personal profile, operational data or external scraping code included.
- Six original Gemini/photo-integration tests omitted intentionally because the associated integration is not part of this candidate. No claim is made about the original production test suite.
- MIT license and public repository established on January 1, 2027. Real-world adoption and live Telegram end-to-end testing remain unverified.
