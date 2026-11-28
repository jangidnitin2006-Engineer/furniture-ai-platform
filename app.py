"""
EstimateAI — Python Web Application (Flask + Scikit-Learn + SQLite + ReportLab)
Entrypoint server running on http://localhost:5000
"""

from flask import Flask, render_template, jsonify, request, send_file, Response
import io
import uuid
from datetime import datetime

from lib.database import (
    init_db, get_all_projects, get_project, save_project, delete_project,
    get_all_quotes, save_quote, update_quote_status, delete_quote,
    get_company, save_company
)
from lib.models import (
    Project, Room, EstimateItem, Quote, CompanySettings,
    MATERIAL_RATES, get_room_default_items, format_currency
)
from lib.estimator import get_estimator
from lib.pdf_gen import generate_quote_pdf

app = Flask(__name__)
init_db()


# ── Web View Routes ────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


# ── API Routes: Projects ───────────────────────────────────────────────────
@app.route("/api/projects", methods=["GET"])
def api_get_projects():
    projects = get_all_projects()
    res = []
    for p in projects:
        res.append({
            "id": p.id,
            "name": p.name,
            "client_name": p.client_name,
            "client_phone": p.client_phone,
            "client_email": p.client_email,
            "address": p.address,
            "status": p.status,
            "budget": p.budget,
            "total_area": p.total_area,
            "total_cost": p.total_cost,
            "created_at": p.created_at,
            "updated_at": p.updated_at
        })
    return jsonify(res)


@app.route("/api/projects", methods=["POST"])
def api_create_project():
    data = request.json or {}
    proj_id = f"proj-{str(uuid.uuid4())[:8]}"

    rooms_input = data.get("rooms", [])
    rooms_objs = []

    for idx, rdata in enumerate(rooms_input):
        room_id = f"room-{str(uuid.uuid4())[:8]}"
        room_name = rdata.get("name", "Room")
        room_type = rdata.get("type", "bedroom")
        area = float(rdata.get("area", 200))

        budget = data.get("budget", "standard")
        r_obj = Room(id=room_id, name=room_name, room_type=room_type, area_sqft=area)
        r_obj.estimate_items = get_room_default_items(r_obj, budget)
        rooms_objs.append(r_obj)

    total_area = sum(r.area_sqft for r in rooms_objs)

    p = Project(
        id=proj_id,
        name=data.get("name", "New Project"),
        client_name=data.get("client_name", "Valued Client"),
        client_phone=data.get("client_phone", ""),
        client_email=data.get("client_email", ""),
        address=data.get("address", "Bengaluru"),
        status="analyzed",
        budget=data.get("budget", "standard"),
        rooms=rooms_objs,
        total_area=total_area,
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat()
    )

    save_project(p)
    return jsonify({"success": True, "project_id": proj_id})


@app.route("/api/projects/<proj_id>", methods=["GET"])
def api_get_project_detail(proj_id):
    p = get_project(proj_id)
    if not p:
        return jsonify({"error": "Project not found"}), 404

    return jsonify({
        "id": p.id,
        "name": p.name,
        "client_name": p.client_name,
        "client_phone": p.client_phone,
        "client_email": p.client_email,
        "address": p.address,
        "status": p.status,
        "budget": p.budget,
        "total_area": p.total_area,
        "total_cost": p.total_cost,
        "rooms": [{
            "id": r.id,
            "name": r.name,
            "room_type": r.room_type,
            "area_sqft": r.area_sqft,
            "estimate_items": [{
                "id": i.id,
                "category": i.category,
                "item_name": i.item_name,
                "qty": i.qty,
                "unit": i.unit,
                "unit_price": i.unit_price,
                "total": i.total
            } for i in r.estimate_items]
        } for r in p.rooms]
    })


@app.route("/api/projects/<proj_id>", methods=["DELETE"])
def api_delete_project(proj_id):
    delete_project(proj_id)
    return jsonify({"success": True})


# ── API Routes: AI Cost Prediction (Scikit-Learn ML) ───────────────────────
@app.route("/api/predict", methods=["POST"])
def api_predict_cost():
    data = request.json or {}
    area = float(data.get("area_sqft", 1000))
    budget = data.get("budget", "standard")
    rooms = int(data.get("num_rooms", 4))
    floors = int(data.get("num_floors", 1))

    estimator = get_estimator()
    pred, lo, hi = estimator.predict(area, budget, rooms, floors)
    return jsonify({
        "predicted": pred,
        "lower": lo,
        "upper": hi,
        "cost_per_sqft": estimator.cost_per_sqft(pred, area)
    })


# ── API Routes: Quotations ──────────────────────────────────────────────────
@app.route("/api/quotes", methods=["GET"])
def api_get_quotes():
    quotes = get_all_quotes()
    return jsonify([{
        "id": q.id,
        "project_id": q.project_id,
        "project_name": q.project_name,
        "client_name": q.client_name,
        "client_phone": q.client_phone,
        "client_email": q.client_email,
        "amount": q.amount,
        "gst_amount": q.gst_amount,
        "total_with_gst": q.total_with_gst,
        "status": q.status,
        "date_sent": q.date_sent,
        "valid_until": q.valid_until
    } for q in quotes])


@app.route("/api/quotes", methods=["POST"])
def api_create_quote():
    data = request.json or {}
    proj_id = data.get("project_id")
    p = get_project(proj_id)
    if not p:
        return jsonify({"error": "Project not found"}), 404

    q_id = f"EST-2026-{str(uuid.uuid4())[:4].upper()}"
    amount = p.total_cost
    gst = amount * 0.18
    total_with_gst = amount + gst

    q = Quote(
        id=q_id,
        project_id=p.id,
        project_name=p.name,
        client_name=p.client_name,
        client_phone=p.client_phone,
        client_email=p.client_email,
        amount=amount,
        gst_amount=gst,
        total_with_gst=total_with_gst,
        status="Pending",
        date_sent=datetime.now().strftime("%Y-%m-%d"),
        valid_until=datetime.now().strftime("%Y-%m-%d")
    )

    save_quote(q)
    return jsonify({"success": True, "quote_id": q_id})


@app.route("/api/quotes/<quote_id>/status", methods=["PUT"])
def api_update_quote_status(quote_id):
    data = request.json or {}
    status = data.get("status", "Pending")
    update_quote_status(quote_id, status)
    return jsonify({"success": True})


@app.route("/api/quotes/<quote_id>", methods=["DELETE"])
def api_delete_quote(quote_id):
    delete_quote(quote_id)
    return jsonify({"success": True})


# ── API Route: PDF Generator (ReportLab) ───────────────────────────────────
@app.route("/api/quotes/<quote_id_or_proj_id>/pdf", methods=["GET"])
def api_download_pdf(quote_id_or_proj_id):
    # Try finding quote first, else project
    quotes = get_all_quotes()
    target_q = next((q for q in quotes if q.id == quote_id_or_proj_id or q.project_id == quote_id_or_proj_id), None)
    target_p = None

    if target_q:
        target_p = get_project(target_q.project_id)
    else:
        target_p = get_project(quote_id_or_proj_id)

    if not target_p:
        return "Project or Quote not found", 404

    if not target_q:
        target_q = Quote(
            id=f"EST-{target_p.id[:6].upper()}",
            project_id=target_p.id,
            project_name=target_p.name,
            client_name=target_p.client_name,
            client_phone=target_p.client_phone,
            client_email=target_p.client_email,
            amount=target_p.total_cost,
            gst_amount=target_p.total_cost * 0.18,
            total_with_gst=target_p.total_cost * 1.18,
            status="Pending",
            date_sent=datetime.now().strftime("%Y-%m-%d"),
            valid_until=datetime.now().strftime("%Y-%m-%d")
        )

    company = get_company()
    pdf_bytes = generate_quote_pdf(target_p, target_q, company)

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Proposal_{target_q.id}.pdf"}
    )


# ── API Routes: Material Rates & Company Settings ──────────────────────────
@app.route("/api/materials", methods=["GET"])
def api_get_materials():
    res = []
    for cat, items in MATERIAL_RATES.items():
        for name, rates in items.items():
            res.append({
                "category": cat,
                "name": name,
                "unit": rates.get("unit", "sqft"),
                "economy": rates.get("economy", 0),
                "standard": rates.get("standard", 0),
                "premium": rates.get("premium", 0)
            })
    return jsonify(res)


@app.route("/api/company", methods=["GET"])
def api_get_company():
    try:
        c = get_company()
        return jsonify({
            "company_name": getattr(c, "company_name", getattr(c, "name", "NP Interiors")),
            "name": getattr(c, "name", "NP Interiors"),
            "owner_name": getattr(c, "owner_name", "Nitin Patel"),
            "phone": getattr(c, "phone", "+91 98765 00000"),
            "email": getattr(c, "email", "info@npinteriors.com"),
            "address": getattr(c, "address", "Bengaluru, Karnataka"),
            "gstin": getattr(c, "gstin", "29ABCDE1234F1Z5"),
            "website": getattr(c, "website", "www.npinteriors.com")
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/company", methods=["POST"])
def api_save_company():
    data = request.json or {}
    c = get_company()
    comp_name = data.get("company_name", getattr(c, "name", "NP Interiors"))
    c.name = comp_name
    c.company_name = comp_name
    c.owner_name = data.get("owner_name", getattr(c, "owner_name", ""))
    c.phone = data.get("phone", getattr(c, "phone", ""))
    c.email = data.get("email", getattr(c, "email", ""))
    c.address = data.get("address", getattr(c, "address", ""))
    c.gstin = data.get("gstin", getattr(c, "gstin", ""))
    c.website = data.get("website", getattr(c, "website", ""))
    save_company(c)
    return jsonify({"success": True})


if __name__ == "__main__":
    import sys
    port = 5000
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        port = int(sys.argv[1])
    try:
        print(f"Starting EstimateAI Python Web Server on http://localhost:{port}...")
        app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
    except OSError:
        port = 5050
        print(f"Port 5000 occupied. Starting on http://localhost:{port}...")
        app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
