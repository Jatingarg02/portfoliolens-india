# Contributing

Start with [installation](docs/install.md) and the [architecture overview](docs/architecture.md). Use the synthetic fixtures. Neither tests nor the offline build require a broker login.

## Run checks

Use Python 3.11 or 3.12 and Node.js 22 or later. The JavaScript tests use Node built-ins.

```sh
python -m pip install -r requirements-core.txt
python -m unittest discover -v
python build.py
node check.js
node check_prices.js
node check_risk.js
node check_journal.js
git diff --exit-code -- PortfolioLens.html
```

The final command checks for unstaged changes after rebuilding. Edit the template and source modules, then include the rebuilt page in your changes. Keep the sample files fictional because the build embeds their contents. Use a copy of the fixtures outside the repository when trying personal data.

## Before opening a pull request

- Include a focused test for new formulas, import formats or error paths. For ticker corrections, explain the sector choice.
- Explain what changed and which checks passed. Use only sample positions in screenshots.
- Review `git diff --cached` and `git status --short` for private or generated files. Never submit broker output or a database dump.
- For visual changes, open the demo on desktop and at a narrow width. JavaScript checks simulate the DOM and do not test rendering.
