import io
from google import genai
from google.genai import types
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer
from paywall import show_paywall
from ai_cv import ask_gemini, check_keywords

APP_NAME = "PITCHWIZ"
st.set_page_config(page_title=f"{APP_NAME} ", page_icon="image.jpg", layout="wide")

st.markdown(""" 
    <style>
    .stApp, [data-testid="stHeader"] {
        color: blue !important;
    }
    
    section[data-testid="stSidebar"] {
        background: #0f172a !important;
        border-right: 1px solid #1f2a44 !important;
        color: white;
        padding-bottom: 0rem !important; 
    }
    [data-testid="stSidebar"] .stButton > button {
        background-color: #FFD700 !important;
        border-right: 1px solid #1f2a44 !important;
        color: black;
    }
    .stDownloadButton > button {
        color: white;
        background-color: blue;
    }
    .stDownloadButton > button:hover {
        color: white;
        background-color: blue;
    }
    </style>  
""", unsafe_allow_html=True)


# --- EDIT YOUR EFT & UNLOCK DETAILS HERE ---

for k, v in {
    "is_pro": False, "ai_calls": 0, "name": "", "code": "+27 (SA)", "phone": "", "email": "",
    "town": "", "prov": "Gauteng", "job": "", "summary": "", "skills": "",
    "edu": [{"qual": "Matric (NSC)", "school": "", "yr": ""}],
    "exp": [{"role": "", "comp": "", "dates": "", "duties": ""}],
    "refs": "", "advert": "", "match_res": "", "company": "", "cl": ""
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

def clean(txt):
    return str(txt or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")

def format_phone():
    c = st.session_state.code.split(" ")[0]
    p = st.session_state.phone.strip()
    if not p:
        return ""
    if c != "Other":
        p = p.lstrip("0")
        return f"{c} {p}"
    return p

def make_pdf(data, tpl, pro, is_cl=False):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm)
    st_s = getSampleStyleSheet()
    
    if tpl == "Modern Navy (Pro)":
        c_main = colors.HexColor("#0F4C81")
    elif tpl == "Executive Gold (Pro)":
        c_main = colors.HexColor("#9A6B00")
    elif tpl == "Matric / No Exp":
        c_main = colors.HexColor("#1E6B3B")
    else:
        c_main = colors.black
        
    f_reg, f_bld = ("Times-Roman", "Times-Bold") if tpl == "Simple ATS" else ("Helvetica", "Helvetica-Bold")
    
    h1 = ParagraphStyle("H1", parent=st_s["Normal"], fontName=f_bld, fontSize=18, leading=22, textColor=c_main)
    h2 = ParagraphStyle("H2", parent=st_s["Normal"], fontName=f_bld, fontSize=11, leading=14, textColor=c_main, spaceBefore=9, spaceAfter=2)
    body = ParagraphStyle("B", parent=st_s["Normal"], fontName=f_reg, fontSize=10, leading=14, spaceAfter=4)
    foot = ParagraphStyle("F", parent=st_s["Normal"], fontName="Helvetica-Oblique", fontSize=8, textColor=colors.grey, alignment=1) 
    story = [Paragraph(clean(data["name"] or "YOUR NAME").upper(), h1)]
    
    if data["job"] and not is_cl:
        story.append(Paragraph(f"<b>{clean(data['job'])}</b>", body))
    loc = ", ".join(filter(None, [data['town'].strip().title(), data['prov'].strip()]))
    contact_parts = [p for p in [format_phone(), data['email'].strip(), loc] if p]
    story.append(Paragraph(clean(" | ".join(contact_parts)), body))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_main, spaceAfter=8))
    
    if is_cl and data.get("company", "").strip():
        story.append(Paragraph(f"<b>TO: {clean(data['company'].strip().upper())}</b>", body))
        story.append(Spacer(1, 6))
    
    def section_title(title):
        return [
            Paragraph(title, h2),
            HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey, spaceAfter=4)
        ]
    
    if is_cl:
        story.append(Paragraph(clean(data["cl"]), body))
    else:
        if data["summary"].strip():
            summ = data['summary'].strip()
            summ = summ[0].upper() + summ[1:]
            story += section_title("PERSONAL SUMMARY") + [Paragraph(clean(summ), body)]
        
        if data["skills"].strip():
            skills_list = [clean(s.strip().title()) for s in data['skills'].split(',') if s.strip()]
            story += section_title("SKILLS") + [Paragraph(" • ".join(skills_list), body)]
            
        edu_items = [Paragraph(f"<b>{clean(e['qual'])}</b> - {clean(e['school'].title())} ({clean(e['yr'])})", body) for e in data['edu'] if e['qual'].strip()]
        edu_block = (section_title("EDUCATION") + edu_items) if edu_items else []
        
        exp_items = []
        for x in data['exp']:
            if x['role'].strip():
                duties = x['duties'].strip()
                if duties:
                    duties = duties[0].upper() + duties[1:]
                exp_items.append(
                    Paragraph(f"<b>{clean(x['role'].title())}</b> at {clean(x['comp'].title())} ({clean(x['dates'])})<br/>{clean(duties)}", body)
                )
        exp_block = (section_title("WORK EXPERIENCE") + exp_items) if exp_items else []
        story += (edu_block + exp_block) if tpl == "Matric / No Exp" else (exp_block + edu_block)
        story += section_title("REFERENCES") + [Paragraph(clean(data['refs'] or "Available on request."), body)]
        
        if not pro:
            story += [Spacer(1, 16), Paragraph(f"Made with {APP_NAME} — Free SA CV Builder", foot)]
    doc.build(story)
    return buf.getvalue()

with st.sidebar:
    st.title(f" {APP_NAME}")
    st.caption("Job seeking made easy with pitchwiz")
    page = st.radio("", ["Build My CV", "Z83 Gov Checklist"])
    st.divider()
    show_paywall()
                
if page == "Build My CV":
    st.title("PITCHWIZ CV & Cover Letter builder")
    st.info("Matric • No Experience • Retail • Security • Admin • Corporate & Government Jobs")
    st.warning(" **HEED Warning:** Do **NOT** put your SA ID number or street address on your CV unless necessary.")
    
    tpl_choice = st.selectbox("Choose Template:", ["Simple ATS", "Matric / No Exp", "Modern Navy (Pro)", "Executive Gold (Pro)"])
    if "(Pro)" in tpl_choice and not st.session_state.is_pro:
        st.warning(" **Pro Template:** Unlock Pro in the sidebar to download this design.")
        tpl = "Simple ATS"
    else:
        tpl = tpl_choice
    
    col1, col2 = st.columns([1.3, 1], gap="large")
    
    with col1:
        with st.expander("1. Personal Details", expanded=True):
            st.session_state.name = st.text_input("Full Name *", st.session_state.name)
            cc, c1, c2 = st.columns([1.1, 1.4, 1.5])
            codes = ["+27 (SA)", "+234 (NG)", "+254 (KE)", "+233 (GH)", "+263 (ZW)", "+260 (ZM)", "+267 (BW)", "+1 (USA/CA)", "+44 (UK)", "Other"]
            st.session_state.code = cc.selectbox("Code", codes, index=codes.index(st.session_state.code) if st.session_state.code in codes else 0)
            st.session_state.phone = c1.text_input("Cell *", st.session_state.phone, placeholder="82 555 1234")
            st.session_state.email = c2.text_input("Email", st.session_state.email)
            c3, c4 = st.columns(2)
            st.session_state.town = c3.text_input("Town / City *", st.session_state.town)
            provinces = ["Gauteng", "Western Cape", "Kwazulu-Natal", "Eastern Cape", "Limpopo", "Mpumalanga", "North West", "Free State", "Northern Cape", "Outside SA"]
            st.session_state.prov = c4.selectbox("Province / State", provinces, index=provinces.index(st.session_state.prov) if st.session_state.prov in provinces else 0)
            st.session_state.job = st.text_input("Job Wanted *", st.session_state.job, placeholder="Cashier / Security / Accountant / Admin Clerk")
        
        with st.expander("2. Personal Summary", expanded=True):
            st.session_state.summary = st.text_area("About you:", st.session_state.summary, height=80)
            if st.session_state.is_pro and st.button(" AI: Write Summary"):
                res = ask_gemini(f"Write a short 3-sentence SA CV summary in simple English. Job: {st.session_state.job}, Skills: {st.session_state.skills}, Exp: {st.session_state.exp}")
                if res: st.session_state.summary = res; st.rerun()
                
        with st.expander("3. Skills", expanded=True):
            st.session_state.skills = st.text_input("Comma separated:", st.session_state.skills, placeholder="POS Till, MS Excel, PSIRA Grade C, Sage Pastel")
            
        with st.expander("4. Education", expanded=True):
            for i, e in enumerate(st.session_state.edu):
                e["qual"] = st.text_input(f"Qualification #{i+1}", e["qual"], key=f"eq{i}")
                a, b = st.columns([2, 1])
                e["school"] = a.text_input("School/College", e["school"], key=f"es{i}")
                e["yr"] = b.text_input("Year", e["yr"], key=f"ey{i}")
            if st.button(" Add Education"):
                st.session_state.edu.append({"qual": "", "school": "", "yr": ""}); st.rerun()
        
        with st.expander("5. Work Experience (Leave blank if none)", expanded=True):
            for i, x in enumerate(st.session_state.exp):
                x["role"] = st.text_input(f"Job Title #{i+1}", x["role"], key=f"xr{i}")
                a, b = st.columns([2, 1])
                x["comp"] = a.text_input("Company", x["comp"], key=f"xc{i}")
                x["dates"] = b.text_input("Dates", x["dates"], key=f"xd{i}")
                x["duties"] = st.text_area("Duties", x["duties"], key=f"xt{i}", height=70)
                if st.session_state.is_pro and x["duties"] and st.button(f" AI: Upgrade Job #{i+1} Bullets", key=f"ai{i}"):
                    imp = ask_gemini(f"Rewrite into 3 crisp SA CV bullet points with action verbs: {x['role']} - {x['duties']}")
                    if imp: st.session_state.exp[i]["duties"] = imp; st.rerun()
            if st.button(" Add Job"):
                st.session_state.exp.append({"role": "", "comp": "", "dates": "", "duties": ""}); st.rerun()
        
        with st.expander("6. References"):
            st.session_state.refs = st.text_area("Name, Role & Phone (or leave blank):", st.session_state.refs, height=60)
        
        if st.session_state.is_pro:
            with st.expander(" Pro: Ready-to-Send Email & WhatsApp Message", expanded=True):
                job_title = st.session_state.job.strip().title() or "Advertised Position"
                full_name = st.session_state.name.strip() or "Applicant"
                location = st.session_state.town.strip().title() or st.session_state.prov
                phone = format_phone()
                
                email_msg = (
                    f"Subject: Application for {job_title} – {full_name}\n\n"
                    f"Dear Hiring Manager,\n\n"
                    f"Please find attached my CV for the {job_title} position. "
                    f"I am based in {location} and am available for an interview at your earliest convenience.\n\n"
                    f"Kind regards,\n"
                    f"{full_name}\n"
                    f"{phone}"
                )
                st.text_area("Copy & paste into Gmail / Email / WhatsApp:", email_msg, height=180)
        else:
            st.info(" **Pro Feature:** Unlock Pro (R49 / $5) to get a ready-to-send Email & WhatsApp application message.")
        
        if st.session_state.is_pro:
            with st.expander(" AI Pro: Job Advert Matcher", expanded=True):
                st.session_state.advert = st.text_area("Paste Job Advert:", st.session_state.advert, height=100)
                if st.button(" Match & Improve CV"):
                    blob = f"{st.session_state.job} {st.session_state.summary} {st.session_state.skills} {st.session_state.exp}"
                    score, miss = check_keywords(blob, st.session_state.advert)
                    adv = ask_gemini(f"Compare SA CV to advert. List keywords to add truthfully & write a tailored summary.\nAD: {st.session_state.advert}\nCV: {blob}")
                    if adv: st.session_state.match_res = f"**Match:** {score}% | **Missing:** {', '.join(miss)}\n\n{adv}"
                if st.session_state.match_res: st.markdown(st.session_state.match_res)
                
            with st.expander(" AI Pro: Cover Letter", expanded=True):
                st.session_state.company = st.text_input("Company Name:", st.session_state.company)
                if st.button(" Generate Cover Letter"):
                    cl = ask_gemini(f"Write a polite 1-page SA cover letter for {st.session_state.name} applying for {st.session_state.job} at {st.session_state.company}. Skills: {st.session_state.skills}")
                    if cl: st.session_state.cl = cl; st.rerun()
                if st.session_state.cl:
                    st.session_state.cl = st.text_area("Edit Letter:", st.session_state.cl, height=200)
                    st.download_button(" Download Cover Letter PDF", make_pdf(st.session_state, tpl, True, is_cl=True), "Cover_Letter.pdf", "application/pdf")
    
    with col2:
        st.markdown("### Live Preview & Download")
        pdf = make_pdf(st.session_state, tpl, st.session_state.is_pro)
        
        st.download_button(" Download CV PDF", pdf, f"{st.session_state.name or 'My'}_CV.pdf", "application/pdf", type="primary")
        with st.container(border=True):
            st.markdown(f"### {st.session_state.name or 'Your Name'}")
            st.caption(f"{st.session_state.job} | {st.session_state.phone} | {st.session_state.town}, {st.session_state.prov}")
            if st.session_state.summary: st.write(st.session_state.summary)
            if st.session_state.skills: st.write(f"**Skills:** {st.session_state.skills}")
            for x in st.session_state.exp:
                if x["role"]: st.write(f"- **{x['role']}** at {x['comp']} ({x['dates']})")
            for e in st.session_state.edu:
                if e["qual"]: st.write(f"- **{e['qual']}** — {e['school']} ({e['yr']})")
else:
    st.title(" Government Job (Z83) Checklist")
    st.info("Download the **New Z83 Form (1 Jan 2021)** free at [dpsa.gov.za](https://dpsa.gov.za).")
    items = [
        ". Used the **NEW Z83 Form** (dated Effective 01 january 2021 - old forms get rejected).",
        ". Filled in exact **Reference Number** and **Post Title**, and **Department** from the advert.",
        ". Submitted **one separate Z83 + CV per post** (never combine two reference numbers on one form).",
        ". Completed **every parts in full** on the form itself(wrote 'N/A' where not applicable).",
        ". Left **no blank spaces** - wrote 'N/A' where questions do not apply to you.",
        ". **Initialed** every page and **signed + dated** the last page.",
        ". Attached your **CV** (only attach certified ID/Matric if advert asks).",
        ". Used a **paperclip instead of staples** if dropping off a printed copy.",
        ". Submitting to the **exact email or physical address** listed in the advert **before closing date & time**."
    ]
    done = sum(st.checkbox(i, key=f"z{idx}") for idx, i in enumerate(items))
    st.progress(done / len(items))
    
    if done == len(items):
        st.balloons()
        st.success("🎉 **100% Ready to Submit!** Your Z83 and CV pack meets all South African goverment requirements. Good Luck with the job!")
    else:
        st.caption(f"Completed **{done} of {len(items)}** checks - tick all boxes before submitting")