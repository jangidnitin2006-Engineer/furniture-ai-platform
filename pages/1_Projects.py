"""Projects List Page"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lib.database import init_db, get_all_projects, delete_project, get_company, save_quote
from lib.models import format_currency, format_date, Quote
from lib.theme import inject_css

st.set_page_config(page_title="Projects – EstimateAI", page_icon="📁", layout="wide")
inject_css()
init_db()

st.markdown("### 📁 Projects")
st.caption("View and manage all interior estimation projects")

projects = get_all_projects()
company  = get_company()

STATUS_COLORS = {
    "draft":    ("#9A8E85", "rgba(154,142,133,0.1)"),
    "analyzed": ("#4A6FA5", "rgba(74,111,165,0.1)"),
    "quoted":   ("#7C6FA0", "rgba(124,111,160,0.1)"),
    "approved": ("#4A7C59", "rgba(74,124,89,0.1)"),
    "completed":("#B8892B", "rgba(184,137,43,0.1)"),
}

# ── Filters ──
col1, col2, col3 = st.columns([2, 3, 1])
with col1:
    status_filter = st.selectbox("Status", ["All", "Draft", "Analyzed", "Quoted", "Approved", "Completed"])
with col2:
    search = st.text_input("Search", placeholder="Project name or client...")
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("➕ New Project", use_container_width=True):
        st.switch_page("pages/2_New_Project.py")

# Filter projects
filtered = projects
if status_filter != "All":
    filtered = [p for p in filtered if p.status == status_filter.lower()]
if search:
    s = search.lower()
    filtered = [p for p in filtered if s in p.name.lower() or s in p.client_name.lower()]

st.markdown(f"**{len(filtered)}** project(s)")
st.divider()

if not filtered:
    st.info("No projects found. Create your first project!")
    st.stop()

# ── Project grid ──
cols = st.columns(2)
for i, p in enumerate(filtered):
    sc, sbg = STATUS_COLORS.get(p.status, ("#9A8E85", "rgba(154,142,133,0.1)"))
    budget_color = {"economy": "#4A7C59", "standard": "#C17F50", "premium": "#B8892B"}.get(p.budget, "#9A8E85")

    with cols[i % 2]:
        st.markdown(f"""
        <div style="background:#fff;border:1px solid rgba(160,135,110,0.2);border-radius:14px;
                    padding:20px 22px;margin-bottom:14px;box-shadow:0 1px 4px rgba(120,95,70,0.07);">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px;">
                <div>
                    <div style="font-size:16px;font-weight:700;color:#1C1714;letter-spacing:-0.02em;margin-bottom:4px;">{p.name}</div>
                    <div style="font-size:12px;color:#9A8E85;">📞 {p.client_name} · {p.client_phone}</div>
                    <div style="font-size:12px;color:#9A8E85;margin-top:2px;">📍 {p.address or '—'}</div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:20px;font-weight:800;color:#B8892B;">{format_currency(p.total_cost)}</div>
                    <div style="font-size:11px;color:#9A8E85;">{p.total_area:,.0f} sqft</div>
                </div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                <span style="background:{sbg};color:{sc};padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;">{p.status.title()}</span>
                <span style="background:rgba({','.join(str(int(budget_color.lstrip('#')[i:i+2],16)) for i in (0,2,4))},0.1);color:{budget_color};padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;">{p.budget.title()}</span>
                <span style="font-size:11px;color:#C4B9B0;margin-left:auto;">{format_date(p.updated_at)}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        b1, b2, b3 = st.columns([2, 2, 1])
        with b1:
            if st.button(f"🔍 View Details", key=f"view_{p.id}", use_container_width=True):
                st.session_state["selected_project_id"] = p.id
                st.switch_page("pages/3_Project_Detail.py")
        with b2:
            if st.button(f"📤 Generate Quote", key=f"quote_{p.id}", use_container_width=True):
                q = Quote.create(p)
                save_quote(q)
                st.success(f"Quote {q.id} created!")
        with b3:
            if st.button("🗑", key=f"del_{p.id}", use_container_width=True):
                delete_project(p.id)
                st.rerun()
