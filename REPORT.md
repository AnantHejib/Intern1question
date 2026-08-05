# Assignment Report

## Problem statement

Write a Python script to scrape product details from MDComputers for a supplied
search term and publish the code on GitHub.

## Submission

- Repository: https://github.com/AnantHejib/Intern1question
- Main script: [`scraper.py`](scraper.py)
- Example search term: `external harddrive`
- Output formats: CSV and JSON

## Extracted fields

- Product name
- Current price
- Original price, when discounted
- Availability
- Product URL
- Image URL

## Implementation details

The script accepts a search term through the command line, requests MDComputers'
public search-result pages, parses product cards with Beautiful Soup, removes
duplicates, and saves structured output. It supports pagination, configurable
delays and timeouts, retries for temporary HTTP failures, and clear handling of
Cloudflare access blocks without attempting to bypass access controls.

## Verification

Verified on 6 August 2026:

- All 3 automated parser tests passed.
- A live search for `external harddrive` returned 20 products on the first page.
- Names, current prices, original prices, availability, product links, and image
  links were extracted successfully.

Run the tests with:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Run the scraper with:

```bash
python scraper.py "external harddrive"
```

## Internshala response

> I have completed the assignment and uploaded the source code to GitHub.
>
> GitHub Repository:  
> https://github.com/AnantHejib/Intern1question
>
> The scraper accepts a search term, supports pagination, extracts product names,
> current and original prices, availability, product URLs and image URLs, and
> exports results to CSV or JSON. The repository also includes setup documentation,
> error handling, request throttling, retry logic and automated parser tests.
