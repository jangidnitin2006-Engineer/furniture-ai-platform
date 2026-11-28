"""
PDF Generator using ReportLab
"""
import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from lib.models import Project, Quote, CompanySettings, format_currency, format_date


# ── Warm interior palette ──────────────────────────────────────────────────
TERRACOTTA = colors.HexColor("#C17F50")
CREAM      = colors.HexColor("#FAF8F4")
WARM_GOLD  = colors.HexColor("#B8892B")
SAGE       = colors.HexColor("#4A7C59")
CHARCOAL   = colors.HexColor("#1C1714")
WARM_GREY  = colors.HexColor("#9A8E85")
LIGHT_TAN  = colors.HexColor("#F0EBE3")
WHITE      = colors.white


def generate_quote_pdf(project: Project, quote: Quote, company: CompanySettings) -> bytes:
    """Generate a professional PDF quote. Returns bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=15*mm, bottomMargin=15*mm,
        leftMargin=15*mm, rightMargin=15*mm,
    )

    styles = getSampleStyleSheet()
    story  = []

    # ── Header band ─────────────────────────────────────────────────────
    header_data = [[
        Paragraph(f"""
            <font size="18" color="#C17F50"><b>{company.name.upper()}</b></font><br/>
            <font size="9" color="#9A8E85">{company.phone}  |  {company.email}  |  GSTIN: {company.gstin}</font><br/>
            <font size="8" color="#9A8E85">{company.address}</font>
        """, ParagraphStyle("hdr", fontName="Helvetica", leading=14)),
        Paragraph(f"""
            <font size="20" color="#B8892B"><b>QUOTATION</b></font><br/>
            <font size="9" color="#9A8E85">Quote #: <b>{quote.id}</b></font><br/>
            <font size="9" color="#9A8E85">Date: {format_date(quote.date_sent)}</font><br/>
            <font size="9" color="#9A8E85">Valid Until: {format_date(quote.valid_until)}</font>
        """, ParagraphStyle("hdr_r", fontName="Helvetica", alignment=TA_RIGHT, leading=14)),
    ]]
    header_table = Table(header_data, colWidths=[95*mm, 85*mm])
    header_table.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,-1), LIGHT_TAN),
        ("ROWPADDING",  (0,0), (-1,-1), 10),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("LINEBELOW",   (0,0), (-1,0),  1, TERRACOTTA),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 6*mm))

    # ── Bill To & Project Info ───────────────────────────────────────────
    info_data = [[
        Paragraph(f"""
            <font size="8" color="#9A8E85"><b>BILL TO</b></font><br/>
            <font size="11" color="#1C1714"><b>{project.client_name}</b></font><br/>
            <font size="9" color="#5C5249">{project.client_phone}</font><br/>
            <font size="9" color="#5C5249">{project.client_email}</font>
        """, ParagraphStyle("bt", fontName="Helvetica", leading=13)),
        Paragraph(f"""
            <font size="8" color="#9A8E85"><b>PROJECT</b></font><br/>
            <font size="11" color="#1C1714"><b>{project.name}</b></font><br/>
            <font size="9" color="#5C5249">{project.address}</font><br/>
            <font size="9" color="#5C5249">Budget: {project.budget.title()}  |  Area: {project.total_area:,.0f} sqft</font>
        """, ParagraphStyle("pj", fontName="Helvetica", leading=13)),
    ]]
    info_table = Table(info_data, colWidths=[90*mm, 90*mm])
    info_table.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,-1), WHITE),
        ("BOX",         (0,0), (0,0), 0.5, colors.HexColor("#E8DDD4")),
        ("BOX",         (1,0), (1,0), 0.5, colors.HexColor("#E8DDD4")),
        ("ROWPADDING",  (0,0), (-1,-1), 8),
        ("VALIGN",      (0,0), (-1,-1), "TOP"),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 6*mm))

    # ── Detailed estimate per room ───────────────────────────────────────
    story.append(Paragraph(
        '<font size="11" color="#1C1714"><b>DETAILED ESTIMATE</b></font>',
        ParagraphStyle("h2", fontName="Helvetica-Bold", leading=16)
    ))
    story.append(Spacer(1, 3*mm))

    for room in project.rooms:
        if not room.estimate_items:
            continue

        # Room header row
        story.append(Paragraph(
            f'<font size="10" color="#C17F50"><b>{room.name}</b></font>'
            f'<font size="9" color="#9A8E85">  ·  {room.area_sqft:,.0f} sqft  ·  {room.room_type.title()}</font>',
            ParagraphStyle("rh", fontName="Helvetica", leading=14)
        ))

        item_data = [["Category", "Item", "Qty", "Unit", "Rate (₹)", "Amount (₹)"]]
        for item in room.estimate_items:
            item_data.append([
                item.category,
                item.item_name,
                f"{item.qty:,.0f}",
                item.unit,
                f"{item.unit_price:,.0f}",
                f"{item.total:,.0f}",
            ])
        item_data.append(["", "", "", "", "Room Total", f"₹{room.total:,.0f}"])

        item_table = Table(item_data, colWidths=[28*mm, 54*mm, 14*mm, 14*mm, 22*mm, 22*mm])
        item_table.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,0),  LIGHT_TAN),
            ("TEXTCOLOR",    (0,0), (-1,0),  WARM_GREY),
            ("FONTNAME",     (0,0), (-1,0),  "Helvetica-Bold"),
            ("FONTSIZE",     (0,0), (-1,-1), 8),
            ("ROWPADDING",   (0,0), (-1,-1), 4),
            ("ALIGN",        (2,0), (-1,-1), "RIGHT"),
            ("TEXTCOLOR",    (0,1), (-1,-2), CHARCOAL),
            ("LINEBELOW",    (0,0), (-1,0),  0.5, colors.HexColor("#E8DDD4")),
            ("LINEBELOW",    (0,-2),(-1,-2), 0.5, colors.HexColor("#E8DDD4")),
            ("BACKGROUND",   (0,-1),(-1,-1), colors.HexColor("#FBF9F6")),
            ("FONTNAME",     (4,-1),(-1,-1), "Helvetica-Bold"),
            ("TEXTCOLOR",    (5,-1),(5,-1),  WARM_GOLD),
            ("ROWBACKGROUNDS",(0,1),(-1,-2), [WHITE, colors.HexColor("#FDFCFB")]),
        ]))
        story.append(item_table)
        story.append(Spacer(1, 4*mm))

    # ── Totals ───────────────────────────────────────────────────────────
    story.append(Spacer(1, 2*mm))
    totals_data = [
        ["", "Subtotal",  f"₹{quote.amount:,.0f}"],
        ["", "GST (18%)", f"₹{quote.gst_amount:,.0f}"],
        ["", "TOTAL",     f"₹{quote.total_with_gst:,.0f}"],
    ]
    totals_table = Table(totals_data, colWidths=[95*mm, 40*mm, 45*mm])
    totals_table.setStyle(TableStyle([
        ("ALIGN",       (1,0), (-1,-1), "RIGHT"),
        ("FONTSIZE",    (0,0), (-1,-1), 9),
        ("ROWPADDING",  (0,0), (-1,-1), 5),
        ("TEXTCOLOR",   (1,0), (1,-2),  WARM_GREY),
        ("TEXTCOLOR",   (2,0), (2,-2),  CHARCOAL),
        ("LINEABOVE",   (1,-1),(-1,-1), 1,   TERRACOTTA),
        ("FONTNAME",    (1,-1),(-1,-1), "Helvetica-Bold"),
        ("TEXTCOLOR",   (1,-1),(1,-1),  TERRACOTTA),
        ("TEXTCOLOR",   (2,-1),(2,-1),  WARM_GOLD),
        ("FONTSIZE",    (1,-1),(-1,-1), 12),
        ("BACKGROUND",  (1,-1),(-1,-1), colors.HexColor("#FBF9F6")),
    ]))
    story.append(totals_table)
    story.append(Spacer(1, 8*mm))

    # ── Payment schedule ─────────────────────────────────────────────────
    story.append(Paragraph(
        '<font size="10" color="#1C1714"><b>PAYMENT SCHEDULE</b></font>',
        ParagraphStyle("ps", fontName="Helvetica-Bold", leading=14)
    ))
    story.append(Spacer(1, 3*mm))
    pay_data = [["40% Advance", "40% Progress", "20% Completion"],
                ["Before work begins", "During execution", "On project handover"]]
    pay_table = Table(pay_data, colWidths=[60*mm, 60*mm, 60*mm])
    pay_table.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,-1), colors.HexColor("#FBF9F6")),
        ("TEXTCOLOR",   (0,0), (-1,0),  TERRACOTTA),
        ("FONTNAME",    (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,0),  14),
        ("FONTSIZE",    (0,1), (-1,-1), 8),
        ("TEXTCOLOR",   (0,1), (-1,-1), WARM_GREY),
        ("ALIGN",       (0,0), (-1,-1), "CENTER"),
        ("ROWPADDING",  (0,0), (-1,-1), 8),
        ("BOX",         (0,0), (-1,-1), 0.5, colors.HexColor("#E8DDD4")),
        ("INNERGRID",   (0,0), (-1,-1), 0.5, colors.HexColor("#E8DDD4")),
    ]))
    story.append(pay_table)
    story.append(Spacer(1, 8*mm))

    # ── Footer ───────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=TERRACOTTA))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph(
        f'<font size="8" color="#9A8E85">Thank you for choosing {company.name}! '
        f'This quotation is valid for 30 days from the date of issue. '
        f'For queries: {company.phone}  |  {company.email}</font>',
        ParagraphStyle("footer", fontName="Helvetica", alignment=TA_CENTER, leading=12)
    ))

    doc.build(story)
    return buffer.getvalue()


def get_whatsapp_url(project: Project, quote: Quote, company: CompanySettings) -> str:
    """Build WhatsApp wa.me URL with pre-filled quote message."""
    msg = f"""*{company.name} – Quotation*

Dear {project.client_name},

Please find your interior design quotation:

📋 *Quote #:* {quote.id}
🏠 *Project:* {project.name}
📐 *Total Area:* {project.total_area:,.0f} sqft
💼 *Budget Tier:* {project.budget.title()}

💰 *Subtotal:* {format_currency(quote.amount)}
🧾 *GST (18%):* {format_currency(quote.gst_amount)}
✅ *Total Amount:* ₹{quote.total_with_gst:,.0f}

📅 *Valid Until:* {format_date(quote.valid_until)}

*Payment Schedule:*
• 40% Advance before work
• 40% During execution
• 20% On completion

For queries: {company.phone}

Thank you! 🙏"""

    import urllib.parse
    phone = (project.client_phone or "").replace("+", "").replace(" ", "").replace("-", "")
    return f"https://wa.me/{phone}?text={urllib.parse.quote(msg)}"


def get_mailto_url(project: Project, quote: Quote, company: CompanySettings) -> str:
    """Build mailto: URL with pre-filled quote email."""
    import urllib.parse
    subject = f"Interior Quotation – {quote.id} | {project.name}"
    body = f"""Dear {project.client_name},

Please find your interior design quotation:

Quote #: {quote.id}
Project: {project.name}
Total Area: {project.total_area:,.0f} sqft
Budget Tier: {project.budget.title()}

Subtotal: {format_currency(quote.amount)}
GST (18%): {format_currency(quote.gst_amount)}
Total Amount: ₹{quote.total_with_gst:,.0f}

Valid Until: {format_date(quote.valid_until)}

Payment Schedule:
- 40% Advance before work begins
- 40% During execution
- 20% On project completion

For queries: {company.phone}

Warm regards,
{company.owner_name}
{company.name}"""

    email = project.client_email or ""
    return f"mailto:{email}?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"
