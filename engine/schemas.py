
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator

class CoreLabs(BaseModel):
    # Hematology
    hemoglobin_g_dl: Optional[float] = Field(None, description="g/dL")
    wbc_k_ul: Optional[float] = Field(None, description="x10^3/µL")
    platelets_k_ul: Optional[float] = Field(None, description="x10^3/µL")
    reticulocytes_percent: Optional[float] = None
    # Inflammation
    esr_mm_h: Optional[float] = None
    crp_mg_dl: Optional[float] = None
    # Chemistry / renal
    creatinine_mg_dl: Optional[float] = None
    egfr_ml_min_173: Optional[float] = None
    upcr_g_g: Optional[float] = None  # urine protein/creatinine ratio
    # Complement
    c3_mg_dl: Optional[float] = None
    c4_mg_dl: Optional[float] = None
    ch50_u_ml: Optional[float] = None
    # Immunology
    ana_titer: Optional[str] = None  # e.g., "1:160"
    ana_pattern: Optional[str] = None
    anti_dsDNA_IU_ml: Optional[float] = None
    anti_Sm_positive: Optional[bool] = None
    anti_RNP_positive: Optional[bool] = None
    anti_SSA_positive: Optional[bool] = None
    anti_SSB_positive: Optional[bool] = None
    # aPL
    lac_ratio_drvvt: Optional[float] = None
    acl_IgG_GPL: Optional[float] = None
    acl_IgM_MPL: Optional[float] = None
    anti_b2GPI_IgG_units: Optional[float] = None
    anti_b2GPI_IgM_units: Optional[float] = None
    # Immunoglobulins
    igg_mg_dl: Optional[float] = None
    iga_mg_dl: Optional[float] = None
    igm_mg_dl: Optional[float] = None

class ExpandedLabs(BaseModel):
    # Interferon signature (arbitrary 0-10 or lab-provided score)
    ifn_signature_score: Optional[float] = None
    # Flow cytometry
    cd19_bcells_abs_k_ul: Optional[float] = None
    plasmablasts_abs_k_ul: Optional[float] = None
    cd38hi_plasma_cells_abs_k_ul: Optional[float] = None
    tregs_abs_k_ul: Optional[float] = None
    # Endocrine
    vitd_25oh_ng_ml: Optional[float] = None
    tsh_uIU_ml: Optional[float] = None
    ft4_ng_dl: Optional[float] = None
    dhea_s_ug_dl: Optional[float] = None
    estradiol_pg_ml: Optional[float] = None
    testosterone_ng_dl: Optional[float] = None
    prolactin_ng_ml: Optional[float] = None
    # Viral
    ebv_vca_IgG_positive: Optional[bool] = None
    ebv_ea_positive: Optional[bool] = None
    ebv_pcr_copies_ml: Optional[float] = None
    # Complement genetics
    c4_copy_number_low: Optional[bool] = None

class Context(BaseModel):
    sex: Optional[str] = Field(None, description="male/female")
    age_years: Optional[int] = None
    sle_dai: Optional[float] = None  # SLEDAI-2K score if available
    bilag_grade: Optional[str] = None
    nephritis_biopsy_class: Optional[str] = None
    has_thrombosis_history: Optional[bool] = None
    pregnancy_plans_next_12mo: Optional[bool] = None
    smoking_status: Optional[str] = None  # current/former/never
    uv_photosensitivity: Optional[bool] = None
    diet_pattern: Optional[str] = None  # optional free text
    notes: Optional[str] = None

class PatientPayload(BaseModel):
    core: CoreLabs
    expanded: Optional[ExpandedLabs] = ExpandedLabs()
    context: Optional[Context] = Context()
    
    @validator('context')
    def validate_context(cls, v):
        if v and v.sex:
            v.sex = v.sex.lower()
        return v
