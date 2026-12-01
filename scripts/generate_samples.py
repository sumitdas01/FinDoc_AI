import os
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

DATASETS_DIR = Path(__file__).resolve().parent.parent / "datasets"
DATASETS_DIR.mkdir(parents=True, exist_ok=True)

def generate_invoice_pdf(filepath: Path):
    c = canvas.Canvas(str(filepath), pagesize=letter)
    width, height = letter

    # Header
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 50, "TAX INVOICE")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 70, "Vertex Global Technologies Pvt Ltd")
    c.drawString(50, height - 85, "104 Tech Park, Whitefield, Bengaluru, India")
    c.drawString(50, height - 100, "GSTIN: 29AABCU9603R1ZM")

    c.drawRightString(width - 50, height - 50, "Invoice #: INV-2026-9942")
    c.drawRightString(width - 50, height - 65, "Date: 2026-10-02")
    c.drawRightString(width - 50, height - 80, "Due Date: 2026-11-01")
    c.drawRightString(width - 50, height - 95, "PO Ref: PO-2026-881")

    c.line(50, height - 115, width - 50, height - 115)

    # Bill To
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, height - 135, "BILL TO:")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 150, "FinTech Global Corp India Ltd")
    c.drawString(50, height - 165, "Cyber City, DLF Phase 2, Gurugram, India")

    # Table Header
    y = height - 210
    c.setFillColor(colors.HexColor("#2B3A42"))
    c.rect(50, y, width - 100, 20, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(60, y + 6, "#")
    c.drawString(90, y + 6, "Item Description")
    c.drawString(300, y + 6, "Qty")
    c.drawString(360, y + 6, "Unit Price (INR)")
    c.drawString(450, y + 6, "Tax Rate")
    c.drawString(510, y + 6, "Total (INR)")

    # Line Item
    y -= 25
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9)
    c.drawString(60, y, "1")
    c.drawString(90, y, "High-Performance Compute Server Unit")
    c.drawString(300, y, "100")
    c.drawString(360, y, "1,200.00")
    c.drawString(450, y, "18.0%")
    c.drawString(510, y, "120,000.00")

    c.line(50, y - 10, width - 50, y - 10)

    # Financial Totals
    y -= 35
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(width - 150, y, "Subtotal:")
    c.drawRightString(width - 50, y, "INR 120,000.00")
    
    y -= 18
    c.setFont("Helvetica", 10)
    c.drawRightString(width - 150, y, "GST Tax (18%):")
    c.drawRightString(width - 50, y, "INR 21,600.00")

    y -= 22
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - 150, y, "Total Payable:")
    c.drawRightString(width - 50, y, "INR 141,600.00")

    # Footer & Terms
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(50, 80, "Payment Terms: Net 30 Days from invoice receipt.")
    c.drawString(50, 65, "Bank Account: HDFC Bank - A/C 50200012345678 - IFSC HDFC0000123")

    c.save()

def generate_purchase_order_pdf(filepath: Path):
    c = canvas.Canvas(str(filepath), pagesize=letter)
    width, height = letter

    # Header
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 50, "PURCHASE ORDER")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 70, "FinTech Global Corp India Ltd")
    c.drawString(50, height - 85, "Procurement & Supply Chain Operations")

    c.drawRightString(width - 50, height - 50, "PO Number: PO-2026-881")
    c.drawRightString(width - 50, height - 65, "Order Date: 2026-09-15")
    c.drawRightString(width - 50, height - 80, "Payment Terms: Net 30")

    c.line(50, height - 105, width - 50, height - 105)

    # Vendor Details
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, height - 125, "VENDOR:")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 140, "Vertex Global Technologies Pvt Ltd")
    c.drawString(50, height - 155, "Vendor Code: VEND-9921")

    # Table Header
    y = height - 200
    c.setFillColor(colors.HexColor("#1A365D"))
    c.rect(50, y, width - 100, 20, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(60, y + 6, "#")
    c.drawString(90, y + 6, "Item Description")
    c.drawString(300, y + 6, "Agreed Qty")
    c.drawString(380, y + 6, "Agreed Unit Price")
    c.drawString(490, y + 6, "Total (INR)")

    # Line Item
    y -= 25
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9)
    c.drawString(60, y, "1")
    c.drawString(90, y, "High-Performance Compute Server Unit")
    c.drawString(300, y, "100")
    c.drawString(380, y, "INR 1,000.00")
    c.drawString(490, y, "INR 100,000.00")

    c.line(50, y - 10, width - 50, y - 10)

    # Totals
    y -= 35
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(width - 150, y, "Agreed Subtotal:")
    c.drawRightString(width - 50, y, "INR 100,000.00")

    y -= 18
    c.setFont("Helvetica", 10)
    c.drawRightString(width - 150, y, "Applicable Tax (18%):")
    c.drawRightString(width - 50, y, "INR 18,000.00")

    y -= 22
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - 150, y, "Total Authorized:")
    c.drawRightString(width - 50, y, "INR 118,000.00")

    c.setFont("Helvetica-Oblique", 9)
    c.drawString(50, 80, "Delivery Instructions: FOB Destination to Bengaluru Data Center.")
    c.save()

def generate_contract_pdf(filepath: Path):
    c = canvas.Canvas(str(filepath), pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2.0, height - 50, "MASTER HARDWARE & SERVICES AGREEMENT")
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(width / 2.0, height - 70, "Contract Identifier: MSA-VGT-2025-01")

    c.line(50, height - 85, width - 50, height - 85)

    y = height - 110
    c.setFont("Helvetica", 10)
    text_blocks = [
        "This Master Services Agreement is entered into on January 1, 2025, between:",
        "Buyer: FinTech Global Corp India Ltd ('Buyer')",
        "Supplier: Vertex Global Technologies Pvt Ltd ('Supplier')",
        "",
        "SECTION 1: TERM AND DURATION",
        "This Agreement shall remain in effect from January 1, 2025, through December 31, 2027.",
        "",
        "SECTION 2: BINDING PRICING TERMS AND SCHEDULE A",
        "2.1 Agreed Unit Pricing: For all procurement orders placed within the term, Supplier covenants that",
        "    the unit price for High-Performance Compute Server Unit shall be fixed at strictly INR 1,000.00 per unit.",
        "2.2 Price Protection: Supplier shall not increase prices during the calendar year 2026 without a prior written",
        "    amendment signed by the Buyer's Chief Financial Officer.",
        "",
        "SECTION 3: INVOICING AND DISCREPANCY RECONCILIATION",
        "3.1 All invoices submitted by Supplier must reference the valid purchase order and adhere strictly to agreed rates.",
        "3.2 In the event that an invoice unit price exceeds the purchase order or contractual price, Buyer reserves the right",
        "    to withhold the discrepancy amount pending formal discrepancy review.",
        "",
        "SECTION 4: PAYMENT TERMS",
        "Payment shall be due within Net 30 days from receipt of a verified invoice."
    ]

    for line in text_blocks:
        if line.startswith("SECTION") or line.startswith("Contract Identifier"):
            c.setFont("Helvetica-Bold", 10)
        else:
            c.setFont("Helvetica", 9)
        c.drawString(50, y, line)
        y -= 18

    c.drawString(50, 70, "Executed by authorized signatories of Buyer and Supplier.")
    c.save()

def generate_all():
    generate_invoice_pdf(DATASETS_DIR / "sample_supplier_invoice.pdf")
    generate_purchase_order_pdf(DATASETS_DIR / "sample_purchase_order.pdf")
    generate_contract_pdf(DATASETS_DIR / "sample_master_contract.pdf")
    print(f"Sample financial PDFs generated successfully in: {DATASETS_DIR}")

if __name__ == "__main__":
    generate_all()
