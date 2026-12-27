import re
import streamlit as st
from paywall import show_paywall
try:
    from google import genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
MAX_AI_CALLS = 20

def ask_gemini(prompt: str) -> str | None:
    if not GENAI_AVAILABLE:
        st.error("Install google-genai first.")
        return None
    if st.session_state.get("ai_calls", 0) >= MAX_AI_CALLS:
        st.warning("20 AI calls limit reached for this session.")
        return None
    
    api_key = st.secrets.get("GEMINI_API_KEY")
    if not api_key:
        st.error(" Add GEMINI_API_KEY to Streamlit Secrets. Basic CV still works!")
        return None
    try:
        client = genai.Client(api_key=api_key)
        try:
            res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
        except Exception:
            res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
            
        st.session_state["ai_calls"] = st.session_state.get("ai_calls", 0) + 1
        return res.text.strip()
    except Exception as e:
        st.error(f"AI is busy right now. Free PDF still works! ({e})")
        return None

def check_keywords(cv_text: str, advert_text: str) -> tuple[int, list[str]]:
    ignore = {"the", "and", "for", "with", "that", "have", "this", "will", "your", "from", "must", "able", "work", "skills", "experience", "south", "africa"}
    ad_words = [w for w in re.findall(r"\b[a-zA-Z]{4,}\b", advert_text.lower()) if w not in ignore]
    keywords = list(dict.fromkeys(ad_words))[:20]
    if not keywords:
        return 0, []
    
    cv_words = set(re.findall(r"\b[a-zA-Z]{4,}\b", cv_text.lower()))
    matched = [w for w in keywords if w in cv_words]
    missing = [w for w in keywords if w not in cv_words]
    return int((len(matched) / len(keywords)) * 100), missing[:8]