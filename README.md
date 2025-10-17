
# Lupus Cure Tool — Streamlit App (Clinical Decision Support)

This app operationalizes a **curative-intent** planning framework for lupus:
- **Immune reset** (B-cell/plasma-cell depletion or reboot)
- **Tolerance rebuilding** (Treg restoration, IFN control)
- **Trigger elimination** (UV, smoking, diet, vitamin D/hormonal balance)
- **Relapse prevention** (biomarker-driven micro-interventions)

> **Disclaimer:** Research prototype. Not medical advice. Requires licensed clinician oversight.

## Run Locally
```bash
# 1) Create venv
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)

# 2) Install
pip install -r requirements.txt

# 3) Run
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push this folder to a public GitHub repo.
2. In Streamlit Cloud: "New app" → pick repo/branch → set `app.py` as entrypoint.
3. Add secrets if needed (none required by default).

## Data Input
- Upload **JSON**: `{"core": {...}, "expanded": {...}, "context": {...}}` per `engine/schemas.py`
- Upload **CSV**: Single-row with any subset of field names (see schema)
- Or type values in the form

## Output
- Phenotype indices (ABI, CCI, CYI, IAI, PPI, ARI, TDI, HDI, VRI, RII)
- Driver flags and **Track** selection (A / A+ / B)
- **Stepwise plan** text (no charts), copy-paste ready

## Architecture
- `engine/schemas.py`: Pydantic models for inputs
- `engine/logic.py`: Scoring, classification, plan generation
- `engine/plan_templates.py`: Markdown output helpers
- `app.py`: Streamlit UI

## Notes
- Thresholds are conservative defaults; customize per lab ranges and institutional protocols.
- Add modules for **CAR-T/HSCT eligibility checks**, vaccination wizards, and antibiotic prophylaxis calculators as needed.
- Consider adding an audit log + PDF export for clinical records.
