"""Company Settings Page"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lib.database import init_db, get_company, save_company
from lib.models import CompanySettings
from lib.theme import inject_css

st.set_page_config(page_title="Settings – EstimateAI", page_icon="⚙️", layout="wide")
inject_css()
init_db()

st.markdown("### ⚙️ Company Settings")
st.caption("Manage business profile, GST details, branding and quote configurations")

c = get_company()

tabs = st.tabs(["🏢 Business Profile", "🧾 GST & Bank Details", "💬 Integrations", "💳 Billing & Plan"])

with tabs[0]:
    st.markdown("##### Company Information")
    with st.form("company_profile_form"):
        col1, col2 = st.columns(2)
        with col1:
            company_name = st.text_input("Company Name", value=c.company_name)
            owner_name   = st.text_input("Owner / Contact Person", value=c.owner_name)
            phone        = st.text_input("Phone Number", value=c.phone)
            email        = st.text_input("Email Address", value=c.email)
        with col2:
            address      = st.text_area("Office Address", value=c.address, height=110)
            website      = st.text_input("Website URL", value=c.website)
            tagline      = st.text_input("Tagline / Slogan", value=c.tagline)

        save_btn = st.form_submit_button("💾 Save Profile", use_container_width=True)
        if save_btn:
            c.company_name = company_name
            c.owner_name   = owner_name
            c.phone        = phone
            c.email        = email
            c.address      = address
            c.website      = website
            c.tagline      = tagline
            save_company(c)
            st.success("Company profile updated successfully!")
            st.rerun()

with tabs[1]:
    st.markdown("##### GST, Tax & Payment Details")
    with st.form("gst_bank_form"):
        col1, col2 = st.columns(2)
        with col1:
            gstin      = st.text_input("GSTIN Number", value=c.gstin)
            bank_name  = st.text_input("Bank Name", value=c.bank_name)
            account_no = st.text_input("Account Number", value=c.account_no)
            ifsc_code  = st.text_input("IFSC Code", value=c.ifsc_code)
        with col2:
            upi_id     = st.text_input("UPI ID / VPA", value=c.upi_id)
            terms      = st.text_area("Default Payment Terms", value=c.terms, height=130)

        save_gst = st.form_submit_button("💾 Save Tax & Bank Details", use_container_width=True)
        if save_gst:
            c.gstin      = gstin
            c.bank_name  = bank_name
            c.account_no = account_no
            c.ifsc_code  = ifsc_code
            c.upi_id     = upi_id
            c.terms      = terms
            save_company(c)
            st.success("Tax & Bank details saved!")
            st.rerun()

with tabs[2]:
    st.markdown("##### Messaging & Email Integrations")
    i1, i2 = st.columns(2)
    with i1:
        st.markdown("""
        <div style="background:#fff;border:1px solid rgba(160,135,110,0.2);border-radius:12px;padding:20px;">
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px;">
                <span style="font-size:24px;">💬</span>
                <div>
                    <div style="font-weight:700;color:#1C1714;">WhatsApp Business API</div>
                    <div style="font-size:12px;color:#5C5249;">Direct quote links generated for 1-click sharing</div>
                </div>
            </div>
            <span style="background:rgba(74,124,89,0.1);color:#4A7C59;padding:3px 10px;border-radius:12px;font-size:11px;font-weight:600;">Active</span>
        </div>
        """, unsafe_allow_html=True)
    with i2:
        st.markdown("""
        <div style="background:#fff;border:1px solid rgba(160,135,110,0.2);border-radius:12px;padding:20px;">
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px;">
                <span style="font-size:24px;">📧</span>
                <div>
                    <div style="font-weight:700;color:#1C1714;">Email (Mailto Protocol)</div>
                    <div style="font-size:12px;color:#5C5249;">Pre-fills client emails with formatted proposals</div>
                </div>
            </div>
            <span style="background:rgba(74,124,89,0.1);color:#4A7C59;padding:3px 10px;border-radius:12px;font-size:11px;font-weight:600;">Active</span>
        </div>
        """, unsafe_allow_html=True)

with tabs[3]:
    st.markdown("##### Current Subscription")
    st.info("🚀 **Pro License Active** – Unlimited Projects & Quote Generation")
