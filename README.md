<div align="center">

<img src="static/img/logo-readme.png" alt="DataChat logo" width="96" />

# DataChat

**Ask your data questions in plain English or Persian. Get a table and a chart back.**

Upload a CSV, type a question, and DataChat writes the SQL, runs it safely, and shows you the answer. No SQL knowledge required.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-3.18-A30000)
![LangGraph](https://img.shields.io/badge/LangGraph-agent-1C3C3C)
![SQLite](https://img.shields.io/badge/SQLite-sandbox-003B57?logo=sqlite&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-charts-FF6384?logo=chartdotjs&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

<img src="static/hero.svg" alt="DataChat preview" width="420" />

</div>

---

## Table of contents

- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Security model](#security-model)
- [API reference](#api-reference)
- [Chart rules](#chart-rules)
- [Bilingual UI](#bilingual-ui)
- [PDF export](#pdf-export)
- [Project structure](#project-structure)
- [Testing](#testing)
- [Design decisions](#design-decisions)
- [Roadmap](#roadmap)
- [Author](#author)
- [License](#license)

## Features

| | |
|---|---|
| **Natural-language questions** | Ask in English or Persian. Each question is independent (no chat memory). |
| **Self-correcting SQL agent** | A LangGraph loop generates, validates and executes SQL, and feeds errors back to the model for up to 3 attempts. |
| **Safe by design** | Model output is treated as untrusted: read-only connection, SQLite authorizer, row cap and a time limit. |
| **Table and automatic chart** | Bar or line charts are chosen by plain code rules, not by the model. |
| **Transparent** | The generated SQL is always available in a collapsible panel. |
| **History** | Every question and its result is saved per dataset. |
| **Export** | Download results as **CSV** (formula-injection safe) or **PDF** (via browser print, no server-side PDF library). |
| **Bilingual interface** | English (LTR) and Persian (RTL), switched with one button. |
| **Model-agnostic** | Works with any OpenAI-compatible API. Defaults to local Ollama, with DeepSeek as a cloud option. |
| **Jalali-aware** | Dates in years 1200 to 1600 are treated as Jalali. Persian and Arabic digits and letters are normalized. |

## How it works

```mermaid
flowchart LR
    A[Question] --> B[generate_sql]
    B -->|refusal| R[refused]
    B --> C[validate]
    C --> D[execute]
    D --> E[build_chart]
    E --> F[Table + Chart]
    C -- error, attempts < 3 --> B
    D -- error, attempts < 3 --> B
    D -- 3 failed attempts --> X[failed]
```

1. **Upload.** The CSV is validated, cleaned and stored in its own SQLite file (table `data`), named by UUID.
2. **Ask.** Only column names, types and up to 3 short sample values per column are sent to the model, never the full data.
3. **Generate.** The model returns JSON: either `{"sql": "..."}` or a `refusal` when the data cannot answer the question.
4. **Validate.** Exactly one statement, starting with `SELECT` or `WITH`.
5. **Execute.** The query runs in a locked-down, read-only SQLite sandbox. On error, the message goes back to the model and it tries again.
6. **Present.** Rows are shown as a table, with a chart when the shape of the result fits.

## Tech stack

- **Backend:** Python 3.11+, Django 5.2 LTS, Django REST Framework
- **AI orchestration:** LangGraph with the `openai` client (any OpenAI-compatible endpoint)
- **Data:** pandas for CSV parsing, standard-library `sqlite3` for per-dataset databases
- **Frontend:** Django templates, vanilla JavaScript, Chart.js, Vazirmatn font
- **Testing:** pytest and pytest-django
- All dependency versions are pinned in `requirements.txt`.

## Quick start

```bash
# 1. Clone and enter the project
git clone https://github.com/Kia-Aalam/datachat.git
cd datachat

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure the model (see Configuration below)
cp .env.example .env              # Windows: copy .env.example .env

# 5. Local model (default). Skip this if you use a cloud API
ollama pull qwen2.5-coder:3b

# 6. Create the database and run
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000>, create an account and upload `samples/sales.csv`. Then try:

> *What is the total sales for each city?*
> *مجموع فروش هر شهر چقدر است؟*

## Configuration

DataChat reads its settings from a `.env` file. Switching between providers only requires editing this file.

```ini
# --- Ollama (local, active) ---
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=qwen2.5-coder:3b
LLM_TIMEOUT=120

# --- DeepSeek (cloud API) ---
# LLM_BASE_URL=https://api.deepseek.com
# LLM_API_KEY=your-api-key-here
# LLM_MODEL=deepseek-flash
# LLM_TIMEOUT=30
```

To use the cloud API, comment out the Ollama block and enable the DeepSeek block.

| Variable | Purpose | Default |
|---|---|---|
| `LLM_BASE_URL` | OpenAI-compatible endpoint | `http://localhost:11434/v1` |
| `LLM_API_KEY` | API key (any value for Ollama) | `ollama` |
| `LLM_MODEL` | Model name | `qwen2.5-coder:3b` |
| `LLM_TIMEOUT` | Per-call timeout in seconds | `120` |
| `DJANGO_DEBUG` | `1` for development | `1` |
| `DJANGO_SECRET_KEY` | Required when `DJANGO_DEBUG` is not `1` | dev-only key in debug |

> **Privacy note.** Only column names, types and a few sample values are sent to the model. This is stated on the upload page too. Never commit `.env`: it is already in `.gitignore`.

## Security model

The SQL produced by the model is **untrusted**. It never touches Django's main database and never goes through the ORM.

- **Read-only connection** to a per-dataset SQLite file (`mode=ro`).
- **SQLite authorizer** that allows only `SELECT`, reads of table `data`, and safe functions. `load_extension`, `randomblob` and `zeroblob` are denied, and so are `DELETE`, `DROP`, `ATTACH`, `PRAGMA` and reads of `sqlite_master`.
- **One statement only**, validated before execution.
- **Resource limits:** 3-second deadline (progress handler), 500-row cap, query length limit. Runaway `WITH RECURSIVE` queries are stopped.
- **Ownership checks:** a dataset or question belonging to another user returns `404`.
- **Web hardening:** CSRF protection on, results rendered with `textContent` (never `innerHTML`), CSV export neutralizes cells beginning with `=`, `+`, `-` or `@`.
- **Rate limits:** 10 questions per minute and 100 per day per user. Questions are capped at 500 characters.
- **Uploads:** `.csv` only, 5 MB max (checked before reading), 50,000 rows, 30 columns, at most 5 datasets per user. Oversized files are rejected, never silently truncated. Files are stored under UUID names, and media files are not served directly.

## API reference

All routes live under `/api/` and use session authentication.

| Method and path | Description |
|---|---|
| `POST /datasets/` | Upload a CSV (multipart: `file`, `name`) |
| `GET /datasets/` | List my datasets |
| `GET /datasets/{id}/` | Columns and the first 20 rows |
| `DELETE /datasets/{id}/` | Delete a dataset and its file |
| `POST /datasets/{id}/questions/` | Ask a question: `{"text": "..."}` |
| `GET /datasets/{id}/questions/` | Paginated history |
| `GET /questions/{id}/csv/` | Download the result as CSV |

Example response:

```json
{
  "id": "uuid",
  "status": "success",
  "attempts": 1,
  "sql": "SELECT \"city\", SUM(\"amount\") AS total FROM data GROUP BY \"city\"",
  "result": {
    "columns": ["city", "total"],
    "rows": [["Tehran", 2150]],
    "truncated": false
  },
  "chart": { "type": "bar", "x": "city", "y": "total" },
  "error_message": null
}
```

`status` is one of `success`, `failed` or `refused`.

**Errors:** `400` invalid input, `404` not found, `413` file too large, `429` rate limited, `502` model unavailable.

## Chart rules

Charts are chosen by code, with no model involved:

| Result shape | Output |
|---|---|
| One category column and one number column, up to 30 rows | Bar chart |
| One date column and one number column | Line chart, sorted by date |
| Anything else, or a single value | Table or a big number |

## Bilingual UI

- English (LTR) is the default. The **EN / فا** switch in the top bar toggles Persian (RTL) and is remembered in a cookie.
- Built on Django's i18n with translations in `locale/fa/`. After editing them, run `python manage.py compilemessages`.
- `lang` and `dir` are set on the `<html>` tag, and the CSS uses logical properties.
- Users can ask questions in either language, whichever interface language is active. The UI language is also passed to the agent (`ui_language`) so refusals and errors come back in the right language.

## PDF export

PDFs are produced with the browser's print engine, with no server-side PDF library.

- `GET /questions/{id}/print/` renders a print-ready report, only for the owner's successful questions.
- The report includes the `DataChat` header on every page, date, dataset name, question, result table and the chart if there is one. A note appears when the result was truncated.
- Print CSS targets A4, hides buttons, keeps rows from splitting across pages and fits wide tables.
- Vazirmatn is served from `static/` so Persian text prints correctly.

## Project structure

```
datachat/
├── manage.py
├── requirements.txt
├── pytest.ini
├── config/                 # settings, urls, middleware
├── accounts/               # register, login, logout
├── datasets/               # models, API, services/importer.py, normalize.py
├── queries/
│   ├── models.py  api.py
│   └── services/
│       ├── llm.py          # OpenAI-compatible client + reply parsing
│       ├── graph.py        # LangGraph generate/validate/execute/chart loop
│       ├── sql_runner.py   # sandboxed SQLite execution
│       └── chart.py        # rule-based chart selection
├── templates/              # dashboard, dataset, auth, print
├── static/                 # css, js, Chart.js, Vazirmatn font, images
├── locale/fa/              # Persian translations
├── samples/sales.csv       # demo data
├── media/                  # per-user SQLite files (git-ignored)
└── tests/
```

## Testing

```bash
pytest
```

The suite covers:

- **Import:** size, row and column limits, cp1256 encoding, Persian digits, duplicate columns.
- **Security:** `DELETE`, `DROP`, `ATTACH`, `PRAGMA`, `sqlite_master` reads, stacked statements and infinite recursive queries are rejected or stopped.
- **Agent graph** (with a fake model, no internet needed): success, correction after an error, stopping at the third attempt, refusal.
- **Language:** first visit is English, and switching to Persian persists.
- **Access control:** one user can never reach another user's data or print page.
- **Accounts:** password change and logout.

## Design decisions

- **Light dashboard layout** (requested by the owner) instead of the dark theme in the original spec.
- **Jalali dates:** years 1200 to 1600 are treated as Jalali.
- **Deleting a dataset** is confirmed with a second click.
- **Local use first:** before deploying, set up HTTPS, a real `DJANGO_SECRET_KEY` and static file serving.

## Roadmap

Intentionally out of scope for v1, and natural next steps:

- Excel files
- Multi-table datasets and joins
- Sharing results
- Conversation memory for follow-up questions
- PostgreSQL support

## Author

Built by **Kia Aalam** · [github.com/Kia-Aalam](https://github.com/Kia-Aalam)

## License

Released under the [MIT License](LICENSE).