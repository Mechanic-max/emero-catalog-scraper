# Emero Catalog Scraper

A Python e-commerce catalog scraper built to crawl categories, paginated product listings, detailed specifications, pricing, images, and product variants from **emero.de** into structured JSON batches.

> **Archived Portfolio Project:** Target site layouts, pagination URLs, product data attributes, and anti-bot protections on `emero.de` may have changed since this scraper was originally developed.

## Features & Workflow

1. **Category & Link Discovery (`target_url`, `extract_sub_categories`, `next_page`)**:
   - Traverses top-level navigation categories and recursive subcategories while skipping brand index pages.
   - Follows AJAX pagination links and saves discovered product URLs to `Emero_de_links.csv`.
2. **Product & Variant Extraction (`run_main`, `scrap`)**:
   - Visits each product URL using SeleniumBase UC mode (`Driver(uc=True)`).
   - Extracts product title, manufacturer brand, breadcrumb hierarchy (`rubrics`), item number/SKU, active and strikethrough prices (EUR), colour, descriptions, technical specification tables, and gallery image URLs.
   - Discovers and resolves additional product variants via catalog search queries.
3. **Batched JSON Export**:
   - Writes structured product records in timestamped JSON batches (default: every 100 records, plus a final flush).

## Project Structure

```text
emero-catalog-scraper/
├── main_emero_de.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Tech Stack

- **Python 3.9+**
- **SeleniumBase (UC Mode)** – Automated Chrome browser navigation
- **Scrapy (`scrapy.selector.Selector`)** – XPath-based HTML parsing
- **JSON & CSV (Standard Library)** – Link queuing and batched catalog export

## Setup & Usage

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Prepare `Emero_de_links.csv` (one product URL per row), or uncomment `scraper.target_url(...)` in `main_emero_de.py` to crawl product links first, then run:

   ```bash
   python main_emero_de.py
   ```

## Disclaimer

This repository is provided strictly for educational and portfolio demonstration purposes. Always review and respect target websites' `robots.txt`, terms of service, and applicable data regulations before scraping.
