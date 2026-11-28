"""Project Detail Page — Overview, Rooms, Materials, Quote"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lib.database import (
    init_db, get_all_projects, get_project, update_project_status,
    save_quote, get_quotes_for_project, get_company
)
from lib.models import format_currency, format_date, Quote
from lib.theme import inject_css
from lib.pdf_gen import generate_quote_pdf, get_whatsapp_url, get_mailto_url
import pandas as pd

st.set_page_config(page_title="Project Detail – EstimateAI", page_icon="🔍", layout="wide")
inject_css()
init_db()

# ── Project Selector ─────────────────────────────────────────────────────────
all_projects = get_all_projects()
if not all_projects:
    st.info("No projects yet. Create one first!")
    st.stop()

options = {f"{p.name} — {p.client_name}": p.id for p in all_projects}

# Pre-select from session state if coming from Projects page
default_idx = 0
if "selected_project_id" in st.session_state:
    pid = st.session_state["selected_project_id"]
    ids = list(options.values())
    if pid in ids:
        default_idx = ids.index(pid)

selected_label = st.selectbox("Select Project", list(options.keys()), index=default_idx)
project = get_project(options[selected_label])
company = get_company()

if not project:
    st.error("Project not found.")
    st.stop()

# ── Project Header ──────────────────────────────────────────────────────────
STATUS_META = {
    "draft":    ("#9A8E85", "rgba(154,142,133,0.1)"),
    "analyzed": ("#4A6FA5", "rgba(74,111,165,0.1)"),
    "quoted":   ("#7C6FA0", "rgba(124,111,160,0.1)"),
    "approved": ("#4A7C59", "rgba(74,124,89,0.1)"),
    "completed":("#B8892B", "rgba(184,137,43,0.1)"),
}
sc, sbg = STATUS_META.get(project.status, ("#9A8E85", "rgba(154,142,133,0.1)"))

st.markdown(f"""
<div style="background:#fff;border:1px solid rgba(160,135,110,0.2);border-radius:14px;
            padding:22px 28px;margin-bottom:20px;box-shadow:0 1px 4px rgba(120,95,70,0.07);">
    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
        <div>
            <div style="font-size:22px;font-weight:800;color:#1C1714;letter-spacing:-0.03em;margin-bottom:6px;">
                {project.name}
                <span style="font-size:12px;font-weight:600;background:{sbg};color:{sc};
                             padding:3px 10px;border-radius:20px;margin-left:10px;">{project.status.title()}</span>
            </div>
            <div style="display:flex;gap:24px;flex-wrap:wrap;margin-top:6px;">
                <span style="font-size:13px;color:#5C5249;">👤 {project.client_name}</span>
                <span style="font-size:13px;color:#5C5249;">📞 {project.client_phone}</span>
                <span style="font-size:13px;color:#5C5249;">📧 {project.client_email}</span>
                <span style="font-size:13px;color:#5C5249;">📍 {project.address}</span>
            </div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:24px;font-weight:800;color:#B8892B;">{format_currency(project.total_cost)}</div>
            <div style="font-size:12px;color:#9A8E85;">{project.total_area:,.0f} sqft · {project.budget.title()}</div>
            <div style="font-size:11px;color:#C4B9B0;margin-top:3px;">Created {format_date(project.created_at)}</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "🏠 Room Breakdown", "🧱 Materials", "📄 Quote"])

# ── Overview ──────────────────────────────────────────────────────────────────
with tab1:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Area",    f"{project.total_area:,.0f} sqft")
    m2.metric("Total Cost",    format_currency(project.total_cost))
    m3.metric("Rooms",         len(project.rooms))
    m4.metric("Budget Tier",   project.budget.title())

    st.divider()
    st.markdown("**Update Project Status**")
    sc1, sc2 = st.columns([3, 1])
    with sc1:
        new_status = st.selectbox("Status", ["draft","analyzed","quoted","approved","completed"],
                                   index=["draft","analyzed","quoted","approved","completed"].index(project.status))
    with sc2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Update", use_container_width=True):
            update_project_status(project.id, new_status)
            st.success(f"Status updated to {new_status.title()}")
            st.rerun()

    st.divider()
    st.markdown("**Project Pipeline**")
    stages = ["draft","analyzed","quoted","approved","completed"]
    stage_idx = stages.index(project.status) if project.status in stages else 0
    prog_cols = st.columns(5)
    for i, (col, stage) in enumerate(zip(prog_cols, stages)):
        with col:
            done = i <= stage_idx
            color = "#C17F50" if done else "#F0EBE3"
            txt_color = "#fff" if done else "#C4B9B0"
            st.markdown(f"""
            <div style="text-align:center;padding:10px 4px;">
                <div style="width:36px;height:36px;border-radius:50%;background:{color};
                            margin:0 auto 6px;display:flex;align-items:center;justify-content:center;
                            font-weight:700;font-size:14px;color:{txt_color};">{i+1}</div>
                <div style="font-size:11px;color:{'#C17F50' if done else '#9A8E85'};font-weight:{'700' if i==stage_idx else '400'};">
                    {stage.title()}
                </div>
            </div>
            """, unsafe_allow_html=True)

    if project.notes:
        st.divider()
        st.markdown(f"**Notes:** {project.notes}")

# ── Room Breakdown ────────────────────────────────────────────────────────────
with tab2:
    if not project.rooms:
        st.info("No rooms found for this project.")
    else:
        grand_total = 0
        for room in project.rooms:
            with st.expander(f"🏠 {room.name} — {room.area_sqft:,.0f} sqft · {room.room_type.title()} · Total: {format_currency(room.total)}"):
                if room.estimate_items:
                    items_data = [{
                        "Category": i.category, "Item": i.item_name,
                        "Qty": f"{i.qty:,.0f}", "Unit": i.unit,
                        "Rate (₹)": f"₹{i.unit_price:,.0f}", "Total (₹)": f"₹{i.total:,.0f}"
                    } for i in room.estimate_items]
                    st.dataframe(pd.DataFrame(items_data), hide_index=True, use_container_width=True)
                    st.markdown(f"**Room Subtotal: {format_currency(room.total)}**")
                else:
                    st.caption("No estimate items.")
            grand_total += room.total

        st.markdown(f"""
        <div style="text-align:right;padding:14px 20px;background:rgba(184,137,43,0.08);
                    border-radius:10px;border:1px solid rgba(184,137,43,0.2);margin-top:12px;">
            <span style="font-size:20px;font-weight:800;color:#B8892B;">Grand Total: ₹{grand_total:,.0f}</span>
            <span style="font-size:13px;color:#9A8E85;margin-left:16px;">+ GST 18% = ₹{grand_total*1.18:,.0f}</span>
        </div>
        """, unsafe_allow_html=True)

# ── Materials Summary ──────────────────────────────────────────────────────────
with tab3:
    cat_totals: dict = {}
    for room in project.rooms:
        for item in room.estimate_items:
            if item.category not in cat_totals:
                cat_totals[item.category] = {"Total Cost": 0, "Items": 0}
            cat_totals[item.category]["Total Cost"] += item.total
            cat_totals[item.category]["Items"] += 1

    if cat_totals:
        grand = sum(v["Total Cost"] for v in cat_totals.values())
        rows = [{"Category": cat, "Items": v["Items"],
                 "Total Cost": f"₹{v['Total Cost']:,.0f}",
                 "% of Budget": f"{v['Total Cost']/grand*100:.1f}%"}
                for cat, v in sorted(cat_totals.items(), key=lambda x: -x[1]["Total Cost"])]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    else:
        st.info("No materials data available.")

# ── Quote ──────────────────────────────────────────────────────────────────────
with tab4:
    existing_quotes = get_quotes_for_project(project.id)

    if not existing_quotes:
        st.markdown("No quote generated yet.")
        if st.button("📋 Generate Quote", use_container_width=True, type="primary"):
            q = Quote.create(project)
            save_quote(q)
            st.success(f"Quote {q.id} created!")
            st.rerun()
    else:
        q = existing_quotes[0]  # latest

        st.markdown(f"""
        <div style="background:rgba(193,127,80,0.07);border:1px solid rgba(193,127,80,0.2);
                    border-radius:12px;padding:20px 24px;margin-bottom:20px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                    <div style="font-size:16px;font-weight:700;color:#C17F50;font-family:monospace;">{q.id}</div>
                    <div style="font-size:12px;color:#9A8E85;margin-top:4px;">
                        Sent: {format_date(q.date_sent)} · Valid Until: {format_date(q.valid_until)}
                    </div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:22px;font-weight:800;color:#B8892B;">₹{q.total_with_gst:,.0f}</div>
                    <div style="font-size:11px;color:#9A8E85;">incl. 18% GST</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Payment schedule
        pa, pb, pc = st.columns(3)
        pa.metric("Advance (40%)",    f"₹{q.total_with_gst * 0.4:,.0f}", "Before work begins")
        pb.metric("Progress (40%)",   f"₹{q.total_with_gst * 0.4:,.0f}", "During execution")
        pc.metric("Completion (20%)", f"₹{q.total_with_gst * 0.2:,.0f}", "On handover")

        st.divider()
        # Action buttons
        b1, b2, b3, b4 = st.columns(4)
        with b1:
            pdf_bytes = generate_quote_pdf(project, q, company)
            st.download_button("📄 Download PDF", pdf_bytes,
                               file_name=f"{q.id}.pdf", mime="application/pdf",
                               use_container_width=True)
        with b2:
            st.link_button("💬 WhatsApp", get_whatsapp_url(project, q, company), use_container_width=True)
        with b3:
            st.link_button("📧 Email", get_mailto_url(project, q, company), use_container_width=True)
        with b4:
            if st.button("🔄 New Quote", use_container_width=True):
                nq = Quote.create(project)
                save_quote(nq)
                st.success(f"New quote {nq.id} created!")
                st.rerun()
