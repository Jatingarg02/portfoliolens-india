# Security and private data

This tool is designed for a single user on a trusted computer. It has no multi-user authentication. Keep the server on loopback and stop it when finished. Never expose a signed-in Kite CLI through a public tunnel, remote demo or shared machine.

## Data boundaries

- The offline HTML contains the bundled sample and ticker map. Opening a personal file processes it in that browser session.
- The local dashboard sends uploaded files to the loopback Python process. Kite import requests private account holdings. Prices and historical requests use the installed brokerage CLI. Account permissions and authentication remain with the CLI.
- Saving a snapshot stores financial data locally or in the configured database. Exports and printouts can include your holdings. Treat the database, backups, reports and terminal output as private.
- Only import trusted files. Use a dedicated database role and keep passwords out of command history, source files, logs and issues.
- Ignore rules are a convenience. They cannot protect tracked files such as sample.csv or history.csv. Never replace them with personal data.

## Report an issue

Use private vulnerability reporting on the repository if enabled, or contact the maintainer privately. Describe the affected version and steps using synthetic data. Do not include live account details, credentials, tokens or broker responses in public discussions.
