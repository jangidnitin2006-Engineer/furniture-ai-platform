"""
Data models for EstimateAI - Interior & Turnkey Project Estimation
"""
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from typing import List, Optional
import uuid


# ── Material rates per sqft ─────────────────────────────────────────────────
MATERIAL_RATES = {
    "Flooring": {
        "Vitrified Tiles":     {"economy": 65,  "standard": 110, "premium": 200},
        "Wooden Flooring":     {"economy": 120, "standard": 200, "premium": 380},
        "Marble Flooring":     {"economy": 180, "standard": 280, "premium": 500},
        "Anti-Skid Tiles":     {"economy": 55,  "standard": 90,  "premium": 160},
    },
    "Painting": {
        "Interior Emulsion":   {"economy": 18,  "standard": 28,  "premium": 45},
        "Exterior Paint":      {"economy": 22,  "standard": 35,  "premium": 58},
        "Texture Paint":       {"economy": 35,  "standard": 60,  "premium": 110},
        "Wood Polish":         {"economy": 25,  "standard": 45,  "premium": 80},
    },
    "Ceiling": {
        "POP Ceiling":         {"economy": 45,  "standard": 75,  "premium": 130},
        "Gypsum Board":        {"economy": 55,  "standard": 90,  "premium": 160},
        "Grid Ceiling":        {"economy": 38,  "standard": 65,  "premium": 110},
    },
    "Electrical": {
        "Wiring per point":    {"economy": 800, "standard": 1200, "premium": 2000},
        "Light fixtures":      {"economy": 400, "standard": 800,  "premium": 2500},
        "Switches & sockets":  {"economy": 200, "standard": 450,  "premium": 1200},
    },
    "Furniture": {
        "Modular Kitchen":     {"economy": 900, "standard": 1500, "premium": 3000},
        "Wardrobe per sqft":   {"economy": 700, "standard": 1200, "premium": 2200},
        "TV Unit":             {"economy": 600, "standard": 1000, "premium": 2000},
    },
    "Doors": {
        "Flush Door":          {"economy": 4500, "standard": 7000, "premium": 14000},
        "Panel Door":          {"economy": 6000, "standard": 9500, "premium": 18000},
        "Sliding Door":        {"economy": 8000, "standard": 14000, "premium": 28000},
    },
    "Sanitary": {
        "Basic Fitting":       {"economy": 15000, "standard": 30000, "premium": 60000},
        "Shower Enclosure":    {"economy": 8000,  "standard": 18000, "premium": 40000},
        "Geyser & Exhaust":    {"economy": 4000,  "standard": 7000,  "premium": 14000},
    },
}


@dataclass
class EstimateItem:
    id: str
    category: str
    item_name: str
    qty: float
    unit: str
    unit_price: float
    total: float

    @classmethod
    def create(cls, category, item_name, qty, unit, unit_price):
        return cls(
            id=str(uuid.uuid4())[:8],
            category=category,
            item_name=item_name,
            qty=qty,
            unit=unit,
            unit_price=unit_price,
            total=round(qty * unit_price, 2),
        )


@dataclass
class Room:
    id: str
    name: str
    room_type: str          # living, bedroom, kitchen, bathroom, balcony, dining, other
    area_sqft: float
    floor_number: int = 1
    estimate_items: List[EstimateItem] = field(default_factory=list)

    @property
    def total(self):
        return sum(i.total for i in self.estimate_items)

    @classmethod
    def create(cls, name, room_type, area_sqft, floor_number=1):
        return cls(
            id=str(uuid.uuid4())[:8],
            name=name,
            room_type=room_type,
            area_sqft=area_sqft,
            floor_number=floor_number,
        )


@dataclass
class Project:
    id: str
    name: str
    client_name: str
    client_phone: str
    client_email: str
    address: str
    status: str             # draft, analyzed, quoted, approved, completed
    budget: str             # economy, standard, premium
    rooms: List[Room]
    total_area: float
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""

    @property
    def total_cost(self):
        return sum(r.total for r in self.rooms)

    @classmethod
    def create(cls, name, client_name, client_phone, client_email, address, budget, notes=""):
        now = datetime.now().isoformat()
        return cls(
            id=f"proj-{uuid.uuid4().hex[:12]}",
            name=name,
            client_name=client_name,
            client_phone=client_phone,
            client_email=client_email,
            address=address,
            status="analyzed",
            budget=budget,
            rooms=[],
            total_area=0,
            notes=notes,
            created_at=now,
            updated_at=now,
        )


@dataclass
class Quote:
    id: str
    project_id: str
    project_name: str
    client_name: str
    client_phone: str
    client_email: str
    amount: float
    gst_amount: float
    total_with_gst: float
    status: str             # Pending, Accepted, Rejected
    date_sent: str
    valid_until: str

    @classmethod
    def create(cls, project: Project):
        amount = project.total_cost
        gst = round(amount * 0.18)
        today = date.today()
        return cls(
            id=f"QT-{today.strftime('%Y%m')}-{uuid.uuid4().hex[:4].upper()}",
            project_id=project.id,
            project_name=project.name,
            client_name=project.client_name,
            client_phone=project.client_phone,
            client_email=project.client_email,
            amount=amount,
            gst_amount=gst,
            total_with_gst=amount + gst,
            status="Pending",
            date_sent=str(today),
            valid_until=str(today + timedelta(days=30)),
        )


@dataclass
class CompanySettings:
    name: str = "NP Interiors"
    company_name: str = "NP Interiors"
    owner_name: str = "Nitin Patel"
    phone: str = "+91 98765 00000"
    email: str = "info@npinteriors.com"
    address: str = "Bengaluru, Karnataka"
    gstin: str = "29ABCDE1234F1Z5"
    website: str = "www.npinteriors.com"
    logo_initials: str = "NP"
    whatsapp_number: str = "919876500000"


# ── Cost estimation helpers ────────────────────────────────────────────────
RATE_MULTIPLIERS = {
    "economy":  1.0,
    "standard": 1.6,
    "premium":  2.8,
}

ROOM_BASE_RATES = {
    "living":   900,
    "bedroom":  800,
    "kitchen":  1400,
    "bathroom": 1200,
    "balcony":  400,
    "dining":   700,
    "other":    600,
}


def get_room_default_items(room: Room, budget: str) -> List[EstimateItem]:
    """Generate default estimate items for a room based on type and budget."""
    items = []
    mult = RATE_MULTIPLIERS.get(budget, 1.0)
    area = room.area_sqft
    rt = room.room_type

    rates = MATERIAL_RATES

    # Flooring — all rooms
    floor_rate = {"economy": 65, "standard": 110, "premium": 200}[budget]
    items.append(EstimateItem.create("Flooring", "Vitrified Tiles", area, "sqft", floor_rate))

    # Paint — all rooms (walls ~3.5× floor area)
    paint_rate = {"economy": 18, "standard": 28, "premium": 45}[budget]
    items.append(EstimateItem.create("Painting", "Interior Emulsion", round(area * 3.5), "sqft", paint_rate))

    # Ceiling — all rooms
    ceil_rate = {"economy": 45, "standard": 75, "premium": 130}[budget]
    items.append(EstimateItem.create("Ceiling", "POP Ceiling", area, "sqft", ceil_rate))

    # Room-specific items
    if rt == "kitchen":
        kit_rate = {"economy": 900, "standard": 1500, "premium": 3000}[budget]
        items.append(EstimateItem.create("Furniture", "Modular Kitchen", round(area * 0.4), "sqft", kit_rate))

    elif rt == "bedroom":
        ward_rate = {"economy": 700, "standard": 1200, "premium": 2200}[budget]
        items.append(EstimateItem.create("Furniture", "Wardrobe", round(area * 0.15), "sqft", ward_rate))

    elif rt == "living":
        tv_rate = {"economy": 600, "standard": 1000, "premium": 2000}[budget]
        items.append(EstimateItem.create("Furniture", "TV Unit", 1, "nos", tv_rate * area * 0.08))

    elif rt == "bathroom":
        san_rate = {"economy": 15000, "standard": 30000, "premium": 60000}[budget]
        items.append(EstimateItem.create("Sanitary", "Basic Fitting", 1, "lot", san_rate))
        shower_rate = {"economy": 8000, "standard": 18000, "premium": 40000}[budget]
        items.append(EstimateItem.create("Sanitary", "Shower Enclosure", 1, "nos", shower_rate))

    # Electrical — all rooms
    elec_rate = {"economy": 800, "standard": 1200, "premium": 2000}[budget]
    elec_pts = max(2, round(area / 40))
    items.append(EstimateItem.create("Electrical", "Wiring per point", elec_pts, "pts", elec_rate))

    return items


def format_currency(amount: float) -> str:
    """Format number as Indian currency."""
    if amount >= 100000:
        return f"₹{amount/100000:.1f}L"
    elif amount >= 1000:
        return f"₹{amount:,.0f}"
    return f"₹{amount:.0f}"


def format_date(date_str: str) -> str:
    """Format ISO date string nicely."""
    try:
        dt = datetime.fromisoformat(date_str[:10])
        return dt.strftime("%d %b %Y")
    except Exception:
        return date_str[:10] if date_str else "—"
