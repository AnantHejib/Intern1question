# MDComputers Product Scraper

A small command-line Python scraper that searches MDComputers and exports product
details to CSV or JSON.

**Repository:** https://github.com/AnantHejib/Intern1question

See [REPORT.md](REPORT.md) for the assignment report and verification results.

## Features

- Accepts any search term from the command line
- Extracts product name, current/original price, availability, product URL, and image URL
- Supports multiple result pages and removes duplicate products
- Uses timeouts, retries, a configurable delay, and clear error messages
- Includes parser tests that do not send requests to the live website

## Setup

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Usage

```bash
python scraper.py "external harddrive"
```

The default output is `products.csv`. To scrape up to three pages and save JSON:

```bash
python scraper.py external harddrive --pages 3 --delay 1.5 --format json --output results.json
```

Show all options:

```bash
python scraper.py --help
```

Example CSV columns:

```text
name,current_price,original_price,availability,product_url,image_url
```

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Responsible use

This project sends ordinary public search-page requests only. Keep the page count
small, retain a reasonable delay, and follow the website's terms and published
crawling rules. Website markup and access controls can change. If Cloudflare blocks
the request, the script exits with an explanation; it does not bypass CAPTCHAs or
other access controls.
