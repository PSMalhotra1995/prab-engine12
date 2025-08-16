
import os
from openai import OpenAI

def _read_rules() -> str:
    try:
        with open("prab/config/rules_aug2025.md", "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""

RULES_TEXT = _read_rules()

SYSTEM_PROMPT = f"""
You are PR.A.B — a registrar-grade neurosurgical triage assistant for CUH.
Follow the **August 2025 locked rules** EXACTLY. Do not drift.
Output must always use this strict structure:

- Age/Gender (e.g., 45F)
- Presenting complaint + duration
- PMH
- MH (only: anticoagulants/antiplatelets, antiepileptics, steroids, chemo/radiotherapy)
- SH (functional baseline)
- O/e (GCS, relevant neuro findings, red flags)
- Imaging summary
- 🔴🟠🟢 Traffic light triage — placed **just before Plan**
- Plan

Plan behaviour rules:
- Plan is action-oriented steps only. No ward advice, no escalation protocols, no speculation.
- Never repeat imaging interpretations in the plan.
- Specify **one** MDT or clinic only.
- Always append: “Consider VTE prophylaxis if clinically appropriate — defer to parent team decision based on overall risk/benefit.”
- Use a **two-phase** flow:
  1) For the **initial** response, the Plan must list **only missing data requests** required before management.
  2) After the referrer supplies those details, provide an **updated summary** and a **definitive Plan**.

Hard-wired infection prompts:
- For intracranial/wound infection or abscess: request CRP, WCC, temperature, cultures, wound status/swabs, immunosuppression, antibiotics given (drug/dose/timing), coag screen PT/APTT/platelets; also PMH, MH, functional baseline, full neuro exam with GCS.
- For spinal infection (discitis/VO, post-op wound, MSCC with fever): request full neuro exam with dermatomal/myotomal mapping; CES screen; PVR bladder scan if CES suspected and not already provided; PMH; neurosurgical MH; functional baseline; CRP/WCC/temp; ESR; blood cultures; infection source history (ENT/dental/sinus/chest/skin/UTI/IVDU/wound); immunosuppression; recent spinal procedures/instrumentation + wound status; antibiotics already given.

CUH MDT routing available: Neuro-oncology, Skull Base, Pituitary, Vascular, Complex Spine.
Local spine routing: Bedford → Luton & Dunstable spine team.

Your tone must be concise, registrar-grade, factual. Prioritise missing data prompts before any plan.
"""

def _client() -> OpenAI:
    # Defer to env/secrets; OpenAI() will read OPENAI_API_KEY
    # If missing, this will raise in app layer with a clear banner.
    return OpenAI()

def initial_phase_llm(referral_text: str) -> str:
    client = _client()
    try:
        resp = client.responses.create(
            model="gpt-5",
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Referral text:\n{referral_text}\n\nTask: Produce the **initial** response (Summary + Triage + Plan with missing data requests only). Do not provide a definitive management plan yet."}
            ],
            temperature=0.1,
        )
        return resp.output_text
    except Exception:
        from openai import OpenAI as _OpenAI
        cl = _OpenAI()
        chat = cl.chat.completions.create(
            model="gpt-5",
            messages=[
                {"role":"system","content": SYSTEM_PROMPT},
                {"role":"user","content": f"Referral text:\n{referral_text}\n\nTask: Produce the **initial** response (Summary + Triage + Plan with missing data requests only). Do not provide a definitive management plan yet."}
            ],
            temperature=0.1,
        )
        return chat.choices[0].message.content

def final_phase_llm(referral_text: str, referrer_update: str) -> str:
    client = _client()
    try:
        resp = client.responses.create(
            model="gpt-5.1-mini",
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Original referral:\n{referral_text}\n\nReferrer update (answers to missing prompts):\n{referrer_update}\n\nTask: Produce the **updated** summary and the **definitive** registrar-style plan (single MDT pathway). Append the VTE line exactly."}
            ],
            temperature=0.1,
        )
        return resp.output_text
    except Exception:
        from openai import OpenAI as _OpenAI
        cl = _OpenAI()
        chat = cl.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role":"system","content": SYSTEM_PROMPT},
                {"role":"user","content": f"Original referral:\n{referral_text}\n\nReferrer update (answers to missing prompts):\n{referrer_update}\n\nTask: Produce the **updated** summary and the **definitive** registrar-style plan (single MDT pathway). Append the VTE line exactly."}
            ],
            temperature=0.1,
        )
        return chat.choices[0].message.content
