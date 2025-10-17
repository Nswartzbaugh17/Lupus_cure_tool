
import io
import re
from typing import Dict, Any, Tuple, List, Optional

import pdfplumber

# ------------------------------
# Canonical field map (schema keys) with synonyms & regex
# ------------------------------

FIELD_PATTERNS: Dict[str, List[re.Pattern]] = {
    # Core hematology
    "hemoglobin_g_dl": [
        re.compile(r"\bH(?:emoglobin|GB)\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*g/?dL", re.I),
        re.compile(r"\bH(?:emoglobin|GB)\b[:\s]*([0-9]+(?:\.[0-9]+)?)\b", re.I),
    ],
    "wbc_k_ul": [
        re.compile(r"\bWBC\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*x?10\^?3?/?µ?L", re.I),
        re.compile(r"\bWBC\b[:\s]*([0-9]+(?:\.[0-9]+)?)\b", re.I),
    ],
    "platelets_k_ul": [
        re.compile(r"\bPlatelets?\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*x?10\^?3?/?µ?L", re.I),
        re.compile(r"\bPLT\b[:\s]*([0-9]+(?:\.[0-9]+)?)\b", re.I),
    ],
    # Inflammation
    "esr_mm_h": [
        re.compile(r"\bESR\b[:\s]*([0-9]+)\s*mm/?h", re.I),
        re.compile(r"(Sed(?:imentation)?\s*Rate)\b[:\s]*([0-9]+)\b", re.I),
    ],
    "crp_mg_dl": [
        re.compile(r"\bCRP\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
        re.compile(r"\bC[-\s]?reactive\s*protein\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    # Renal
    "creatinine_mg_dl": [
        re.compile(r"\bCreatinine\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
    ],
    "egfr_ml_min_173": [
        re.compile(r"\b(?:eGFR|GFR)\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mL/?min/1\.73\s*m\^?2", re.I),
        re.compile(r"\b(?:eGFR|GFR)\b[:\s]*([0-9]+(?:\.[0-9]+)?)\b", re.I),
    ],
    "upcr_g_g": [
        re.compile(r"\bUPCR\b[:\s]*([0-9]+(?:\.[0-9]+)?)\b", re.I),
        re.compile(r"\bProtein/Creatinine\s*Ratio\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    # Complement
    "c3_mg_dl": [
        re.compile(r"\bC3\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
        re.compile(r"\bComplement\s*C3\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    "c4_mg_dl": [
        re.compile(r"\bC4\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
        re.compile(r"\bComplement\s*C4\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    "ch50_u_ml": [
        re.compile(r"\bCH50\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*U/?mL", re.I),
    ],
    # Immunology
    "ana_titer": [
        re.compile(r"\bANA\b[:\s]*(?:titer\s*)?(\d+:\d+)", re.I),
    ],
    "ana_pattern": [
        re.compile(r"\bANA.*?(homogeneous|speckled|nucleolar|centromere|cytoplasmic)\b", re.I),
    ],
    "anti_dsDNA_IU_ml": [
        re.compile(r"\banti[-\s]?dsDNA\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*IU/?mL", re.I),
        re.compile(r"\bdsDNA\b[:\s]*([0-9]+(?:\.[0-9]+)?)\b", re.I),
    ],
    "anti_Sm_positive": [
        re.compile(r"\banti[-\s]?Sm(ith)?\b[:\s]*(positive|negative|pos|neg)", re.I),
    ],
    "anti_RNP_positive": [
        re.compile(r"\banti[-\s]?RNP\b[:\s]*(positive|negative|pos|neg)", re.I),
    ],
    "anti_SSA_positive": [
        re.compile(r"\b(SSA|Ro)\b[:\s]*(positive|negative|pos|neg)", re.I),
    ],
    "anti_SSB_positive": [
        re.compile(r"\b(SSB|La)\b[:\s]*(positive|negative|pos|neg)", re.I),
    ],
    # aPL
    "lac_ratio_drvvt": [
        re.compile(r"\bDRVV?T\b[:\s]*Ratio[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
        re.compile(r"\bLupus\s*Anticoagulant\b.*?\bRatio\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    "acl_IgG_GPL": [
        re.compile(r"\banti[-\s]?cardiolipin\s*IgG\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*GPL", re.I),
        re.compile(r"\baCL\s*IgG\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    "acl_IgM_MPL": [
        re.compile(r"\banti[-\s]?cardiolipin\s*IgM\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*MPL", re.I),
        re.compile(r"\baCL\s*IgM\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    "anti_b2GPI_IgG_units": [
        re.compile(r"\banti[-\s]?β?2[-\s]?glycoprotein\s*I\s*IgG\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    "anti_b2GPI_IgM_units": [
        re.compile(r"\banti[-\s]?β?2[-\s]?glycoprotein\s*I\s*IgM\b[:\s]*([0-9]+(?:\.[0-9]+)?)", re.I),
    ],
    # Immunoglobulins
    "igg_mg_dl": [
        re.compile(r"\bIgG\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
    ],
    "iga_mg_dl": [
        re.compile(r"\bIgA\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
    ],
    "igm_mg_dl": [
        re.compile(r"\bIgM\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*mg/?dL", re.I),
    ],
    # Expanded
    "vitd_25oh_ng_ml": [
        re.compile(r"\b25[-\s]?OH\s*Vitamin\s*D\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*ng/?mL", re.I),
    ],
    "tsh_uIU_ml": [
        re.compile(r"\bTSH\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*u?IU/?mL", re.I),
    ],
    "ft4_ng_dl": [
        re.compile(r"\bFree\s*T4\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*ng/?dL", re.I),
    ],
    "dhea_s_ug_dl": [
        re.compile(r"\bDHEA[-\s]?S\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*µ?g/?dL", re.I),
    ],
    "estradiol_pg_ml": [
        re.compile(r"\bEstradiol\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*pg/?mL", re.I),
    ],
    "testosterone_ng_dl": [
        re.compile(r"\bTestosterone\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*ng/?dL", re.I),
    ],
    "prolactin_ng_ml": [
        re.compile(r"\bProlactin\b[:\s]*([0-9]+(?:\.[0-9]+)?)\s*ng/?mL", re.I),
    ],
}

BOOL_POS = {"positive","pos","reactive","detected"}
BOOL_NEG = {"negative","neg","nonreactive","not detected"}

def _to_float(s: str) -> Optional[float]:
    try:
        return float(s)
    except Exception:
        return None

def _to_bool(s: str) -> Optional[bool]:
    s = s.strip().lower()
    if s in BOOL_POS: return True
    if s in BOOL_NEG: return False
    return None

def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_parts: List[str] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text_parts.append(page.extract_text(x_tolerance=2, y_tolerance=2) or "")
    return "\n".join(text_parts)

def parse_pdf_to_fields(file_bytes: bytes) -> Dict[str, Any]:
    text = extract_text_from_pdf(file_bytes)
    fields: Dict[str, Any] = {}

    for key, patterns in FIELD_PATTERNS.items():
        for pat in patterns:
            m = pat.search(text)
            if m:
                if key.endswith("_positive"):
                    # boolean from group last
                    val = _to_bool(m.group(m.lastindex or 1))
                elif key in ("ana_titer","ana_pattern"):
                    val = m.group(m.lastindex or 1)
                else:
                    val = _to_float(m.group(m.lastindex or 1))
                if val is not None:
                    fields[key] = val
                    break  # stop at first match

    # Heuristic for ANA pattern if combined line e.g. "ANA 1:320 homogeneous"
    if "ana_titer" in fields and "ana_pattern" not in fields:
        m2 = re.search(r"ANA.*?(homogeneous|speckled|nucleolar|centromere|cytoplasmic)", text, re.I)
        if m2: fields["ana_pattern"] = m2.group(1)

    return fields, text
