"""New Project Wizard — 3-step: Details → Rooms (with Floor Plan AI) → Estimate & Save"""
import streamlit as st
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lib.database import init_db, save_project
from lib.models import (
    Project, Room, format_currency,
    get_room_default_items, RATE_MULTIPLIERS
)
from lib.theme import inject_css
from lib.estimator import get_estimator
import pandas as pd

st.set_page_config(page_title="New Project – EstimateAI", page_icon="➕", layout="wide")
inject_css()
init_db()

st.markdown("### ➕ New Project")
st.caption("Create a new interior estimation project")

tab1, tab2, tab3 = st.tabs(["1️⃣  Project Details", "2️⃣  Room Setup", "3️⃣  AI Estimate & Save"])

DEFAULT_ROOMS = [
    {"Name": "Living Room",    "Type": "living",   "Area (sqft)": 450, "Floor": 1},
    {"Name": "Master Bedroom", "Type": "bedroom",  "Area (sqft)": 380, "Floor": 1},
    {"Name": "Bedroom 2",      "Type": "bedroom",  "Area (sqft)": 260, "Floor": 1},
    {"Name": "Kitchen",        "Type": "kitchen",  "Area (sqft)": 220, "Floor": 1},
    {"Name": "Bathroom 1",     "Type": "bathroom", "Area (sqft)": 90,  "Floor": 1},
    {"Name": "Bathroom 2",     "Type": "bathroom", "Area (sqft)": 80,  "Floor": 1},
    {"Name": "Balcony",        "Type": "balcony",  "Area (sqft)": 120, "Floor": 1},
]

ROOM_TYPES = ["living", "bedroom", "kitchen", "bathroom", "balcony", "dining", "other"]

# ── TAB 1: Project Details ──────────────────────────────────────────────────
with tab1:
    st.markdown("#### Client & Project Information")
    c1, c2 = st.columns(2)
    with c1:
        st.session_state["np_name"]    = st.text_input("Project Name *", value=st.session_state.get("np_name", ""), placeholder="e.g. Sharma Residence 2BHK")
        st.session_state["np_phone"]   = st.text_input("Client Phone",   value=st.session_state.get("np_phone", ""), placeholder="+91 98765 00000")
        st.session_state["np_address"] = st.text_input("Property Address", value=st.session_state.get("np_address", ""), placeholder="Flat no, Society, City")
    with c2:
        st.session_state["np_client"]  = st.text_input("Client Name *",  value=st.session_state.get("np_client", ""), placeholder="e.g. Rajesh Sharma")
        st.session_state["np_email"]   = st.text_input("Client Email",   value=st.session_state.get("np_email", ""), placeholder="client@email.com")
        st.session_state["np_notes"]   = st.text_input("Notes",          value=st.session_state.get("np_notes", ""), placeholder="Special requirements...")

    st.markdown("#### Budget Tier")
    budget_options = {
        "Economy 🟢":  ("economy",  "₹800–1,200 per sqft · Basic materials, functional design"),
        "Standard 🟠": ("standard", "₹1,200–2,000 per sqft · Quality materials, balanced aesthetics"),
        "Premium 🟡":  ("premium",  "₹2,000–4,000 per sqft · Luxury finishes, premium brands"),
    }
    budget_label = st.radio(
        "Select Budget Tier", list(budget_options.keys()),
        index=list(budget_options.keys()).index(
            next((k for k, v in budget_options.items()
                  if v[0] == st.session_state.get("np_budget", "standard")), "Standard 🟠"))
    )
    st.session_state["np_budget"] = budget_options[budget_label][0]
    st.caption(budget_options[budget_label][1])

    if st.button("Continue to Room Setup →", use_container_width=True, type="primary"):
        if not st.session_state.get("np_name") or not st.session_state.get("np_client"):
            st.error("Project Name and Client Name are required.")
        else:
            st.success("✅ Details saved! Go to Tab 2 → Room Setup")


# ── TAB 2: Room Setup (with AI Floor Plan Analysis) ─────────────────────────
with tab2:

    # ── 2a: Floor Plan Upload ──────────────────────────────────────────────
    st.markdown("#### 🏗️ Floor Plan AI Analysis")
    st.caption("Upload a floor plan image to auto-detect rooms, or skip and configure manually below.")

    with st.expander("📤 Upload Floor Plan Image", expanded=True):
        fp_col1, fp_col2 = st.columns([2, 1])

        with fp_col1:
            uploaded_file = st.file_uploader(
                "Choose floor plan image",
                type=["jpg", "jpeg", "png", "bmp", "webp"],
                help="Upload a floor plan image (JPG, PNG, BMP). Best results with black-and-white architectural drawings.",
            )

        with fp_col2:
            st.markdown("**Scale Reference**")
            total_sqft_input = st.number_input(
                "Total flat area (sqft)",
                min_value=200, max_value=10000,
                value=st.session_state.get("np_total_sqft_input", 1200),
                step=50,
                help="Enter the actual total carpet area of this floor plan. This scales the detected rooms correctly.",
            )
            st.session_state["np_total_sqft_input"] = total_sqft_input

            floor_num_input = st.number_input(
                "Floor number",
                min_value=1, max_value=50,
                value=st.session_state.get("np_floor_num", 1),
            )
            st.session_state["np_floor_num"] = floor_num_input

        if uploaded_file is not None:
            img_bytes = uploaded_file.getvalue()

            # Show uploaded image
            st.image(img_bytes, caption="📸 Uploaded Floor Plan", use_container_width=True)

            if st.button("🤖 Analyze Floor Plan with AI", type="primary", use_container_width=True):
                with st.spinner("🔍 Analyzing floor plan... detecting rooms via computer vision..."):
                    try:
                        from lib.floor_plan_analyzer import analyze_floor_plan
                        result = analyze_floor_plan(
                            image_bytes=img_bytes,
                            total_sqft=float(total_sqft_input),
                            floor_number=int(floor_num_input),
                        )
                        st.session_state["fp_result"] = result
                        st.session_state["np_rooms_df"] = pd.DataFrame(result.rooms)
                        st.session_state["fp_analyzed"] = True

                    except Exception as e:
                        st.error(f"⚠️ Analysis error: {e}")
                        st.info("Using default room layout. You can edit the rooms below.")
                        if "np_rooms_df" not in st.session_state:
                            st.session_state["np_rooms_df"] = pd.DataFrame(DEFAULT_ROOMS)

            # Show analysis results if available
            if st.session_state.get("fp_analyzed") and "fp_result" in st.session_state:
                result = st.session_state["fp_result"]

                # Confidence badge
                conf_pct = int(result.confidence * 100)
                conf_color = "#27ae60" if conf_pct >= 60 else "#e67e22" if conf_pct >= 30 else "#e74c3c"
                conf_label = "High" if conf_pct >= 60 else "Medium" if conf_pct >= 30 else "Low"

                st.markdown(f"""
                <div style="display:flex;gap:16px;align-items:center;
                            background:rgba(39,174,96,0.08);border:1px solid rgba(39,174,96,0.2);
                            border-radius:12px;padding:12px 18px;margin:12px 0;">
                    <span style="font-size:28px;">🤖</span>
                    <div>
                        <span style="font-weight:700;font-size:15px;color:#1a1a1a;">
                            Floor Plan Analysis Complete
                        </span><br>
                        <span style="font-size:13px;color:#555;">
                            Detected <b>{result.detected_count} regions</b> →
                            Classified <b>{len(result.rooms)} rooms</b> ·
                            Confidence:
                            <span style="color:{conf_color};font-weight:700;">{conf_label} ({conf_pct}%)</span>
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Show annotated image if available
                if result.annotated_image:
                    st.image(result.annotated_image,
                             caption="🎨 Detected Rooms (numbered by size)",
                             use_container_width=True)

                if conf_pct < 40:
                    st.warning(
                        "⚠️ Low confidence detection. The floor plan may be complex or low-contrast. "
                        "Review and edit the room table below for accuracy."
                    )
                else:
                    st.success(
                        f"✅ {len(result.rooms)} rooms detected and pre-filled in the table below. "
                        "Review and adjust areas as needed."
                    )

    # ── 2b: Editable Room Table ────────────────────────────────────────────
    st.markdown("#### ✏️ Room Configuration")
    st.caption("Rooms auto-detected from floor plan above, or edit/add manually.")

    if "np_rooms_df" not in st.session_state:
        st.session_state["np_rooms_df"] = pd.DataFrame(DEFAULT_ROOMS)

    edited = st.data_editor(
        st.session_state["np_rooms_df"],
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Name":        st.column_config.TextColumn("Room Name",   width="medium"),
            "Type":        st.column_config.SelectboxColumn("Room Type", options=ROOM_TYPES),
            "Area (sqft)": st.column_config.NumberColumn("Area (sqft)", min_value=10, max_value=5000),
            "Floor":       st.column_config.NumberColumn("Floor",      min_value=1,  max_value=20),
        },
        key="room_editor"
    )
    st.session_state["np_rooms_df"] = edited

    # Reset button
    r1, r2 = st.columns([3, 1])
    with r2:
        if st.button("🔄 Reset to Default", help="Reset room table to default 2BHK layout"):
            st.session_state["np_rooms_df"] = pd.DataFrame(DEFAULT_ROOMS)
            st.session_state.pop("fp_result", None)
            st.session_state.pop("fp_analyzed", None)
            st.rerun()

    total_area = edited["Area (sqft)"].sum()
    st.markdown(f"""
    <div style="background:rgba(193,127,80,0.08);border:1px solid rgba(193,127,80,0.2);
                border-radius:10px;padding:12px 18px;margin-top:8px;">
        <span style="font-size:13px;color:#C17F50;font-weight:700;">
            Total Area: {total_area:,.0f} sqft · {len(edited)} rooms configured
        </span>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Generate AI Estimate →", use_container_width=True, type="primary"):
        st.session_state["np_total_area"] = float(total_area)
        st.success("✅ Rooms configured! Go to Tab 3 → AI Estimate & Save")


# ── TAB 3: AI Estimate & Save ───────────────────────────────────────────────
with tab3:
    st.markdown("#### 🤖 AI Cost Prediction")

    rooms_df   = st.session_state.get("np_rooms_df", pd.DataFrame(DEFAULT_ROOMS))
    total_area = float(rooms_df["Area (sqft)"].sum()) if not rooms_df.empty else 1200.0
    num_rooms  = len(rooms_df)
    budget     = st.session_state.get("np_budget", "standard")

    est = get_estimator()
    comparison = est.budget_comparison(total_area, num_rooms)

    st.markdown("**Budget Comparison (AI Prediction)**")
    m1, m2, m3 = st.columns(3)
    tier_data = list(comparison.items())
    TIER_LABELS = {"economy": "Economy 🟢", "standard": "Standard 🟠", "premium": "Premium 🟡"}
    for col, (tier, vals) in zip([m1, m2, m3], tier_data):
        with col:
            col.metric(
                TIER_LABELS[tier],
                format_currency(vals["predicted"]),
                f"Range: {format_currency(vals['lower'])} – {format_currency(vals['upper'])}"
            )

    pred, lo, hi = est.predict(total_area, budget, num_rooms)
    st.info(
        f"🤖 AI predicts your **{budget.title()}** project (~{total_area:,.0f} sqft, "
        f"{num_rooms} rooms) will cost approximately **{format_currency(pred)}** "
        f"(range: {format_currency(lo)} – {format_currency(hi)})"
    )

    st.divider()
    st.markdown("**Room-by-Room Estimate Preview**")

    preview_rows = []
    for _, row in rooms_df.iterrows():
        room  = Room.create(str(row["Name"]), str(row["Type"]), float(row["Area (sqft)"]), int(row["Floor"]))
        items = get_room_default_items(room, budget)
        room_total = sum(i.total for i in items)
        preview_rows.append({
            "Room":           row["Name"],
            "Type":           row["Type"].title(),
            "Area":           f"{row['Area (sqft)']:,.0f} sqft",
            "Items":          len(items),
            "Estimated Cost": f"₹{room_total:,.0f}",
        })

    st.dataframe(pd.DataFrame(preview_rows), hide_index=True, use_container_width=True)
    grand = sum(float(r["Estimated Cost"].replace("₹", "").replace(",", "")) for r in preview_rows)
    st.markdown(f"""
    <div style="text-align:right;padding:12px 18px;background:rgba(184,137,43,0.08);
                border-radius:10px;border:1px solid rgba(184,137,43,0.2);margin-top:8px;">
        <span style="font-size:18px;font-weight:800;color:#B8892B;">Grand Total: ₹{grand:,.0f}</span>
        <span style="font-size:12px;color:#9A8E85;margin-left:12px;">+ 18% GST = ₹{grand*1.18:,.0f}</span>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    if st.button("💾 Save Project", use_container_width=True, type="primary"):
        name   = st.session_state.get("np_name", "")
        client = st.session_state.get("np_client", "")
        if not name or not client:
            st.error("Please fill Project Name and Client Name in Tab 1 first.")
        else:
            project = Project.create(
                name=name, client_name=client,
                client_phone=st.session_state.get("np_phone", ""),
                client_email=st.session_state.get("np_email", ""),
                address=st.session_state.get("np_address", ""),
                budget=budget,
                notes=st.session_state.get("np_notes", ""),
            )
            for _, row in rooms_df.iterrows():
                room = Room.create(
                    str(row["Name"]), str(row["Type"]),
                    float(row["Area (sqft)"]), int(row["Floor"])
                )
                room.estimate_items = get_room_default_items(room, budget)
                project.rooms.append(room)

            project.total_area = total_area
            save_project(project)

            st.success(f"✅ Project '{name}' saved! ID: {project.id}")
            st.balloons()
            # Clear session
            for key in ["np_name", "np_client", "np_phone", "np_email", "np_address",
                        "np_notes", "np_rooms_df", "np_budget", "fp_result", "fp_analyzed",
                        "np_total_sqft_input"]:
                st.session_state.pop(key, None)
