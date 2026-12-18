# DataChat

Upload a CSV, ask questions in English or Persian, get a table and a chart. Django + DRF + LangGraph.

## Run locally
```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                              # Windows: copy .env.example .env
ollama pull qwen2.5-coder:3b
python manage.py migrate
python manage.py runserver
```
Open http://127.0.0.1:8000, sign up and upload `samples/sales.csv`.
To use DeepSeek, comment the Ollama lines in `.env` and enable the DeepSeek lines.
Run tests with `pytest`.

## Choices made
- Light dashboard layout (requested by the owner) instead of the dark theme in the spec.
- Dates in years 1200–1600 are treated as Jalali.
- Delete is confirmed by a second click.
- Intended for local use: set up HTTPS, a real secret key and static serving before deploying.
- Persian strings live in `locale/fa/`; run `python manage.py compilemessages` after editing.

Built by Kia Aalam — https://github.com/Kia-Aalam
