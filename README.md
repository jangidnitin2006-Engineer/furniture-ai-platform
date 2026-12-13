# EstimateAI — Python Edition 🏺
### AI-Powered Interior & Turnkey Project Estimation

Built with **Python + Streamlit + scikit-learn + SQLite + ReportLab**

---

## 🚀 Quick Start

### Step 1 — Install Python (if not installed)
Download from: https://www.python.org/downloads/  
Make sure to check ✅ "Add to PATH" during installation.

### Step 2 — Install dependencies
Open terminal in this folder and run:
```bash
pip install -r requirements.txt
```

### Step 3 — Run the app
```bash
streamlit run app.py
```

Opens at: **http://localhost:8501**

---

## 📁 Project Structure

```
interior-estimation-python/
├── app.py                          ← Main Dashboard (entry point)
├── pages/
│   ├── 1_📁_Projects.py           ← Projects list & management
│   ├── 2_➕_New_Project.py        ← Create project + AI analysis
│   ├── 3_🔍_Project_Detail.py     ← View project, generate quote, export PDF
│   ├── 4_📋_Quotes.py             ← Quotes management
│   ├── 5_🧱_Materials.py          ← Material rates database
│   └── 6_⚙️_Settings.py           ← Company settings
├── lib/
│   ├── models.py                   ← Data models + cost helpers
│   ├── database.py                 ← SQLite database layer
│   ├── estimator.py                ← AI/ML cost estimator (scikit-learn)
│   ├── pdf_gen.py                  ← PDF export (ReportLab)
│   └── theme.py                    ← Warm cream CSS theme
├── requirements.txt
├── estimateai.db                   ← Auto-created SQLite database
└── README.md
```

---

## 🤖 AI/ML Features

### scikit-learn Cost Estimator
- **Model**: Linear Regression (trained on realistic Indian interior market data)
- **Input**: Total area (sqft), budget tier, number of rooms, floors
- **Output**: Predicted cost + confidence range (±15%)
- **Usage**: Shown in New Project → AI Estimate tab

### Rule-Based Estimation Engine
- Per-room item generation based on room type + budget tier
- Material rates database for 7 categories × 3 budget tiers
- Automatic GST calculation (18%)

---

## 🏺 Tech Stack

| Layer | Technology |
|-------|-----------|
| UI Framework | Streamlit |
| Language | Python 3.9+ |
| Database | SQLite (built-in, no setup) |
| AI/ML | scikit-learn, NumPy |
| PDF Export | ReportLab |
| Styling | Custom CSS (warm cream theme) |

---

## 💡 Features

- ✅ **CRUD Projects** — Create, view, edit, delete
- ✅ **AI Cost Estimation** — ML-powered budget prediction
- ✅ **Room-by-Room Breakdown** — Itemized estimates with 7 categories
- ✅ **PDF Quote Export** — Professional PDF with ReportLab
- ✅ **WhatsApp Integration** — One-click wa.me quote message
- ✅ **Email Integration** — Pre-filled mailto: quote
- ✅ **Material Rate Database** — Edit 7 categories × 3 tiers
- ✅ **Company Settings** — Logo, GSTIN, contact info
- ✅ **Data Persistence** — SQLite database (survives restarts)
- ✅ **Warm Interior Theme** — Cream, terracotta, sage, gold palette

---

## 📞 Contact
NP Interiors — Nitin Jangid
