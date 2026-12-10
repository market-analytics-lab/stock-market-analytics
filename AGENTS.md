# Repository instructions

- Use the existing static SPX website and data generators as independent research assets. Keep TSP research code under `tsp_backtest/`, its tests under `tests/`, and its methodology under `docs/`.
- For TSP changes, run `python3 -m unittest discover -s tests -v`. Run the relevant existing suites in `.github/workflows/test-spx-pattern.yml` for browser or SPX code changes.
- Use free public sources. Record the source URL, immutable revision or file hash, date coverage, data gaps, and calendar provenance. Keep raw downloads and backtest output outside the committed website assets.
- Record experiment definitions and data cutoffs in [the experiment registry](docs/tsp-experiments.md) before running strategy comparisons. Record point-in-time availability and label maturity. Timestamp the signal and request separately, and value transfers at the posting-date C/G prices.
- Develop research on a feature branch. Changes to an existing Pages deployment or workflows that write to `main` require explicit authorization. Keep TSP verification read-only and offline from personal or brokerage accounts.
