# OctoFetch — Project Overview
> **Powered by Coverbill**  
> An automated web scraping bot that monitors Indian power sector regulatory websites, extracts new notices/orders/tenders, stores them in Excel, downloads PDFs, and sends AI-powered email alerts.

---

## Table of Contents
1. [What the Project Does](#1-what-the-project-does)
2. [Architecture Overview](#2-architecture-overview)
3. [Project Structure](#3-project-structure)
4. [Core Components](#4-core-components)
   - [API Server (api.py)](#41-api-server-apipy)
   - [Scraper Runner (main.py)](#42-scraper-runner-mainpy)
   - [Scrapers (scrapers/)](#43-scrapers-scrapers)
   - [Storage (scrapers/storage.py)](#44-storage-scraperstoragepy)
   - [Utilities (scrapers/utils.py)](#45-utilities-scrapersutilspy)
5. [Monitored Websites (sites.json)](#5-monitored-websites-sitesjson)
6. [Email Alert System](#6-email-alert-system)
7. [Web UI](#7-web-ui)
8. [Data Flow (End-to-End)](#8-data-flow-end-to-end)
9. [Configuration (.env)](#9-configuration-env)
10. [Dependencies](#10-dependencies)
11. [How to Run](#11-how-to-run)
12. [API Reference](#12-api-reference)

---

## 1. What the Project Does

OctoFetch is an **automated regulatory intelligence bot** for the Indian power sector. It:

- 🕷️ **Scrapes** government regulatory websites every time it is triggered
- 🔍 **Deduplicates** results — never processes the same document twice
- 📅 **Filters** items older than 15 days to keep alerts relevant
- 📥 **Downloads PDFs** of documents in parallel
- 🤖 **Summarizes PDFs** using Google Gemini AI
- 📧 **Sends individual HTML email alerts** for each new item found
- 📊 **Saves all data** to a structured Excel file (`consolidated_data.xlsx`)
- 🌐 **Exposes a Web UI + REST API** to control and monitor everything

---

## 2. Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                        WEB BROWSER                           │
│              http://localhost:8000   (index.html)            │
└───────────────────────────┬──────────────────────────────────┘
                            │ HTTP
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                   FastAPI Server (api.py)                     │
│  GET /          → Serves index.html (dashboard)              │
│  GET /status    → Returns bot run status & progress          │
│  POST /run      → Triggers ScraperRunner in background       │
│  GET /data      → Returns all scraped data from Excel        │
│  GET /sites     → Lists configured sites                     │
│  POST /sites    → Adds a new site                            │
│  DELETE /sites  → Removes a site                             │
└───────────────────────────┬──────────────────────────────────┘
                            │ calls
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                  ScraperRunner (main.py)                      │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │CEA       │  │UPERC     │  │DERC      │  │NRLDC     │    │
│  │Scraper   │  │Scraper   │  │Scraper   │  │Scraper   │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘    │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │PowerMin  │  │GridIndia │  │CERC      │                   │
│  │Scraper   │  │Scraper   │  │Scraper   │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
│         (All run in parallel via ThreadPoolExecutor)         │
└───────────────┬──────────────────────┬───────────────────────┘
                │                      │
                ▼                      ▼
┌──────────────────────┐  ┌───────────────────────────────────┐
│   Excel Storage      │  │     Email Alert System            │
│ consolidated_data    │  │  - Gemini AI summarizes PDF       │
│       .xlsx          │  │  - HTML email template rendered   │
│ (one sheet per site) │  │  - Individual email per item      │
└──────────────────────┘  └───────────────────────────────────┘
```

---

## 3. Project Structure

```
scraper_bot/
│
├── api.py                  # FastAPI web server — main entry point
├── main.py                 # ScraperRunner orchestration logic
├── sites.json              # Configuration: which sites to scrape
├── index.html              # Frontend dashboard (single-page app)
├── settings.html           # Frontend settings page
├── requirements.txt        # Python dependencies
├── .env                    # Secret credentials (not committed)
├── .env.example            # Template for .env
│
├── scrapers/               # All scraper modules
│   ├── base.py             # Abstract BaseScraper class
│   ├── cea.py              # Central Electricity Authority scraper
│   ├── cercind.py          # CERC (Central Electricity Regulatory Commission)
│   ├── derc.py             # Delhi Electricity Regulatory Commission
│   ├── grid_india.py       # Grid India (POSOCO) scraper
│   ├── nrldc.py            # Northern Regional Load Despatch Centre
│   ├── powermin.py         # Ministry of Power scraper
│   ├── uperc.py            # Uttar Pradesh Electricity Regulatory Commission
│   ├── storage.py          # Excel read/write logic
│   └── utils.py            # Shared utilities (HTTP session, email, AI, PDF)
│
├── templates/
│   └── email_alert.html    # HTML email template
│
└── data/                   # Auto-created at runtime
    ├── consolidated_data.xlsx   # All scraped data (one sheet per site)
    ├── pdf attached/            # Downloaded PDF documents
    └── latest_email_alert.html  # Fallback email dump (if SMTP fails)
```

---

## 4. Core Components

### 4.1 API Server (`api.py`)

The **FastAPI** application is the backbone of the project. It:

- Serves the **Web UI** (`index.html`, `settings.html`) as static files
- Exposes a **REST API** to control the bot and query data
- Uses **CORS middleware** so the frontend can call the API freely
- Runs the scraper in a **background task** (non-blocking)

Key design: `ScraperRunner` is a **singleton** (`runner`) instantiated at module load. The API's `/run` endpoint calls `runner.run()` in a background thread to avoid blocking web requests.

---

### 4.2 Scraper Runner (`main.py`)

`ScraperRunner` is the orchestration class that manages a full scraping cycle:

#### Lifecycle
1. Sets `is_running = True`, `progress = 0`
2. Reads `sites.json` to determine which sites to scrape (optionally filtered by `site_id`)
3. Creates scraper instances for each configured site
4. Runs all scrapers **in parallel** (up to 10 threads)
5. For each scraper result: filters duplicates and old items (>15 days)
6. Downloads PDFs for new items **in parallel** (up to 5 threads per scraper)
7. Saves new items to `consolidated_data.xlsx`
8. Sends individual email alerts for each new item (up to 5 parallel email threads)
9. Sets `progress = 100`, `is_running = False`

#### Progress Tracking
- 0–80%: scraping and PDF downloading
- 80–100%: sending emails

#### Key Function: `process_scraper(scraper, session)`
Handles one scraper's full lifecycle: fetch → dedupe → date-filter → download PDFs. Returns `(sheet_name, new_items)`.

---

### 4.3 Scrapers (`scrapers/`)

All scrapers inherit from **`BaseScraper`** and implement `fetch_data()`.

#### `BaseScraper` (base.py)
```python
class BaseScraper(ABC):
    def __init__(self, session, site_config=None):
        self.session = session          # Shared requests.Session
        self.site_config = site_config  # Dict from sites.json
        self.name = site_config['name'] # Human-readable name

    @abstractmethod
    def fetch_data(self) -> list[dict]:
        # Returns: [{'Date': ..., 'Title': ..., 'Link': ..., 'Source': ...}]
        pass
```

Every `fetch_data()` returns a list of dictionaries with these standard keys:

| Key | Description |
|-----|-------------|
| `Date` | Publication date of the document |
| `Title` | Title/subject of the notice/order |
| `Link` | Direct URL to the document or PDF |
| `Source` | Name of the regulatory body |

#### Individual Scrapers

| File | Class | Website | Method |
|------|-------|---------|--------|
| `cea.py` | `CEAScraper` | cea.nic.in — Tenders | HTML table parsing |
| `uperc.py` | `UPERCScraper` | uperc.org — What's New | HTML list/table parsing |
| `derc.py` | `DERCScraper` | derc.gov.in — Notices | HTML parsing |
| `nrldc.py` | `NRLDCScraper` | nrldc.in — Tenders | HTML parsing + custom SSL |
| `powermin.py` | `PowerMinScraper` | powermin.gov.in | HTML parsing |
| `grid_india.py` | `GridIndiaScraper` | grid-india.in — Tenders | HTML parsing |
| `cercind.py` | `CERCScraper` | cercind.gov.in — multiple pages | HTML table + link parsing |

> **Note:** The `NRLDC` site uses a custom SSL adapter (`CustomSSLAdapter`) that allows legacy SSL renegotiation because nrldc.in uses an older TLS configuration.

---

### 4.4 Storage (`scrapers/storage.py`)

Handles all Excel read/write operations using **pandas** and **openpyxl**.

#### `load_history(filename, sheet_name) → set`
- Reads an Excel sheet and returns a **set of all existing `Link` values**
- Used for deduplication — if a link exists already, the item is skipped
- Returns an empty set if the file/sheet doesn't exist yet

#### `save_data(new_data, filename, sheet_name)`
- Appends new items to the correct Excel sheet
- If the file doesn't exist, creates it fresh
- If the sheet exists, reads it, concatenates new data, and writes back
- **One sheet per site** (e.g., `CEA`, `UPERC`, `DERC`, etc.)

---

### 4.5 Utilities (`scrapers/utils.py`)

Shared helper functions used across the project:

#### `get_session() → requests.Session`
- Creates a `requests.Session` with:
  - Retry logic (1 connect retry, backoff for 502/503/504)
  - Chrome-like `User-Agent` header
  - Custom SSL adapter mounted for `https://nrldc.in`

#### `parse_date(date_str) → datetime | None`
Parses date strings in these formats: `DD/MM/YYYY`, `DD-MM-YYYY`, `YYYY-MM-DD`, `DD.MM.YYYY`, `DD Month YYYY`, `DD Mon YYYY`

#### `download_pdf(session, url, save_dir, filename_prefix) → str | None`
- Downloads a PDF from a URL
- Stores in `data/pdf attached/` folder
- Returns the local file path (or `None` on failure)

#### `extract_text_from_pdf(pdf_path) → str`
- Reads a local PDF using **pypdf**
- Extracts text from the first 5 pages
- Returns the raw text string

#### `summarize_text(text) → str | None`
- Calls **Google Gemini 2.0 Flash** API
- Forces JSON output mode
- Returns a structured JSON string with: `subject_line`, `context`, `key_relaxations`, `applicable_entities`

#### `parse_summary_text(text) → dict`
- Parses the JSON from Gemini into a Python dictionary
- Falls back to defaults if JSON parsing fails

#### `send_single_email(item, recipient_email)`
- Sends one HTML email per scraped item
- Loads `templates/email_alert.html` and populates placeholders
- Attaches both a plain-text and HTML version
- Falls back to saving the email as a file if SMTP is not configured

#### `send_email(new_items, recipient_email)` *(legacy)*
- Sends a single plain-text email summarizing all new items
- Kept for backward compatibility

#### `save_email_to_file(subject, content)`
- Debug fallback: saves the email content to `data/latest_email_alert.html`

---

## 5. Monitored Websites (`sites.json`)

The bot monitors **15 pages** across **7 regulatory bodies**:

| ID | Name | URL | Type |
|----|------|-----|------|
| `cea_tenders` | CEA Tenders | cea.nic.in/tenders | CEA |
| `uperc_new` | UPERC What's New | uperc.org/WhatNew.aspx | UPERC |
| `derc_notices` | DERC Public Notices | derc.gov.in/notices | DERC |
| `nrldc_tenders` | NRLDC Tenders | nrldc.in/tender | NRLDC |
| `powermin_home` | PowerMin Home | powermin.gov.in | PowerMin |
| `grid_india_tenders` | Grid India Tenders | grid-india.in/tenders | GridIndia |
| `cerc_public_notice` | CERC Public Notices | cercind.gov.in/public-notice | CERC |
| `cerc_draft_reg` | CERC Draft Regulations | cercind.gov.in/Draft_reg | CERC |
| `cerc_disc_paper` | CERC Discussion Papers | cercind.gov.in/Disc_Paper | CERC |
| `cerc_work_paper` | CERC Working Papers | cercind.gov.in/Work_Paper | CERC |
| `cerc_study_rep` | CERC Study Reports | cercind.gov.in/Study_Rep | CERC |
| `cerc_mop_rules` | CERC MoP Rules | cercind.gov.in/MoP_Rules | CERC |
| `cerc_current_reg` | CERC Current Regulations | cercind.gov.in/Current_reg | CERC |
| `cerc_annual_report` | CERC Annual Reports | cercind.gov.in/annual_report | CERC |
| `cerc_recent_orders` | CERC Recent Orders | cercind.gov.in/recent_orders | CERC |

Sites are **dynamically configured** — you can add, remove, or edit sites through the Settings UI or the `/sites` API without touching any code.

---

## 6. Email Alert System

Each new document triggers an **individual HTML email**:

```
New Item Found
     │
     ▼
Download PDF → Extract Text (pypdf, first 5 pages)
     │
     ▼
Summarize with Gemini 2.0 Flash API (JSON output)
     │
     ▼
Populate email_alert.html template with:
  - {SOURCE}         → Regulatory body name
  - {TITLE}          → Document title
  - {DATE}           → Publication date
  - {LINK}           → Source URL
  - {TIMESTAMP}      → Email send time
  - {VAL_CONTEXT}    → AI-generated context sentence
  - {VAL_RELAXATIONS}→ AI-generated bullet points (key provisions)
  - {VAL_ENTITIES}   → Who the order applies to
     │
     ▼
Send via SMTP (TLS on port 587)
```

If SMTP credentials are missing, the email is saved to `data/latest_email_alert.html` for debugging.

---

## 7. Web UI

The frontend is a **single-page application** served by FastAPI:

### `index.html` — Dashboard
- Shows a **card for each configured site** with its data count
- **"Sync Data"** button — triggers a full scrape of all sites
- **"Sync This Site"** button (per-card) — scrapes only one site
- Real-time **progress bar** that polls `/status` every second
- Data table view for each site's scraped records

### `settings.html` — Site Management
- Lists all configured sites
- Add new sites (name, URL, scraper type)
- Delete existing sites
- Changes are saved to `sites.json` via the API

---

## 8. Data Flow (End-to-End)

```
User clicks "Sync Data" in browser
           │
           │ POST /run
           ▼
FastAPI receives request → launches ScraperRunner.run() in background thread
           │
           ├── Reads sites.json
           ├── Creates scraper instances
           │
           │ (ThreadPoolExecutor, 10 workers)
           ├── [CEAScraper.fetch_data()]    ─┐
           ├── [UPERCScraper.fetch_data()]   │  Run in parallel
           ├── [DERCScraper.fetch_data()]    │
           ├── [NRLDCScraper.fetch_data()]  ─┘
           │   ... (all 15 configured sites)
           │
           │ For each scraper result:
           ├── load_history() → get existing links (dedup check)
           ├── Filter: skip if link already seen
           ├── Filter: skip if date > 15 days old
           │
           │ (ThreadPoolExecutor, 5 workers per scraper)
           ├── download_pdf() for each new item
           │
           ├── save_data() → append to consolidated_data.xlsx
           │
           │ (ThreadPoolExecutor, 5 workers)
           ├── send_single_email() for each new item
           │     ├── extract_text_from_pdf()
           │     ├── summarize_text() → Gemini API
           │     └── SMTP send HTML email
           │
           └── progress = 100, is_running = False
```

---

## 9. Configuration (`.env`)

Create a `.env` file in the `scraper_bot/` folder:

```env
# SMTP Email Settings
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password

# Google Gemini AI API Key
GEMINI_API_KEY=your-gemini-api-key
```

> **Gmail users:** Use an [App Password](https://support.google.com/accounts/answer/185833) (not your main password) if 2FA is enabled.

> **Gemini API:** Get a free key from [Google AI Studio](https://aistudio.google.com/app/apikey).

---

## 10. Dependencies

Listed in `requirements.txt`:

| Package | Purpose |
|---------|---------|
| `requests` | HTTP client for web scraping |
| `beautifulsoup4` | HTML parsing |
| `pandas` | Data manipulation and Excel I/O |
| `openpyxl` | Excel file engine for pandas |
| `python-dotenv` | Loads `.env` file into environment |
| `pypdf` | PDF text extraction |
| `google-generativeai` | Gemini AI API client |
| `fastapi` | Web framework (not in requirements.txt but needed) |
| `uvicorn` | ASGI server to run FastAPI |

Install all dependencies:
```bash
pip install -r requirements.txt
pip install fastapi uvicorn
```

---

## 11. How to Run

### Start the Server
```bash
cd "d:\First Work\scraper_bot"
python -m uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

### Open in Browser
Navigate to: **http://localhost:8000**

### Run Scraper from Command Line (without UI)
```bash
cd "d:\First Work\scraper_bot"
python main.py
```

### Auto-restart on Crash
Use `restart_server.py` to automatically restart the server if it crashes:
```bash
python restart_server.py
```

---

## 12. API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serves the dashboard UI (`index.html`) |
| `GET` | `/settings.html` | Serves the settings page |
| `GET` | `/status` | Returns `{ is_running, progress, last_run_time, latest_results_count }` |
| `POST` | `/run` | Triggers a scrape. Body: `{ "site_id": "cea_tenders" }` (optional, omit for all sites) |
| `GET` | `/data` | Returns all scraped data from Excel as JSON `{ "data": [...] }` |
| `GET` | `/sites` | Returns the list of configured sites from `sites.json` |
| `POST` | `/sites` | Adds a new site. Body: `{ "name": "...", "url": "...", "type": "CEA" }` |
| `DELETE` | `/sites/{site_id}` | Deletes a site by ID |
| `GET` | `/scraper-types` | Returns available scraper types: CEA, UPERC, DERC, NRLDC, PowerMin, GridIndia, CERC |

---

*Generated by OctoFetch Documentation — Last updated: February 2026*
