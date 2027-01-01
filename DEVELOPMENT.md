# Development and release checks

Use Python 3.12. Run the core suite from the repository root with
`python -S -m unittest discover -s tests`. The Excel test skips without openpyxl.
For full coverage use a virtual environment, install `requirements-excel.txt`
and run `python -m unittest discover -s tests`. Telegram tests use mocks.
The CircleCI workflow runs both suites on a small Docker executor and checks the image in a separate remote Docker job.

## Adding a catalog source

A trusted Python reader receives a path and returns a list of raw row dictionaries.
The CLI selects built-in readers by file extension. Custom readers are injected by
the calling application. Catalog files cannot select executable plugins.

```python
from community_bot import BotCommands, load_catalog

def reader(source):
    return [{"id": "A", "title": "Sample sedan", "_mileage_km": 45000}]

catalog = load_catalog("sample", reader=reader)
print(BotCommands(catalog, "en").handle("/cars"))
```

Add valid and invalid fixtures. Keep them synthetic. Check the same record through
JSON and the new reader, including missing mileage, repeated IDs and invalid years.
See [contributing](CONTRIBUTING.md) and [security](SECURITY.md).

## Release checklist

1. Review the diff, test both dependency profiles and inspect CI on the proposed commit.
2. Run `sh scripts/check-docker.sh` to build and test the CLI image with networking disabled at runtime. Check that the build context excludes local data.
3. Record results in TEST_REPORT.md and update CHANGELOG.md.
4. After merge, create a GitHub Release from the verified main commit, tag it with the version and include limitations.

## Bilingual GitHub Pages

Edit the English HTML in docs/index.html. Keep the Russian copy in data-ru
attributes for plain text labels and in scripts/localize.py for metadata.
Run `python scripts/localize.py` to refresh docs/ru.html before committing.
The Python suite checks both URLs, the sitemap and the generated page.
