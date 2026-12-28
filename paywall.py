import streamlit as st

GUMROAD_LINK = "https://katlego147.gumroad.com/l/Pro"
def show_paywall():
    if st.session_state.is_pro:
        st.success(" **PRO UNLOCKED**")
        if st.button("Lock (Test Free Model)"):
            st.session_state.is_pro = False
            st.rerun()
        return
    
    st.info(" **FREE BASIC CV**")
    st.markdown(
        "**Upgrade to Pro (R49 / $5 USD once-off):**\n"
        "- Premium Navy & Gold Templates\n"
        "- Ready-to-Send Email & WhatsApp Message\n"
        "- AI Summary & Duty Rewriter\n"
        "- Job Advert Match %\n"
        "- Cover Letter PDF & No Footer"
    )
    
    st.link_button(" Get Pro Code (R49 / $5 USD)", url=GUMROAD_LINK)
    code = st.text_input("Enter Unlock Code:", type="password", placeholder="Paste code from gumroad receipt")
    if st.button("Unlock Pro"):
        try:
            valid_codes = [c.strip() for c in st.secrets.get("UNLOCK_CODES", "founder2006").split(",")]
        except Exception:
            valid_codes = ["founder2006"]
        if code.strip() in valid_codes and code.strip() != "":
            st.session_state.is_pro = True
            st.rerun()
        else:
            st.error("Wrong code. Check your Gumroad receipt and try again.")
