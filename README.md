# EstimateAI — AI-Powered Interior Estimation Platform 🏺

EstimateAI is a web application that helps interior designers and turnkey contractors **estimate project cost, plan materials, and manage clients, projects and quotations** in one place. It combines a rule-based estimation engine, a machine-learning cost predictor and a computer-vision floor plan analyzer.

Built with **Python, Flask, scikit-learn, OpenCV, SQLite and ReportLab**, with a single-page HTML/CSS/JavaScript frontend.

---

## ✨ Features

- **Project management**: create, view and delete projects with client details, address, status and budget tier.
- **AI cost prediction**: a scikit-learn Linear Regression model predicts total project cost (with a ±15% range) from area, budget tier, number of rooms and floors.
- **Floor plan analysis**: upload a floor plan image and OpenCV detects rooms, classifies them and scales areas to square feet.
- **Room-by-room estimates**: itemised estimates generated per room type and budget tier (Economy / Standard / Premium), with automatic 18% GST.
- **Material rates database**: 7 material categories across 3 budget tiers.
- **Quotations**: create quotes, update their status, and export a professional **PDF** with ReportLab.
- **Company settings**: company name, GSTIN and contact details used in quotes.
- **Persistent storage**: SQLite database, no separate database server needed.

---

## 🧰 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.9+, Flask |
| Machine learning | scikit-learn, NumPy |
| Computer vision | OpenCV (headless), Pillow, SciPy |
| Database | SQLite |
| PDF export | ReportLab |
| Frontend | HTML, CSS, vanilla JavaScript |

---

## 📁 Project Structure

```
furniture-ai-platform/
├── app.py                  # Flask server and REST API (main entry point)
├── lib/
│   ├── models.py           # Data models, material rates, cost helpers
│   ├── database.py         # SQLite database layer
│   ├── estimator.py        # ML cost estimator (scikit-learn)
│   ├── floor_plan_analyzer.py  # OpenCV room detection
│   └── pdf_gen.py          # PDF quote generation
├── templates/index.html    # Single-page frontend
├── static/                 # CSS and JavaScript
├── pages/                  # Earlier Streamlit version of the UI (optional)
├── test_analyzer.py        # Floor plan analyzer test script
├── requirements.txt
└── estimateai.db           # SQLite database (auto-created)
```

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.9 or newer**: https://www.python.org/downloads/ (on Windows, tick **"Add Python to PATH"** during install)
- **Git** (optional, only if you clone the repo)

### 1. Get the code
```bash
git clone https://github.com/jangidnitin2006-Engineer/furniture-ai-platform.git
cd furniture-ai-platform
```
Or download the ZIP from GitHub, extract it and open a terminal in the folder.

### 2. Create a virtual environment (recommended)
**Windows**
```bash
python -m venv venv
venv\Scripts\activate
```
**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
python app.py
```
Then open **http://localhost:5000** in your browser.

If port 5000 is busy, the app falls back to port **5050**, or you can pick one yourself:
```bash
python app.py 8080
```

### 5. Run the floor plan analyzer test (optional)
```bash
python test_analyzer.py
```

---

## 🔌 API Overview

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET / POST | `/api/projects` | List or create projects |
| GET / DELETE | `/api/projects/<id>` | View or delete a project |
| POST | `/api/predict` | AI cost prediction |
| GET / POST | `/api/quotes` | List or create quotes |
| PUT | `/api/quotes/<id>/status` | Update quote status |
| GET | `/api/quotes/<id>/pdf` | Download quote as PDF |
| GET | `/api/materials` | Material rates |
| GET / POST | `/api/company` | Company settings |

Example prediction request:
```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"area_sqft": 1200, "budget": "standard", "num_rooms": 4, "num_floors": 2}'
```

---

## ⚠️ Notes and Limitations

- The ML model is trained on a **small synthetic dataset** that approximates Indian interior market rates. Treat predictions as rough guides, not final quotes.
- Floor plan detection works best on clean, high-contrast plans with clearly drawn walls.
- The built-in Flask server is for development. Use a production WSGI server (such as Gunicorn) for deployment.

---

## 🔮 Future Improvements

- Automated unit tests for the estimator and database layer
- Train the model on real project data
- User authentication and multi-user support
- Furniture and material recommendations driven by style and budget
- Docker support and cloud deployment

---

## 👤 Author

**Nitin Jangid**: NSC Interiors
GitHub: [@jangidnitin2006-Engineer](https://github.com/jangidnitin2006-Engineer)
