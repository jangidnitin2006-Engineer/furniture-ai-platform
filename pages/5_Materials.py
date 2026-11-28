"""Material Rates Database Page"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lib.models import MATERIAL_RATES, format_currency
from lib.theme import inject_css
from lib.estimator import get_estimator
import pandas as pd

st.set_page_config(page_title="Materials – EstimateAI", page_icon="🧱", layout="wide")
inject_css()

st.markdown("### 🧱 Material Rate Database")
st.caption("Interior material rates across Economy · Standard · Premium tiers")

# ── Rate Calculator Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 💹 Rate Calculator")
    st.caption("AI-powered cost prediction")
    area   = st.number_input("Area (sqft)", 50, 10000, 1200, 50)
    rooms  = st.number_input("No. of Rooms", 1, 20, 4)
    floors = st.number_input("No. of Floors", 1, 10, 1)

    if st.button("Calculate", use_container_width=True):
        est = get_estimator()
        comparison = est.budget_comparison(area, rooms)
        st.divider()
        tier_colors = {"economy": "#4A7C59", "standard": "#C17F50", "premium": "#B8892B"}
        for tier, vals in comparison.items():
            c = tier_colors[tier]
            st.markdown(f"""
            <div style="margin:8px 0;padding:12px 14px;background:#fff;border-radius:8px;
                        border-left:3px solid {c};box-shadow:0 1px 3px rgba(120,95,70,0.07);">
                <div style="font-size:10px;color:#9A8E85;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;">{tier.title()}</div>
                <div style="font-size:18px;font-weight:800;color:{c};">{format_currency(vals['predicted'])}</div>
                <div style="font-size:10px;color:#9A8E85;">{format_currency(vals['lower'])} – {format_currency(vals['upper'])}</div>
            </div>
            """, unsafe_allow_html=True)

# ── Category Tabs ─────────────────────────────────────────────────────────────
categories = list(MATERIAL_RATES.keys())
tabs = st.tabs(categories)

for tab, category in zip(tabs, categories):
    with tab:
        items = MATERIAL_RATES[category]
        rows = [{"Item": name, "Economy (₹)": r["economy"],
                 "Standard (₹)": r["standard"], "Premium (₹)": r["premium"]}
                for name, r in items.items()]
        df = pd.DataFrame(rows)

        st.dataframe(
            df, hide_index=True, use_container_width=True,
            column_config={
                "Item":          st.column_config.TextColumn("Item", width="large"),
                "Economy (₹)":  st.column_config.NumberColumn("Economy (₹)",  format="₹%d"),
                "Standard (₹)": st.column_config.NumberColumn("Standard (₹)", format="₹%d"),
                "Premium (₹)":  st.column_config.NumberColumn("Premium (₹)",  format="₹%d"),
            }
        )
        st.markdown("""
        <div style="display:flex;gap:20px;margin-top:8px;">
            <span style="font-size:11px;color:#4A7C59;">● Economy</span>
            <span style="font-size:11px;color:#C17F50;">● Standard</span>
            <span style="font-size:11px;color:#B8892B;">● Premium</span>
        </div>
        """, unsafe_allow_html=True)

        with st.expander(f"✏️ Edit {category} Rates"):
            for item_name, rates in items.items():
                st.markdown(f"**{item_name}**")
                ec1, ec2, ec3 = st.columns(3)
                r_eco  = ec1.number_input("Economy",  value=rates["economy"],  key=f"{category}_{item_name}_eco",  min_value=0)
                r_std  = ec2.number_input("Standard", value=rates["standard"], key=f"{category}_{item_name}_std",  min_value=0)
                r_prem = ec3.number_input("Premium",  value=rates["premium"],  key=f"{category}_{item_name}_prem", min_value=0)
                MATERIAL_RATES[category][item_name] = {"economy": r_eco, "standard": r_std, "premium": r_prem}
            st.success("Rates updated for this session!")
