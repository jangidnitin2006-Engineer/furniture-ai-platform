"""
Shared CSS theme for all pages.
"""

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&display=swap');

/* ── Base ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif !important;
    background-color: #FAF8F4 !important;
    color: #1C1714 !important;
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.stDeployButton { display: none; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background-color: #F0EBE3 !important;
    border-right: 1px solid rgba(160,135,110,0.18) !important;
}
[data-testid="stSidebar"] .stMarkdown p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #5C5249 !important;
}

/* ── Buttons ── */
.stButton > button {
    background-color: #C17F50 !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 3px rgba(193,127,80,0.3) !important;
    transition: all 0.15s ease !important;
}
.stButton > button:hover {
    background-color: #A5683A !important;
    box-shadow: 0 2px 8px rgba(193,127,80,0.4) !important;
}

/* ── Download button ── */
.stDownloadButton > button {
    background-color: #B8892B !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}

/* ── Text inputs ── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div > div,
.stNumberInput > div > div > input {
    background-color: #FFFFFF !important;
    border: 1px solid rgba(160,135,110,0.28) !important;
    border-radius: 8px !important;
    color: #1C1714 !important;
    font-family: 'DM Sans', sans-serif !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #C17F50 !important;
    box-shadow: 0 0 0 3px rgba(193,127,80,0.12) !important;
}

/* ── Metric ── */
[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border-radius: 12px !important;
    padding: 16px 20px !important;
    box-shadow: 0 1px 4px rgba(120,95,70,0.08), 0 0 0 1px rgba(160,135,110,0.1) !important;
}
[data-testid="stMetricValue"] {
    color: #1C1714 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 700 !important;
}
[data-testid="stMetricLabel"] {
    color: #9A8E85 !important;
    font-size: 12px !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background-color: #F0EBE3 !important;
    border-radius: 8px !important;
    padding: 3px !important;
    gap: 2px !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 6px !important;
    color: #9A8E85 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
}
.stTabs [aria-selected="true"] {
    background-color: #FFFFFF !important;
    color: #1C1714 !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 2px rgba(120,95,70,0.08) !important;
}

/* ── Dataframe / table ── */
[data-testid="stDataFrame"] {
    border-radius: 10px !important;
    overflow: hidden !important;
    border: 1px solid rgba(160,135,110,0.18) !important;
}

/* ── Expander ── */
.streamlit-expanderHeader {
    background: #FFFFFF !important;
    border: 1px solid rgba(160,135,110,0.18) !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    color: #1C1714 !important;
}

/* ── Selectbox ── */
.stSelectbox label, .stTextInput label, .stNumberInput label, .stTextArea label {
    color: #9A8E85 !important;
    font-size: 11px !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

/* ── Success / Info / Warning ── */
.stSuccess { background: rgba(74,124,89,0.08) !important; border-left: 3px solid #4A7C59 !important; }
.stInfo    { background: rgba(74,111,165,0.08) !important; border-left: 3px solid #4A6FA5 !important; }
.stWarning { background: rgba(193,127,80,0.08) !important; border-left: 3px solid #C17F50 !important; }
.stError   { background: rgba(192,57,43,0.08) !important;  border-left: 3px solid #C0392B !important; }

/* ── Card helper ── */
.est-card {
    background: #FFFFFF;
    border: 1px solid rgba(160,135,110,0.18);
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 12px;
    box-shadow: 0 1px 4px rgba(120,95,70,0.07);
}
.est-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
}
.badge-draft    { background: rgba(154,142,133,0.12); color: #7A6F68; }
.badge-analyzed { background: rgba(74,111,165,0.1);   color: #4A6FA5; }
.badge-quoted   { background: rgba(124,111,160,0.1);  color: #7C6FA0; }
.badge-approved { background: rgba(74,124,89,0.1);    color: #4A7C59; }
.badge-completed{ background: rgba(184,137,43,0.1);   color: #B8892B; }

/* ── Progress bar ── */
.stProgress > div > div > div {
    background-color: #C17F50 !important;
}

/* ── Radio ── */
.stRadio > label { color: #5C5249 !important; }

/* ── Slider ── */
.stSlider [data-baseweb="slider"] [data-testid*="thumb"] {
    background: #C17F50 !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #F5F1EB; }
::-webkit-scrollbar-thumb { background: rgba(160,135,110,0.35); border-radius: 3px; }
</style>
"""


def inject_css():
    import streamlit as st
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def card(content_html: str) -> str:
    return f'<div class="est-card">{content_html}</div>'


def badge(status: str) -> str:
    cls = f"badge-{status.lower()}"
    label_map = {
        "draft": "Draft", "analyzed": "Analyzed",
        "quoted": "Quoted", "approved": "Approved", "completed": "Done",
        "pending": "Pending", "accepted": "Accepted", "rejected": "Rejected",
    }
    label = label_map.get(status.lower(), status)
    return f'<span class="est-badge {cls}">{label}</span>'
