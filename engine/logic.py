
from typing import Dict, Any, Tuple
import math

from .schemas import PatientPayload
from .plan_templates import header, section, bullet, finalize

# ---------- Utility helpers ----------
def _titer_to_score(t:str)->int:
    if not t: return 0
    try:
        denom = int(t.split(":")[1])
    except Exception:
        return 0
    if denom >= 640: return 3
    if denom >= 160: return 2
    if denom >= 80:  return 1
    return 0

def z_low(value: float, norm_low: float, norm_high: float) -> float:
    if value is None or norm_low is None or norm_high is None: return 0.0
    if value >= norm_low: return 0.0
    # simple normalized deficiency (0 to 1+)
    return (norm_low - value) / max(1e-6, (norm_high - norm_low))

def z_high(value: float, norm_low: float, norm_high: float) -> float:
    if value is None or norm_low is None or norm_high is None: return 0.0
    if value <= norm_high: return 0.0
    return (value - norm_high) / max(1e-6, (norm_high - norm_low))

# ---------- Indices ----------
def compute_indices(p: PatientPayload) -> Dict[str, float]:
    core, ex, ctx = p.core, p.expanded, p.context
    indices = {}

    # Autoantibody Burden Index (ABI)
    abi = 0.0
    abi += _titer_to_score(core.ana_titer) * 1.0
    abi += 3.0 if (core.anti_dsDNA_IU_ml or 0) > 100 else 2.0 if (core.anti_dsDNA_IU_ml or 0) > 30 else 0.0
    abi += 1.0 if core.anti_Sm_positive else 0.0
    abi += 0.5 if core.anti_SSA_positive else 0.0
    abi += 0.5 if core.anti_SSB_positive else 0.0
    indices["ABI"] = abi  # ~0-8
    
    # Complement Consumption Index (CCI)
    c3_def = z_low(core.c3_mg_dl or 0, 90, 180)  # lab norms rough; adjust per lab
    c4_def = z_low(core.c4_mg_dl or 0, 10, 40)
    cci = (c3_def + c4_def) * 2.0
    indices["CCI"] = cci  # scaled ~0-?
    
    # Cytopenia Index (CYI)
    cyi = 0.0
    # anemia (simplified female baseline; clinician to interpret per sex/age)
    hb_low = 11.5 if (ctx and ctx.sex == "female") else 13.0
    hb_mod = 10.0
    if core.hemoglobin_g_dl is not None:
        if core.hemoglobin_g_dl < hb_mod: cyi += 2.0
        elif core.hemoglobin_g_dl < hb_low: cyi += 1.0
    # leukopenia
    if core.wbc_k_ul is not None:
        if core.wbc_k_ul < 2.0: cyi += 2.0
        elif core.wbc_k_ul < 4.0: cyi += 1.0
    # thrombocytopenia
    if core.platelets_k_ul is not None:
        if core.platelets_k_ul < 50: cyi += 2.0
        elif core.platelets_k_ul < 150: cyi += 1.0
    indices["CYI"] = cyi  # 0-6
    
    # Interferon Activity Index (IAI)
    iai = 0.0
    if ex and ex.ifn_signature_score is not None:
        iai += min(3.0, ex.ifn_signature_score/3.0)  # normalize 0-10 → 0-3
    # ESR >> CRP heuristic
    if (core.esr_mm_h or 0) > 40 and (core.crp_mg_dl or 0) < 1.0:
        iai += 1.0
    indices["IAI"] = iai  # 0-4
    
    # Plasma-cell Persistence Index (PPI)
    ppi = 0.0
    if ex and ex.cd38hi_plasma_cells_abs_k_ul and ex.cd38hi_plasma_cells_abs_k_ul > 0.05:
        ppi += 1.5
    if core.anti_dsDNA_IU_ml and core.anti_dsDNA_IU_ml > 100:
        ppi += 1.0
    if (core.igg_mg_dl or 0) > 1600:
        ppi += 0.5
    indices["PPI"] = ppi  # 0-3
    
    # APS Risk Index (ARI)
    ari = 0.0
    if core.lac_ratio_drvvt and core.lac_ratio_drvvt > 1.2: ari += 1.5
    for val in [(core.acl_IgG_GPL or 0), (core.anti_b2GPI_IgG_units or 0)]:
        if val > 80: ari += 1.5
        elif val > 40: ari += 1.0
        elif val > 20: ari += 0.5
    if ctx and ctx.has_thrombosis_history: ari += 1.0
    indices["ARI"] = ari  # 0-5+
    
    # Tolerance Deficit Index (TDI)
    tdi = 0.0
    if ex and ex.tregs_abs_k_ul is not None:
        if ex.tregs_abs_k_ul < 0.03: tdi += 1.5
        elif ex.tregs_abs_k_ul < 0.06: tdi += 1.0
    indices["TDI"] = tdi  # 0-1.5
    
    # Hormone Dysregulation Index (HDI)
    hdi = 0.0
    if ex:
        if ex.vitd_25oh_ng_ml is not None:
            if ex.vitd_25oh_ng_ml < 20: hdi += 1.0
            elif ex.vitd_25oh_ng_ml < 30: hdi += 0.5
        if ex.dhea_s_ug_dl is not None:
            # crude: below 25th percentile assumed low → +0.5
            if ex.dhea_s_ug_dl < 120: hdi += 0.5
        if ex.testosterone_ng_dl is not None and (ctx and ctx.sex == "male"):
            if ex.testosterone_ng_dl < 300: hdi += 0.5
        if ex.prolactin_ng_ml is not None and ex.prolactin_ng_ml > 25:
            hdi += 0.5
    indices["HDI"] = hdi  # 0-2.5
    
    # Viral Reactivation Index (VRI)
    vri = 0.0
    if ex and ex.ebv_ea_positive: vri += 1.0
    if ex and ex.ebv_pcr_copies_ml and ex.ebv_pcr_copies_ml > 1000: vri += 1.0
    indices["VRI"] = vri  # 0-2
    
    # Renal Injury Index (RII)
    rii = 0.0
    if p.core.upcr_g_g is not None:
        if p.core.upcr_g_g >= 3.5: rii += 3.0
        elif p.core.upcr_g_g >= 1.0: rii += 2.0
        elif p.core.upcr_g_g >= 0.2: rii += 1.0
    if p.core.egfr_ml_min_173 is not None and p.core.egfr_ml_min_173 < 60: rii += 1.0
    indices["RII"] = rii  # 0-4
    
    return indices

# ---------- Phenotype & Track selection ----------
def classify(indices: Dict[str, float]) -> Dict[str, bool]:
    return {
        "Bcell_IC_dominant": indices["ABI"]>=3 and indices["CCI"]>=1.0,
        "Plasma_persistent": indices["PPI"]>=1.5,
        "IFN_high": indices["IAI"]>=1.5,
        "Treg_deficit": indices["TDI"]>=1.0,
        "APS_dominant": indices["ARI"]>=2.0,
        "Hormonal_driver": indices["HDI"]>=1.0,
        "Viral_signal": indices["VRI"]>=1.0,
        "Renal_highrisk": indices["RII"]>=2.0
    }

def choose_track(flags: Dict[str,bool], context) -> str:
    severe = flags["Renal_highrisk"] or (context and (context.sle_dai or 0) >= 12)
    refractory = flags["Plasma_persistent"] and flags["Bcell_IC_dominant"]
    if severe and refractory:
        return "B"  # CAR-T pathway favored if eligible
    if refractory:
        return "A+"  # Track A with plasma-cell add-ons
    if severe:
        return "A"   # Start Track A; escalate per response
    # moderate disease
    if flags["Bcell_IC_dominant"] or flags["IFN_high"]:
        return "A"
    return "A"  # default conservative curative-intent stack

# ---------- Plan generation ----------
def make_plan(p: PatientPayload) -> Tuple[Dict[str,float], Dict[str,bool], str, str]:
    idx = compute_indices(p)
    flags = classify(idx)
    track = choose_track(flags, p.context)

    # Build human-readable plan
    summary_bits = []
    if p.context and p.context.sex: summary_bits.append(f"Sex: {p.context.sex}")
    if p.context and p.context.age_years: summary_bits.append(f"Age: {p.context.age_years}")
    if p.context and p.context.sle_dai is not None: summary_bits.append(f"SLEDAI: {p.context.sle_dai}")
    if p.core.anti_dsDNA_IU_ml: summary_bits.append(f"dsDNA: {p.core.anti_dsDNA_IU_ml} IU/mL")
    if p.core.c3_mg_dl is not None and p.core.c4_mg_dl is not None:
        summary_bits.append(f"C3/C4: {p.core.c3_mg_dl}/{p.core.c4_mg_dl} mg/dL")
    if p.core.upcr_g_g is not None: summary_bits.append(f"UPCR: {p.core.upcr_g_g}")
    patient_summary = " | ".join(summary_bits) if summary_bits else "Not provided"

    plan = header(patient_summary)

    # Phenotype
    phenotype_lines = []
    for k,v in flags.items():
        if v: phenotype_lines.append(k.replace("_"," "))
    if not phenotype_lines: phenotype_lines.append("No dominant driver identified — conservative Track A start")
    plan += section("Phenotype Drivers", bullet(phenotype_lines))

    # Track body
    body = []
    if track in ("A","A+"):
        body.append("**Track A (Reset Lite):** Rituximab induction → start Belimumab at week 4–6 (12–18 mo).")
        if flags["Treg_deficit"]:
            body.append("Add **Low-dose IL-2** cycles to restore Tregs (tolerance layer).")
        if flags["IFN_high"]:
            body.append("Add **Anifrolumab** for 6–12 months to extinguish type-I IFN activity.")
        if track=="A+" or flags["Plasma_persistent"]:
            body.append("Plasma-cell add-on: **Daratumumab** short course (or Bortezomib) if dsDNA/IgG persist.")
        if flags["APS_dominant"]:
            body.append("APS lane: therapeutic anticoagulation; continue B-cell stack aiming for aPL extinction.")
    elif track=="B":
        body.append("**Track B (Cellular Reboot):** Anti-CD19 **CAR-T** at experienced center.")
        body.append("Post-CAR-T maintenance: **Low-dose IL-2**; short belimumab tail optional; rigorous infection surveillance.")
        if flags["APS_dominant"]:
            body.append("Maintain anticoagulation through CAR-T; hematology consult.")
    else:
        body.append("**Track C (HSCT)** considered by risk board for severe, refractory disease.")

    # Lifestyle / endocrine / viral layer
    lifestyle = []
    lifestyle.append("Universal lifestyle stack: Vitamin D repletion to 40–60 ng/mL; no smoking; UV avoidance; Mediterranean/omega-3-forward diet; sleep/stress program.")
    if flags["Hormonal_driver"]:
        lifestyle.append("Endocrine: normalize DHEA/testosterone if low; manage hyperprolactin; endocrine co-management.")
    if flags["Viral_signal"]:
        lifestyle.append("Infectious disease consult for EBV/CMV monitoring; time immunodepletion away from active viremia.")

    # Monitoring
    monitoring = [
        "Biomarkers q8–12 wks: dsDNA, C3/C4, CBC, UPCR, ESR/CRP; flare proxy: ESR↑ with stable CRP.",
        "Action thresholds: rising dsDNA or falling C3/C4 → IL-2 booster or single RTX dose; persistent IgG/dsDNA → plasma-cell add-on.",
        "Steroid taper to zero as serologies normalize; step off MMF/CNI cautiously with renal stability."
    ]

    plan += section("Recommended Track", bullet(body))
    plan += section("Lifestyle / Endocrine / Viral Layer", bullet(lifestyle))
    plan += section("Monitoring & Exit Criteria", bullet(monitoring))
    plan += finalize()

    return idx, flags, track, plan
