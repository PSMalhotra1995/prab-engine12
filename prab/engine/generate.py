
from dataclasses import dataclass
from typing import Dict, List
import re
from .prompts import needs_infection_prompts, needs_spinal_infection_prompts, VTE_LINE

@dataclass
class TriageOutput:
    summary: str
    triage: str
    plan: List[str]

def _extract_age_gender(text: str) -> str:
    t = text or ""
    m = re.search(r'(\d{1,3})\s*[- ]?(?:year[- ]old|yo)?\s*(male|female|man|woman|m|f)\b', t, re.I)
    if m:
        age = m.group(1)
        sex = m.group(2).strip().upper()
        sex = {"MALE":"M","FEMALE":"F","MAN":"M","WOMAN":"F","M":"M","F":"F"}.get(sex, sex[:1])
        return f"{age}{sex}"
    m2 = re.search(r'\b(\d{1,3})\s*(M|F)\b', t, re.I)
    if m2:
        return f"{m2.group(1)}{m2.group(2).upper()}"
    return "Age/Gender: not specified"

def _triage_label(text: str) -> str:
    low = (text or "").lower()
    if "aneurysm" in low or "subarachnoid" in low:
        return "🔴 Urgent — vascular concern"
    if "pituitary" in low or "sellar" in low or "suprasellar" in low:
        return "🟠 Needs specialist input — pituitary/sellar pathway"
    if needs_infection_prompts(text):
        if needs_spinal_infection_prompts(text):
            return "🟠 Needs specialist input — probable spinal infection"
        return "🔴 Urgent — suspected intracranial infection/abscess or wound infection"
    return "🟠 Needs specialist input"

def _grab_line(patterns, text: str) -> str:
    for pat in patterns:
        m = re.search(pat, text or "", re.I|re.M)
        if m:
            return m.group(0).strip()
    return ""

def _summarise_input(text: str) -> Dict[str,str]:
    t = text or ""
    pc = _grab_line([r"presenting complaint.*?:.*", r"history.*?:.*", r"chief complaint.*?:.*"], t) or (t.strip().splitlines() or [""])[0][:200]
    pmh_kw = re.findall(r"\b(glioblastoma|gbm|meningioma|metastasis|epilepsy|stroke|diabetes|hypertension|ihd|pe|dvt)\b", t, re.I)
    pmh = ", ".join(sorted(set(k.upper() if k.upper()=="GBM" else k.capitalize() for k in pmh_kw))) if pmh_kw else "Not provided."
    mh = "Not provided."
    if re.search(r"\brivaroxaban|apixaban|edoxaban|dabigatran|warfarin|heparin|enoxaparin\b", t, re.I): mh = "Anticoagulant"
    if re.search(r"\baspirin|clopidogrel|prasugrel|ticagrelor\b", t, re.I): mh = "Antiplatelet" if mh=="Not provided." else mh + ", antiplatelet"
    if re.search(r"\blevetiracetam|keppra|lamotrigine|valproate|phenytoin|carbamazepine\b", t, re.I): mh = ("None reported." if mh=="Not provided." else mh) + ", antiepileptic"
    if re.search(r"\bdexamethasone|prednisolone|steroid\b", t, re.I): mh = ("None reported." if mh=="Not provided." else mh) + ", steroids"
    if re.search(r"radiotherapy|radiation|chemo", t, re.I): mh = ("None reported." if mh=="Not provided." else mh) + ", chemo/radiotherapy"
    sh = _grab_line([r"functional baseline.*?:.*", r"baseline mrs.*", r"lives.*", r"independent.*"], t) or "Not provided."
    oe_parts = [p for p in [
        _grab_line([r"gcs.*"], t),
        _grab_line([r"pupils.*"], t),
        _grab_line([r"purulent.*|discharge.*|wound.*infection.*"], t),
    ] if p]
    oe = "; ".join(oe_parts) if oe_parts else "Not provided."
    concl = _grab_line([r"conclusion.*?:.*(?:\n.+)+", r"imaging key findings.*?:.*(?:\n.+)+", r"imaging report.*?:.*(?:\n.+)+"], t)
    summ = " ".join([l.strip() for l in concl.splitlines() if l.strip()])[:500] if concl else "Extract from referral text (free)."
    return {
        "Presenting complaint + duration": pc,
        "PMH": pmh,
        "MH (neurosurgically relevant)": mh if mh!="Not provided." else "Not provided.",
        "SH (functional baseline)": sh,
        "O/e": oe,
        "Imaging summary": summ,
    }

def _cranial_prompts():
    return [
        "Full neurological examination with GCS.",
        "Past medical history.",
        "Neurosurgically relevant medications (anticoagulants/antiplatelets, antiepileptics, steroids, chemo/radiotherapy).",
        "Functional baseline.",
        "CRP, WCC, temperature.",
        "Blood cultures (before antibiotics if possible).",
        "Wound status and any purulent discharge/swabs.",
        "Immunosuppression status (e.g., HIV, chemotherapy, transplant, steroids).",
        "Antibiotics already given (drug, dose, timing).",
        "Coagulation screen (PT, APTT, platelets).",
    ]

def _spinal_prompts():
    return [
        "Full neurological exam including dermatomal/myotomal mapping.",
        "Cauda equina screen (saddle anaesthesia, urinary retention/incontinence, bowel symptoms).",
        "Post-void residual bladder scan if CES suspected and not already provided.",
        "Past medical history.",
        "Neurosurgically relevant medications (anticoagulants/antiplatelets, antiepileptics, steroids, chemo/radiotherapy).",
        "Functional baseline.",
        "CRP, WCC, temperature, ESR.",
        "Blood cultures (before antibiotics if possible).",
        "Infection source history (ENT/dental/sinus/chest/skin/UTI/IVDU/wound).",
        "Immunosuppression status (e.g., HIV, chemotherapy, transplant, steroids).",
        "Recent spinal procedures/instrumentation and wound status.",
        "Antibiotics already given (drug, dose, timing).",
    ]

def initial_phase(text: str) -> TriageOutput:
    age_gender = _extract_age_gender(text)
    triage = _triage_label(text)
    fields = _summarise_input(text)
    lines = [f"**{age_gender}**"]
    for k in ["Presenting complaint + duration","PMH","MH (neurosurgically relevant)","SH (functional baseline)","O/e","Imaging summary"]:
        lines.append(f"- **{k}:** {fields[k]}")
    summary = "\n".join(lines)
    prompts = _spinal_prompts() if needs_spinal_infection_prompts(text) else (_cranial_prompts() if needs_infection_prompts(text) else [
        "Past medical history.",
        "Neurosurgically relevant medications (anticoagulants/antiplatelets, antiepileptics, steroids, chemo/radiotherapy).",
        "Functional baseline.",
        "Full neurological examination with GCS.",
    ])
    plan = ["Please provide:"] + [f"- {p}" for p in prompts]
    return TriageOutput(summary=summary, triage=triage, plan=plan)

def final_phase(original_text: str, updates_text: str) -> TriageOutput:
    age_gender = _extract_age_gender(original_text)
    triage = _triage_label(original_text)
    low = original_text.lower()
    if "pituitary" in low or "sellar" in low or "suprasellar" in low:
        plan = [
            "MRI pituitary protocol with contrast (dynamic sequences).",
            "Baseline pituitary panel: cortisol, ACTH, TSH, free T4, prolactin (check for hook effect), LH, FSH, sex hormone as applicable, IGF-1; plus U&Es, sodium, glucose.",
            "Endocrinology review at DGH for assessment and replacement if deficient.",
            "Route to CUH Pituitary MDT (single pathway).",
        ]
    elif needs_infection_prompts(original_text) and not needs_spinal_infection_prompts(original_text):
        plan = [
            "Admit under neurosurgery at CUH.",
            "Start empiric IV antibiotics per CUH protocol (defer regimen to microbiology).",
            "Urgent MRI brain with contrast + DWI.",
            "Pre-op bloods including PT, APTT, platelets.",
            "Discuss with CUH microbiology once cultures available.",
        ]
    elif needs_spinal_infection_prompts(original_text):
        plan = [
            "MRI whole spine with contrast to define extent.",
            "Blood cultures if not already taken; liaise with microbiology for targeted antibiotics.",
            "ESR/CRP trend and repeat inflammatory markers.",
            "Consider CT-guided biopsy if diagnostic uncertainty after imaging and labs.",
            "Route to Complex Spine MDT.",
        ]
    else:
        plan = ["Single most-appropriate MDT referral based on registrar review."]
    summary = (
        f"**{age_gender}**\n"
        f"- **Presenting complaint + duration:** Updated from referral and referrer reply.\n"
        f"- **PMH:** From referrer update.\n"
        f"- **MH (neurosurgically relevant):** From referrer update.\n"
        f"- **SH (functional baseline):** From referrer update.\n"
        f"- **O/e:** From referrer update.\n"
        f"- **Imaging summary:** From referral."
    )
    plan.append(VTE_LINE)
    return TriageOutput(summary=summary, triage=triage, plan=plan)
