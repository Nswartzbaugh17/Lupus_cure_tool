
import streamlit as st
import json
import pandas as pd
from engine.schemas import PatientPayload, CoreLabs, ExpandedLabs, Context
from engine.logic import make_plan

st.set_page_config(page_title="Lupus Cure Tool", page_icon="🧬", layout="wide")

st.title("🧬 Lupus Cure Tool (Clinical Decision Support)")
st.caption("Curative-intent planning: immune reset + tolerance rebuild | *Research prototype — not medical advice*")

with st.expander("Instructions", expanded=True):
    st.markdown("""
    **How to use**
    1. Upload a JSON or CSV with lab results **or** fill the form below.
    2. Click **Generate Plan** to get the phenotype and a curative-intent track with add-ons.
    3. Copy the plan text into your notes; no charts are produced.
    
    **Supported inputs**
    - **JSON** structure: `{ "core": {...}, "expanded": {...}, "context": {...} }` matching schema.
    - **CSV**: one row with columns matching any of the `core/expanded/context` field names.
    
    **Disclaimer**: This is clinical decision support for research. Final decisions rest with licensed clinicians.
    """)

uploaded = st.file_uploader("Upload labs (JSON or CSV)", type=["json","csv"])
payload = None
errors = []

def coerce_bool(val):
    if isinstance(val, bool): return val
    if isinstance(val, str): 
        v = val.strip().lower()
        if v in ("true","yes","y","1","pos","positive"): return True
        if v in ("false","no","n","0","neg","negative"): return False
    return None

def load_from_csv(df: pd.DataFrame):
    row = df.iloc[0].to_dict()
    core_keys = CoreLabs.__fields__.keys()
    exp_keys = ExpandedLabs.__fields__.keys()
    ctx_keys = Context.__fields__.keys()
    core = {k: row.get(k) for k in core_keys if k in row}
    exp  = {k: row.get(k) for k in exp_keys if k in row}
    ctx  = {k: row.get(k) for k in ctx_keys if k in row}
    # coerce booleans
    for k in list(core.keys()):
        if isinstance(core[k], str) and core[k].strip().lower() in ("true","false","yes","no","pos","neg","positive","negative","0","1"):
            core[k] = coerce_bool(core[k])
    for k in list(exp.keys()):
        if isinstance(exp[k], str) and exp[k].strip().lower() in ("true","false","yes","no","pos","neg","positive","negative","0","1"):
            exp[k] = coerce_bool(exp[k])
    for k in list(ctx.keys()):
        if isinstance(ctx[k], str) and ctx[k].strip().lower() in ("true","false","yes","no","pos","neg","positive","negative","0","1"):
            ctx[k] = coerce_bool(ctx[k])
    return {"core": core, "expanded": exp, "context": ctx}

if uploaded is not None:
    try:
        if uploaded.type.endswith("json") or uploaded.name.endswith(".json"):
            data = json.loads(uploaded.read().decode("utf-8"))
        else:
            df = pd.read_csv(uploaded)
            data = load_from_csv(df)
        payload = PatientPayload.parse_obj(data)
        st.success("File parsed successfully.")
    except Exception as e:
        errors.append(f"Upload parse error: {e}")

st.markdown("### Or input manually")
cols = st.columns(3)

with cols[0]:
    st.subheader("Core Labs (1)")
    hemoglobin = st.text_input("hemoglobin_g_dl")
    wbc = st.text_input("wbc_k_ul")
    platelets = st.text_input("platelets_k_ul")
    esr = st.text_input("esr_mm_h")
    crp = st.text_input("crp_mg_dl")
    creat = st.text_input("creatinine_mg_dl")
    egfr = st.text_input("egfr_ml_min_173")
    upcr = st.text_input("upcr_g_g")

with cols[1]:
    st.subheader("Core Labs (2)")
    c3 = st.text_input("c3_mg_dl")
    c4 = st.text_input("c4_mg_dl")
    ana_titer = st.text_input("ana_titer", value="")
    ana_pattern = st.text_input("ana_pattern", value="")
    dsDNA = st.text_input("anti_dsDNA_IU_ml")
    anti_Sm = st.checkbox("anti_Sm_positive")
    anti_RNP = st.checkbox("anti_RNP_positive")
    anti_SSA = st.checkbox("anti_SSA_positive")
    anti_SSB = st.checkbox("anti_SSB_positive")

with cols[2]:
    st.subheader("aPL / Ig / Context")
    lac = st.text_input("lac_ratio_drvvt")
    aclg = st.text_input("acl_IgG_GPL")
    b2g = st.text_input("anti_b2GPI_IgG_units")
    igg = st.text_input("igg_mg_dl")
    sex = st.selectbox("sex", ["", "female", "male"])
    age = st.text_input("age_years")
    sledai = st.text_input("sle_dai")
    thromb = st.checkbox("has_thrombosis_history")

# Build manual payload if no file
if payload is None:
    core = {}
    def f2f(x):
        try:
            if x.strip()=="": return None
            return float(x)
        except: return None
    core.update({
        "hemoglobin_g_dl": f2f(hemoglobin),
        "wbc_k_ul": f2f(wbc),
        "platelets_k_ul": f2f(platelets),
        "esr_mm_h": f2f(esr),
        "crp_mg_dl": f2f(crp),
        "creatinine_mg_dl": f2f(creat),
        "egfr_ml_min_173": f2f(egfr),
        "upcr_g_g": f2f(upcr),
        "c3_mg_dl": f2f(c3),
        "c4_mg_dl": f2f(c4),
        "ana_titer": ana_titer if ana_titer else None,
        "ana_pattern": ana_pattern if ana_pattern else None,
        "anti_dsDNA_IU_ml": f2f(dsDNA),
        "anti_Sm_positive": bool(anti_Sm),
        "anti_RNP_positive": bool(anti_RNP),
        "anti_SSA_positive": bool(anti_SSA),
        "anti_SSB_positive": bool(anti_SSB),
        "lac_ratio_drvvt": f2f(lac),
        "acl_IgG_GPL": f2f(aclg),
        "anti_b2GPI_IgG_units": f2f(b2g),
        "igg_mg_dl": f2f(igg),
    })
    context = {
        "sex": sex if sex else None,
        "age_years": int(age) if age.strip().isdigit() else None,
        "sle_dai": f2f(sledai),
        "has_thrombosis_history": bool(thromb),
    }
    payload = PatientPayload.parse_obj({"core": core, "context": context})

if st.button("Generate Plan", type="primary"):
    try:
        indices, flags, track, plan = make_plan(payload)
        st.success(f"Track: {track}")
        st.subheader("Phenotype Indices")
        st.json(indices)
        st.subheader("Driver Flags")
        st.json(flags)
        st.subheader("Plan (copy/paste into EMR note)")
        st.code(plan, language="markdown")
    except Exception as e:
        st.error(f"Error generating plan: {e}")
        st.exception(e)


import base64
from engine.pdf_ingest import parse_pdf_to_fields

st.markdown("## PDF to JSON Converter")
st.caption("Drop a lab panel PDF and we’ll auto-extract structured fields. Review/edit, then export JSON.")

pdf_file = st.file_uploader("Upload PDF lab report", type=["pdf"], key="pdfuploader")
if pdf_file is not None:
    try:
        fields, raw_text = parse_pdf_to_fields(pdf_file.read())
        st.success("Parsed PDF successfully. Review extracted fields below.")
        # Show extracted fields as editable dict
        edited = {}
        with st.form("pdf_review"):
            st.markdown("### Extracted Fields (editable)")
            cols = st.columns(2)
            items = list(fields.items())
            half = len(items)//2 + len(items)%2
            with cols[0]:
                for k,v in items[:half]:
                    edited[k] = st.text_input(k, value=str(v))
            with cols[1]:
                for k,v in items[half:]:
                    edited[k] = st.text_input(k, value=str(v))
            st.markdown("### Context (optional)")
            sex = st.selectbox("sex", ["", "female", "male"], index=0)
            age = st.text_input("age_years", value="")
            sledai = st.text_input("sle_dai", value="")
            thromb = st.selectbox("has_thrombosis_history", ["", "true", "false"], index=0)
            submit = st.form_submit_button("Export JSON")
        if submit:
            # coerce types where possible
            def maybe_float(x):
                try:
                    return float(x)
                except: return x if x != "" else None
            payload = {"core": {}, "expanded": {}, "context": {}}
            # decide destination (core vs expanded) by known keys
            from engine.schemas import CoreLabs, ExpandedLabs
            core_keys = set(CoreLabs.__fields__.keys())
            exp_keys = set(ExpandedLabs.__fields__.keys())
            for k,v in edited.items():
                if k in core_keys:
                    payload["core"][k] = maybe_float(v) if not k.endswith("_positive") and k not in ("ana_titer","ana_pattern") else (v.lower() in ["true","positive","pos","1"])
                elif k in exp_keys:
                    payload["expanded"][k] = maybe_float(v) if not k.endswith("_positive") else (v.lower() in ["true","positive","pos","1"])
            # context
            payload["context"]["sex"] = sex if sex else None
            payload["context"]["age_years"] = int(age) if age.strip().isdigit() else None
            payload["context"]["sle_dai"] = maybe_float(sledai) if sledai else None
            payload["context"]["has_thrombosis_history"] = (thromb.lower()=="true") if thromb else None

            j = json.dumps(payload, indent=2)
            b = j.encode("utf-8")
            st.download_button("Download JSON", data=b, file_name="payload_from_pdf.json", mime="application/json")
        with st.expander("Show raw PDF text"):
            st.code(raw_text[:3000] + ("..." if len(raw_text)>3000 else ""), language="text")
    except Exception as e:
        st.error(f"Failed to parse PDF: {e}")


st.markdown("---")
st.caption("© 2025 Lupus Cure Tool — clinical research prototype")
