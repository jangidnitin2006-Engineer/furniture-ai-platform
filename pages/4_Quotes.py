"""Quotes Management Page"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lib.database import (
    init_db, get_all_quotes, get_project, get_company,
    update_quote_status, delete_quote
)
from lib.models import format_currency, format_date, Quote
from lib.theme import inject_css
from lib.pdf_gen import generate_quote_pdf, get_whatsapp_url, get_mailto_url

st.set_page_config(page_title="Quotes – EstimateAI", page_icon="📋", layout="wide")
inject_css()
init_db()

st.markdown("### 📋 Quotations")
st.caption("Manage and track all client quotations")

quotes  = get_all_quotes()
company = get_company()

# ── Metrics ──────────────────────────────────────────────────────────────────
pending  = [q for q in quotes if q.status == "Pending"]
accepted = [q for q in quotes if q.status == "Accepted"]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Quotes",    len(quotes))
m2.metric("Total Value",     format_currency(sum(q.total_with_gst for q in quotes)))
m3.metric("Pending",         len(pending),  f"{format_currency(sum(q.total_with_gst for q in pending))}")
m4.metric("Accepted",        len(accepted), f"{format_currency(sum(q.total_with_gst for q in accepted))}")
st.divider()

if not quotes:
    st.info("No quotes yet. Go to a project and generate a quote.")
    st.stop()

# ── Filters ──────────────────────────────────────────────────────────────────
fc1, fc2 = st.columns([2, 3])
with fc1:
    status_filter = st.selectbox("Filter by Status", ["All", "Pending", "Accepted", "Rejected"])
with fc2:
    search = st.text_input("Search by client or project", placeholder="Type to search...")

filtered = quotes
if status_filter != "All":
    filtered = [q for q in filtered if q.status == status_filter]
if search:
    s = search.lower()
    filtered = [q for q in filtered if s in q.client_name.lower() or s in q.project_name.lower()]

st.markdown(f"**{len(filtered)}** quote(s) found")
st.divider()

STATUS_COLORS = {
    "Pending":  ("#4A6FA5", "rgba(74,111,165,0.1)"),
    "Accepted": ("#4A7C59", "rgba(74,124,89,0.1)"),
    "Rejected": ("#C0392B", "rgba(192,57,43,0.08)"),
}

# ── Quote cards ──────────────────────────────────────────────────────────────
for q in filtered:
    sc, sbg = STATUS_COLORS.get(q.status, ("#9A8E85", "rgba(154,142,133,0.1)"))
    st.markdown(f"""
    <div style="background:#fff;border:1px solid rgba(160,135,110,0.2);border-radius:12px;
                padding:18px 22px;margin-bottom:4px;box-shadow:0 1px 3px rgba(120,95,70,0.07);">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;">
            <div>
                <span style="font-size:13px;font-weight:700;color:#C17F50;font-family:monospace;">{q.id}</span>
                &nbsp;
                <span style="background:{sbg};color:{sc};padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;">{q.status}</span>
            </div>
            <div style="text-align:right;">
                <div style="font-size:20px;font-weight:800;color:#B8892B;">₹{q.total_with_gst:,.0f}</div>
                <div style="font-size:11px;color:#9A8E85;">incl. 18% GST</div>
            </div>
        </div>
        <div style="display:flex;gap:24px;flex-wrap:wrap;">
            <div><span style="font-size:10px;color:#9A8E85;text-transform:uppercase;letter-spacing:0.05em;">Project</span>
                 <div style="font-weight:600;color:#1C1714;font-size:13px;">{q.project_name}</div></div>
            <div><span style="font-size:10px;color:#9A8E85;text-transform:uppercase;letter-spacing:0.05em;">Client</span>
                 <div style="font-weight:600;color:#1C1714;font-size:13px;">{q.client_name} · {q.client_phone}</div></div>
            <div><span style="font-size:10px;color:#9A8E85;text-transform:uppercase;letter-spacing:0.05em;">Sent</span>
                 <div style="font-size:13px;color:#5C5249;">{format_date(q.date_sent)}</div></div>
            <div><span style="font-size:10px;color:#9A8E85;text-transform:uppercase;letter-spacing:0.05em;">Valid Until</span>
                 <div style="font-size:13px;color:#5C5249;">{format_date(q.valid_until)}</div></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Action buttons
    project = get_project(q.project_id)
    b1, b2, b3, b4, b5, b6 = st.columns([2, 2, 2, 1.5, 1.5, 1])
    with b1:
        if project:
            pdf_bytes = generate_quote_pdf(project, q, company)
            st.download_button("📄 PDF", pdf_bytes, file_name=f"{q.id}.pdf",
                               mime="application/pdf", key=f"pdf_{q.id}", use_container_width=True)
    with b2:
        if project:
            st.link_button("💬 WhatsApp", get_whatsapp_url(project, q, company), use_container_width=True)
    with b3:
        if project:
            st.link_button("📧 Email", get_mailto_url(project, q, company), use_container_width=True)
    with b4:
        if q.status == "Pending" and st.button("✓ Accept", key=f"acc_{q.id}", use_container_width=True):
            update_quote_status(q.id, "Accepted")
            st.rerun()
    with b5:
        if q.status == "Pending" and st.button("✗ Reject", key=f"rej_{q.id}", use_container_width=True):
            update_quote_status(q.id, "Rejected")
            st.rerun()
    with b6:
        if st.button("🗑", key=f"del_{q.id}", use_container_width=True):
            delete_quote(q.id)
            st.rerun()

    st.markdown("<div style='margin-bottom:8px;'></div>", unsafe_allow_html=True)
