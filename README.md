
# PRAB — CUH Registrar-Grade Triage (LLM-first)

This repo ships **LLM integrated and enabled by default** (if an API key is present). It uses your **August 2025 locked rules**, the **two-phase workflow** (Plan = missing prompts first), and **hard-wired infection prompts** (cranial vs spinal).

## Quick start
```bash
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."   # or set in Streamlit secrets
streamlit run streamlit_app.py
```

- If an API key is detected, the app defaults to **LLM mode**.
- If not, it falls back to a deterministic rule-based demo.

## Deploy
- **Streamlit Cloud**: push to GitHub → set `OPENAI_API_KEY` in **App → Settings → Secrets**.
- **Docker**:
```bash
docker build -t prab-llm .
docker run -p 8501:8501 -e OPENAI_API_KEY="sk-..." prab-llm
```

MIT License.


## API key detection (no manual export required)
This app will look for `OPENAI_API_KEY` in:
1. **Environment variables** (recommended)
2. A local **`.env`** file in the project root (see `.env.example`)
3. **Streamlit Secrets** (on Streamlit Cloud)

If no key is found, you’ll see a yellow banner at the top of the app.
