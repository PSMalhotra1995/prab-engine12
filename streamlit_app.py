
import os
import streamlit as st
import yaml
from dotenv import load_dotenv

from prab.engine.generate import initial_phase, final_phase
from prab.engine.llm import initial_phase_llm, final_phase_llm

st.set_page_config(page_title="PRAB — LLM-first", layout="wide")
st.title("PRAB — Predictive Referral Analysis for Brain & Spine (LLM-first)")
st.caption("August 2025 rule-locked registrar-style triage")

# Load .env if present, then fallback to Streamlit secrets
load_dotenv()
if not os.getenv("OPENAI_API_KEY"):
    try:
        os.environ["OPENAI_API_KEY"] = st.secrets.get("OPENAI_API_KEY", "")
    except Exception:
        pass
key_present = bool(os.getenv("OPENAI_API_KEY"))


# Sidebar status
st.sidebar.markdown("### Runtime status")
key_present = key_present

# HARD REQUIREMENT: Do not run without an API key
if not key_present:
    
# If key missing, offer a secure input box (session-only)
if not key_present:
    st.error("🔑 OpenAI API key is required to run PRAB in LLM mode.", icon="🚫")
    with st.form("api_key_form", clear_on_submit=True):
        entered = st.text_input("Paste your OpenAI API key", type="password", placeholder="sk-...")
        col1, col2 = st.columns([1,3])
        with col1:
            submitted = st.form_submit_button("Use this key")
        with col2:
            st.caption("Session-only. Not saved to disk or logs.")
    if submitted:
        if entered and entered.startswith("sk-"):
            os.environ["OPENAI_API_KEY"] = entered
            st.session_state["api_key_set"] = True
            st.success("API key loaded for this session. Reloading…")
            st.rerun()
        else:
            st.warning("That doesn’t look like a valid key. It should start with `sk-`.")
    st.stop()


st.sidebar.write("LLM key loaded:", "✅" if key_present else "❌")

if not key_present:
    st.warning("🔑 No OpenAI API key detected. Add it via `.env` (OPENAI_API_KEY=...), environment variable, or Streamlit Secrets.", icon="⚠️")


st.sidebar.header("MDT Map")
with open("prab/config/mdt_map.yaml", "r") as f:
    mdt_cfg = yaml.safe_load(f)
st.sidebar.json(mdt_cfg, expanded=False)

# LLM is default ON if key present
use_llm = st.toggle("Use language model (LLM) for generation", value=True if key_present else False)
st.caption("Tip: Without a key, the rule-based engine runs as a deterministic demo.")

st.caption(f"Generator path: {'**LLM** ✅' if (use_llm and key_present) else '**Rule-based** ⚙️'}")


st.header("1) Initial referral")
ref_text = st.text_area("Paste the Orion-style referral text here", height=240)

if st.button("Generate Summary + Missing Data Plan"):
    if not ref_text.strip():
        st.warning("Please paste the referral text first.")
    else:
        if use_llm and key_present:
            try:
            out_md = initial_phase_llm(ref_text)
            st.subheader("Registrar-style summary + triage + plan (missing data)")
            st.markdown(out_md)
        except Exception as e:
            st.error("LLM generation failed — falling back to rule-based engine.\n\nDetails: " + str(e))
            out = initial_phase(ref_text)
            st.subheader("Registrar-style summary")
            st.markdown(out.summary)
            st.subheader("🔶 Triage")
            st.markdown(out.triage)
            st.subheader("Plan (missing data request)")
            st.markdown("\n".join(out.plan))

st.header("2) Referrer update → Finalise")
updates = st.text_area("Paste the referrer's update (answers to missing prompts)", height=180)

if st.button("Generate Updated Summary + Final Plan"):
    if not ref_text.strip():
        st.warning("Please paste the original referral first (section 1).")
    else:
        if use_llm and key_present:
            try:
            out_md2 = final_phase_llm(ref_text, updates)
            st.subheader("Updated summary + triage + definitive plan")
            st.markdown(out_md2)
        except Exception as e:
            st.error("LLM generation failed — falling back to rule-based engine.\n\nDetails: " + str(e))
            out2 = final_phase(ref_text, updates)
            st.subheader("Updated summary")
            st.markdown(out2.summary)
            st.subheader("🔶 Triage")
            st.markdown(out2.triage)
            st.subheader("Plan (definitive)")
            st.markdown("\n".join(f"- {p}" for p in out2.plan))

st.markdown("---")
st.caption("Stateless by default — no referrals are stored. Replace the rule-based engine with a full LLM pipeline when ready.")
