"""
SQLite database layer for EstimateAI
"""
import sqlite3
import json
import os
from typing import List, Optional
from lib.models import Project, Room, EstimateItem, Quote, CompanySettings, get_room_default_items

DB_PATH = "estimateai.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            client_name TEXT,
            client_phone TEXT,
            client_email TEXT,
            address     TEXT,
            status      TEXT DEFAULT 'draft',
            budget      TEXT DEFAULT 'standard',
            total_area  REAL DEFAULT 0,
            notes       TEXT DEFAULT '',
            created_at  TEXT,
            updated_at  TEXT
        );

        CREATE TABLE IF NOT EXISTS rooms (
            id          TEXT PRIMARY KEY,
            project_id  TEXT NOT NULL,
            name        TEXT,
            room_type   TEXT,
            area_sqft   REAL,
            floor_number INTEGER DEFAULT 1,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        );

        CREATE TABLE IF NOT EXISTS estimate_items (
            id          TEXT PRIMARY KEY,
            room_id     TEXT NOT NULL,
            category    TEXT,
            item_name   TEXT,
            qty         REAL,
            unit        TEXT,
            unit_price  REAL,
            total       REAL,
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        );

        CREATE TABLE IF NOT EXISTS quotes (
            id              TEXT PRIMARY KEY,
            project_id      TEXT,
            project_name    TEXT,
            client_name     TEXT,
            client_phone    TEXT,
            client_email    TEXT,
            amount          REAL,
            gst_amount      REAL,
            total_with_gst  REAL,
            status          TEXT DEFAULT 'Pending',
            date_sent       TEXT,
            valid_until     TEXT
        );

        CREATE TABLE IF NOT EXISTS company_settings (
            id              INTEGER PRIMARY KEY DEFAULT 1,
            name            TEXT DEFAULT 'NP Interiors',
            owner_name      TEXT DEFAULT 'Nitin Patel',
            phone           TEXT DEFAULT '+91 98765 00000',
            email           TEXT DEFAULT 'info@npinteriors.com',
            address         TEXT DEFAULT 'Bengaluru, Karnataka',
            gstin           TEXT DEFAULT '29ABCDE1234F1Z5',
            website         TEXT DEFAULT 'www.npinteriors.com',
            logo_initials   TEXT DEFAULT 'NP',
            whatsapp_number TEXT DEFAULT '919876500000'
        );

        INSERT OR IGNORE INTO company_settings (id) VALUES (1);
    """)
    conn.commit()
    conn.close()
    seed_demo_data()


def seed_demo_data():
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    conn.close()

    if count == 0:
        from datetime import datetime, timedelta
        now = datetime.now()
        
        # Project 1: 3BHK Luxury Apartment
        r101 = Room(id="r101", name="Master Bedroom", room_type="bedroom", area_sqft=380)
        r101.estimate_items = get_room_default_items(r101, "standard")

        r102 = Room(id="r102", name="Living & Dining", room_type="living", area_sqft=450)
        r102.estimate_items = get_room_default_items(r102, "standard")

        r103 = Room(id="r103", name="Modular Kitchen", room_type="kitchen", area_sqft=220)
        r103.estimate_items = get_room_default_items(r103, "standard")

        r104 = Room(id="r104", name="Master Bathroom", room_type="bathroom", area_sqft=95)
        r104.estimate_items = get_room_default_items(r104, "standard")

        p1_rooms = [r101, r102, r103, r104]

        p1 = Project(
            id="proj-demo-101",
            name="3BHK Prestige Lakeside Villa",
            client_name="Rajesh & Anita Sharma",
            client_phone="+91 98765 43210",
            client_email="rajesh.sharma@gmail.com",
            address="Tower B-402, Whitefield, Bengaluru",
            status="approved",
            budget="standard",
            rooms=p1_rooms,
            total_area=1145,
            created_at=(now - timedelta(days=12)).isoformat(),
            updated_at=(now - timedelta(days=2)).isoformat()
        )
        save_project(p1)

        # Project 2: 2BHK Modern Flat
        r201 = Room(id="r201", name="Living Room", room_type="living", area_sqft=350)
        r201.estimate_items = get_room_default_items(r201, "economy")

        r202 = Room(id="r202", name="Bedroom 1", room_type="bedroom", area_sqft=250)
        r202.estimate_items = get_room_default_items(r202, "economy")

        r203 = Room(id="r203", name="Kitchen", room_type="kitchen", area_sqft=150)
        r203.estimate_items = get_room_default_items(r203, "economy")

        p2_rooms = [r201, r202, r203]

        p2 = Project(
            id="proj-demo-102",
            name="2BHK Sobha Residency Flat",
            client_name="Vikram Mehta",
            client_phone="+91 98112 33445",
            client_email="vikram.mehta@techcorp.io",
            address="Flat 104, HSR Layout Sector 2, Bengaluru",
            status="quoted",
            budget="economy",
            rooms=p2_rooms,
            total_area=750,
            created_at=(now - timedelta(days=5)).isoformat(),
            updated_at=(now - timedelta(days=1)).isoformat()
        )
        save_project(p2)

        # Seed initial quote for Project 2
        q1 = Quote(
            id="EST-2026-8801",
            project_id=p2.id,
            project_name=p2.name,
            client_name=p2.client_name,
            client_phone=p2.client_phone,
            client_email=p2.client_email,
            amount=p2.total_cost,
            gst_amount=p2.total_cost * 0.18,
            total_with_gst=p2.total_cost * 1.18,
            status="Pending",
            date_sent=(now - timedelta(days=1)).strftime("%Y-%m-%d"),
            valid_until=(now + timedelta(days=14)).strftime("%Y-%m-%d")
        )
        save_quote(q1)


# ── Company Settings ──────────────────────────────────────────────────────
def get_company() -> CompanySettings:
    conn = get_conn()
    row = conn.execute("SELECT * FROM company_settings WHERE id=1").fetchone()
    conn.close()
    if not row:
        return CompanySettings()
    return CompanySettings(
        name=row["name"], owner_name=row["owner_name"],
        phone=row["phone"], email=row["email"], address=row["address"],
        gstin=row["gstin"], website=row["website"],
        logo_initials=row["logo_initials"], whatsapp_number=row["whatsapp_number"],
    )


def save_company(c: CompanySettings):
    conn = get_conn()
    conn.execute("""
        UPDATE company_settings SET
            name=?, owner_name=?, phone=?, email=?, address=?,
            gstin=?, website=?, logo_initials=?, whatsapp_number=?
        WHERE id=1
    """, (c.name, c.owner_name, c.phone, c.email, c.address,
          c.gstin, c.website, c.logo_initials, c.whatsapp_number))
    conn.commit()
    conn.close()


# ── Projects ──────────────────────────────────────────────────────────────
def _row_to_project(row, rooms: List[Room]) -> Project:
    return Project(
        id=row["id"], name=row["name"],
        client_name=row["client_name"], client_phone=row["client_phone"],
        client_email=row["client_email"], address=row["address"],
        status=row["status"], budget=row["budget"],
        rooms=rooms, total_area=row["total_area"],
        notes=row["notes"] or "",
        created_at=row["created_at"], updated_at=row["updated_at"],
    )


def _load_rooms(conn, project_id: str) -> List[Room]:
    rows = conn.execute("SELECT * FROM rooms WHERE project_id=?", (project_id,)).fetchall()
    rooms = []
    for r in rows:
        items_rows = conn.execute("SELECT * FROM estimate_items WHERE room_id=?", (r["id"],)).fetchall()
        items = [EstimateItem(
            id=i["id"], category=i["category"], item_name=i["item_name"],
            qty=i["qty"], unit=i["unit"], unit_price=i["unit_price"], total=i["total"]
        ) for i in items_rows]
        rooms.append(Room(
            id=r["id"], name=r["name"], room_type=r["room_type"],
            area_sqft=r["area_sqft"], floor_number=r["floor_number"],
            estimate_items=items,
        ))
    return rooms


def get_all_projects() -> List[Project]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
    projects = []
    for row in rows:
        rooms = _load_rooms(conn, row["id"])
        projects.append(_row_to_project(row, rooms))
    conn.close()
    return projects


def get_project(project_id: str) -> Optional[Project]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    if not row:
        conn.close()
        return None
    rooms = _load_rooms(conn, project_id)
    conn.close()
    return _row_to_project(row, rooms)


def save_project(p: Project):
    conn = get_conn()
    from datetime import datetime
    now = datetime.now().isoformat()
    conn.execute("""
        INSERT OR REPLACE INTO projects
        (id, name, client_name, client_phone, client_email, address,
         status, budget, total_area, notes, created_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (p.id, p.name, p.client_name, p.client_phone, p.client_email,
          p.address, p.status, p.budget, p.total_area, p.notes,
          p.created_at, now))

    # Delete and re-insert rooms + items
    existing_rooms = conn.execute("SELECT id FROM rooms WHERE project_id=?", (p.id,)).fetchall()
    for r in existing_rooms:
        conn.execute("DELETE FROM estimate_items WHERE room_id=?", (r["id"],))
    conn.execute("DELETE FROM rooms WHERE project_id=?", (p.id,))

    for room in p.rooms:
        conn.execute("""
            INSERT INTO rooms (id, project_id, name, room_type, area_sqft, floor_number)
            VALUES (?,?,?,?,?,?)
        """, (room.id, p.id, room.name, room.room_type, room.area_sqft, room.floor_number))
        for item in room.estimate_items:
            conn.execute("""
                INSERT INTO estimate_items (id, room_id, category, item_name, qty, unit, unit_price, total)
                VALUES (?,?,?,?,?,?,?,?)
            """, (item.id, room.id, item.category, item.item_name,
                  item.qty, item.unit, item.unit_price, item.total))

    conn.commit()
    conn.close()


def delete_project(project_id: str):
    conn = get_conn()
    rooms = conn.execute("SELECT id FROM rooms WHERE project_id=?", (project_id,)).fetchall()
    for r in rooms:
        conn.execute("DELETE FROM estimate_items WHERE room_id=?", (r["id"],))
    conn.execute("DELETE FROM rooms WHERE project_id=?", (project_id,))
    conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
    conn.execute("DELETE FROM quotes WHERE project_id=?", (project_id,))
    conn.commit()
    conn.close()


def update_project_status(project_id: str, status: str):
    conn = get_conn()
    from datetime import datetime
    conn.execute("UPDATE projects SET status=?, updated_at=? WHERE id=?",
                 (status, datetime.now().isoformat(), project_id))
    conn.commit()
    conn.close()


# ── Quotes ────────────────────────────────────────────────────────────────
def get_all_quotes() -> List[Quote]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM quotes ORDER BY date_sent DESC").fetchall()
    conn.close()
    return [Quote(
        id=r["id"], project_id=r["project_id"], project_name=r["project_name"],
        client_name=r["client_name"], client_phone=r["client_phone"],
        client_email=r["client_email"], amount=r["amount"],
        gst_amount=r["gst_amount"], total_with_gst=r["total_with_gst"],
        status=r["status"], date_sent=r["date_sent"], valid_until=r["valid_until"],
    ) for r in rows]


def get_quotes_for_project(project_id: str) -> List[Quote]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM quotes WHERE project_id=? ORDER BY date_sent DESC",
                        (project_id,)).fetchall()
    conn.close()
    return [Quote(
        id=r["id"], project_id=r["project_id"], project_name=r["project_name"],
        client_name=r["client_name"], client_phone=r["client_phone"],
        client_email=r["client_email"], amount=r["amount"],
        gst_amount=r["gst_amount"], total_with_gst=r["total_with_gst"],
        status=r["status"], date_sent=r["date_sent"], valid_until=r["valid_until"],
    ) for r in rows]


def save_quote(q: Quote):
    conn = get_conn()
    conn.execute("""
        INSERT OR REPLACE INTO quotes
        (id, project_id, project_name, client_name, client_phone, client_email,
         amount, gst_amount, total_with_gst, status, date_sent, valid_until)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (q.id, q.project_id, q.project_name, q.client_name, q.client_phone,
          q.client_email, q.amount, q.gst_amount, q.total_with_gst,
          q.status, q.date_sent, q.valid_until))
    conn.commit()
    conn.close()


def update_quote_status(quote_id: str, status: str):
    conn = get_conn()
    conn.execute("UPDATE quotes SET status=? WHERE id=?", (status, quote_id))
    conn.commit()
    conn.close()


def delete_quote(quote_id: str):
    conn = get_conn()
    conn.execute("DELETE FROM quotes WHERE id=?", (quote_id,))
    conn.commit()
    conn.close()
