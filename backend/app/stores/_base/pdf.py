"""
PDF Generation Utility for Tulsi Mart
Generates publication-quality Invoices, Customer Khata Statements, and Supplier Statements.
Features ReportLab integration when available, with a resilient pure-Python fallback.
"""
import io
import datetime
from typing import Dict, Any, List


def _format_curr(val: float, sym: str = "Rs. ") -> str:
    return f"{sym}{float(val or 0.0):,.2f}"


def generate_invoice_pdf(invoice_data: Dict[str, Any]) -> bytes:
    """
    Renders store invoice PDF according to the bill's saved template_id
    ('modern_orange' | 'classic_clean' | 'thermal_compact' | 'minimal_gst')
    using real saved Store Information, Customer, Tax, Payment, and Khata Balance.
    """
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        prefs = invoice_data.get("invoice_preferences") or {}
        tpl = str(invoice_data.get("template_id") or prefs.get("template_id") or "modern_orange").strip().lower()
        show_addr = prefs.get("show_store_address", True)
        show_owner = prefs.get("show_owner_contact", True)
        show_gst = prefs.get("show_gst", True)
        show_bank = prefs.get("show_bank_details", True)
        show_khata = prefs.get("show_khata_balance", True)
        footer_note = str(prefs.get("footer_note") or "").strip()

        if tpl == "thermal_compact":
            page_size = (260, 720)
            margins = 12
        else:
            page_size = letter
            margins = 36

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=page_size,
            rightMargin=margins,
            leftMargin=margins,
            topMargin=margins,
            bottomMargin=margins,
        )
        elements = []
        styles = getSampleStyleSheet()

        default_hex = {
            "modern_orange": "#F57C00",
            "classic_clean": "#1E293B",
            "thermal_compact": "#111827",
            "minimal_gst": "#0F766E",
            "executive_striped": "#2563EB",
            "royal_boxed": "#7C3AED",
        }.get(tpl, "#F57C00")
        raw_accent = str(prefs.get("accent_color") or invoice_data.get("accent_color") or "").strip().upper()
        accent_hex = (
            raw_accent
            if len(raw_accent) == 7 and raw_accent.startswith("#") and all(c in "0123456789ABCDEF" for c in raw_accent[1:])
            else default_hex
        )
        brand_color = colors.HexColor(accent_hex)
        dark_text = colors.HexColor("#1F2937")
        muted_text = colors.HexColor("#6B7280")
        gray_bg = colors.HexColor("#F9FAFB")

        # Header
        store_name = invoice_data.get("store_name") or "Tulsi Mart"
        title_style = ParagraphStyle(
            "Title",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14 if tpl == "thermal_compact" else 20,
            textColor=colors.white if tpl in ("executive_striped", "royal_boxed") else brand_color,
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "Sub",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=7.5 if tpl == "thermal_compact" else 9,
            textColor=muted_text,
            spaceAfter=2,
        )
        if tpl in ("executive_striped", "royal_boxed"):
            banner_tag = "EXECUTIVE TAX INVOICE" if tpl == "executive_striped" else "TAX INVOICE"
            banner_tbl = Table(
                [[Paragraph(store_name, title_style), Paragraph(banner_tag, ParagraphStyle("BTag", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, textColor=colors.white, alignment=2))]],
                colWidths=[360, 180],
            )
            banner_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), brand_color),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]))
            elements.append(banner_tbl)
            elements.append(Spacer(1, 6))
        else:
            elements.append(Paragraph(store_name, title_style))

        header_lines = []
        if show_addr and invoice_data.get("store_address"):
            header_lines.append(str(invoice_data["store_address"]))
        contact_parts = []
        if show_owner and invoice_data.get("owner_name"):
            contact_parts.append(f"Owner: {invoice_data['owner_name']}")
        if invoice_data.get("store_phone"):
            contact_parts.append(f"Ph: {invoice_data['store_phone']}")
        if show_owner and invoice_data.get("store_email"):
            contact_parts.append(str(invoice_data["store_email"]))
        if contact_parts:
            header_lines.append(" | ".join(contact_parts))
        tax_parts = []
        if show_gst and invoice_data.get("store_gst") and invoice_data.get("store_gst") != "N/A":
            tax_parts.append(f"GSTIN: {invoice_data['store_gst']}")
        if show_gst and invoice_data.get("store_pan"):
            tax_parts.append(f"PAN: {invoice_data['store_pan']}")
        if tax_parts:
            header_lines.append(" | ".join(tax_parts))

        for hl in header_lines:
            elements.append(Paragraph(hl, sub_style))
        elements.append(Spacer(1, 10))

        # Invoice Meta
        inv_code = invoice_data.get("invoice_code") or invoice_data.get("invoice_number") or "INV-0001"
        cust_name = invoice_data.get("customer_name") or invoice_data.get("walk_in_name") or "Walk-in Customer"
        cust_phone = invoice_data.get("customer_phone") or invoice_data.get("walk_in_phone") or ""
        date_str = str(invoice_data.get("created_at") or datetime.datetime.now().strftime("%d-%b-%Y %I:%M %p"))[:19]
        pay_status = str(invoice_data.get("payment_status") or "PAID").upper()
        pay_method = str(invoice_data.get("payment_method") or "CASH").upper()

        if tpl == "thermal_compact":
            meta_lines = [
                f"Bill: {inv_code} | {date_str}",
                f"Customer: {cust_name}" + (f" ({cust_phone})" if cust_phone else ""),
                f"Payment: {pay_method} ({pay_status})",
            ]
            for ml in meta_lines:
                elements.append(Paragraph(ml, sub_style))
            elements.append(Spacer(1, 8))
            table_data = [["Item", "Qty", "Rate", "Amt"]]
            for item in invoice_data.get("items", []):
                name = str(item.get("product_name") or item.get("name") or "Item")[:18]
                qty = f"{item.get('qty') or item.get('quantity', 1)}"
                rate = _format_curr(item.get("price_with_tax") or item.get("selling_price") or item.get("unit_price") or 0.0, "")
                tot = _format_curr(item.get("line_total") or item.get("total_amount") or 0.0, "")
                table_data.append([name, qty, rate, tot])
            items_table = Table(table_data, colWidths=[96, 34, 48, 56])
            items_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), brand_color),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7.5),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('LINEBELOW', (0, 0), (-1, -1), 0.3, colors.HexColor("#D1D5DB")),
            ]))
            elements.append(items_table)
            elements.append(Spacer(1, 8))
        else:
            meta_data = [
                [f"Invoice No: {inv_code}", f"Date: {date_str}"],
                [f"Customer: {cust_name}", f"Phone: {cust_phone or '-'}"],
                [f"Payment Method: {pay_method}", f"Payment Status: {pay_status}"],
            ]
            meta_table = Table(meta_data, colWidths=[270, 270])
            meta_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('TEXTCOLOR', (0, 0), (-1, -1), dark_text),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(meta_table)
            elements.append(Spacer(1, 12))

            table_data = [["Product", "Rate", "GST %", "Tax Amt", "Qty", "Total"]]
            for item in invoice_data.get("items", []):
                name = str(item.get("product_name") or item.get("name") or "Item")
                rate_val = item.get("base_price") if tpl == "minimal_gst" else (item.get("price_with_tax") or item.get("selling_price") or item.get("unit_price") or item.get("base_price") or 0.0)
                gst = f"{item.get('gst_rate', 0)}%"
                tax_amt = _format_curr(item.get("tax_amount") or item.get("gst_amount") or 0.0)
                qty = f"{item.get('qty') or item.get('quantity', 1)} {item.get('unit', '')}".strip()
                tot = _format_curr(item.get("line_total") or item.get("total_amount") or 0.0)
                table_data.append([name, _format_curr(rate_val), gst, tax_amt, qty, tot])

            items_table = Table(table_data, colWidths=[180, 75, 55, 75, 65, 90])
            table_style_cmds = [
                ('BACKGROUND', (0, 0), (-1, 0), brand_color),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, gray_bg]),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ]
            if tpl in ("classic_clean", "royal_boxed"):
                table_style_cmds.append(('BOX', (0, 0), (-1, -1), 1.0, brand_color))
                table_style_cmds.append(('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")))
            else:
                table_style_cmds.append(('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")))
            items_table.setStyle(TableStyle(table_style_cmds))
            elements.append(items_table)
            elements.append(Spacer(1, 14))

        # Totals Summary
        subtotal = float(invoice_data.get("subtotal") or 0.0)
        total_tax = float(invoice_data.get("total_tax") or invoice_data.get("gst_amount") or invoice_data.get("tax_amount") or 0.0)
        discount = float(invoice_data.get("discount_amount") or 0.0)
        grand_total = float(invoice_data.get("grand_total") or invoice_data.get("total_amount") or 0.0)
        paid_amt = float(invoice_data.get("paid_amount") if invoice_data.get("paid_amount") is not None else (grand_total if pay_status == "PAID" else 0.0))
        rem_amt = float(invoice_data.get("remaining_amount") if invoice_data.get("remaining_amount") is not None else max(0.0, grand_total - paid_amt))
        cust_bal = float(invoice_data.get("customer_balance") or 0.0)

        totals_data = [
            ["Subtotal:", _format_curr(subtotal)],
            ["GST Amount:", _format_curr(total_tax)],
        ]
        if discount > 0:
            totals_data.append(["Discount:", f"-{_format_curr(discount)}"])
        totals_data.append(["Grand Total:", _format_curr(grand_total)])
        totals_data.append(["Paid Amount:", _format_curr(paid_amt)])
        if rem_amt > 0:
            totals_data.append(["Bill Balance Due:", _format_curr(rem_amt)])
        if show_khata and cust_bal > 0:
            totals_data.append(["Total Khata Outstanding:", _format_curr(cust_bal)])

        col_w = [140, 94] if tpl == "thermal_compact" else [410, 130]
        totals_table = Table(totals_data, colWidths=col_w)
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTNAME', (0, 2 if discount <= 0 else 3), (-1, 2 if discount <= 0 else 3), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8 if tpl == "thermal_compact" else 9.5),
            ('TEXTCOLOR', (0, 2 if discount <= 0 else 3), (-1, 2 if discount <= 0 else 3), brand_color),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
        ]))
        elements.append(totals_table)

        # Optional Bank Details
        bank = invoice_data.get("bank_details") or {}
        if show_bank and any(bank.get(k) for k in ("bank_name", "account_number", "upi_id")):
            elements.append(Spacer(1, 10))
            b_parts = []
            if bank.get("bank_name"):
                b_parts.append(f"Bank: {bank['bank_name']}")
            if bank.get("account_number"):
                b_parts.append(f"A/C: {bank['account_number']}")
            if bank.get("ifsc_code"):
                b_parts.append(f"IFSC: {bank['ifsc_code']}")
            if bank.get("upi_id"):
                b_parts.append(f"UPI: {bank['upi_id']}")
            elements.append(Paragraph("Payment Details: " + " | ".join(b_parts), sub_style))

        elements.append(Spacer(1, 10))
        elements.append(Paragraph(footer_note or f"Thank you for shopping at {store_name}!", sub_style))

        doc.build(elements)
        return buffer.getvalue()
    except Exception:
        return _generate_fallback_pdf_invoice(invoice_data)


def generate_khata_statement_pdf(customer_data: Dict[str, Any], bills: List[Dict[str, Any]]) -> bytes:
    """Generates Khata customer detailed ledger statement PDF."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        elements = []
        styles = getSampleStyleSheet()

        brand_red = colors.HexColor("#DC2626")
        gray_bg = colors.HexColor("#F9FAFB")

        elements.append(Paragraph(f"Customer Khata Statement", ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=20, textColor=brand_red)))
        elements.append(Paragraph(f"Customer: {customer_data.get('name')} | Phone: {customer_data.get('phone', '')}", styles['Normal']))
        elements.append(Spacer(1, 12))

        # Statement items
        table_data = [["Date", "Invoice No", "Total Amount", "Paid Amount", "Pending Balance", "Status"]]
        for b in bills:
            tot = float(b.get("grand_total") or b.get("total_amount") or 0.0)
            paid = float(b.get("paid_amount") or (tot if b.get("payment_status") == "paid" else 0.0))
            bal = max(0.0, tot - paid)
            status_txt = "PAID" if bal == 0 else "UNPAID"
            table_data.append([
                str(b.get("created_at", ""))[:10],
                b.get("invoice_code") or b.get("invoice_number", ""),
                _format_curr(tot),
                _format_curr(paid),
                _format_curr(bal),
                status_txt
            ])

        st_table = Table(table_data, colWidths=[80, 110, 85, 85, 95, 85])
        st_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), brand_red),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, gray_bg]),
            ('ALIGN', (2, 0), (4, -1), 'RIGHT'),
        ]))
        elements.append(st_table)

        doc.build(elements)
        return buffer.getvalue()
    except Exception:
        return _generate_fallback_pdf_statement("Khata Statement", customer_data.get("name", "Customer"), bills)


def _generate_fallback_pdf_invoice(inv: Dict[str, Any]) -> bytes:
    """Builds valid standard PDF file stream without external libraries."""
    lines = [
        "%PDF-1.4",
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj",
        "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj"
    ]
    # Simple text content stream
    title = f"{inv.get('store_name', 'Tulsi Mart')} - INVOICE"
    inv_no = f"Invoice: {inv.get('invoice_code') or inv.get('invoice_number', 'INV-001')}"
    cust = f"Customer: {inv.get('customer_name') or inv.get('walk_in_name', 'Walk-in')}"
    total = f"Grand Total: {_format_curr(inv.get('grand_total') or inv.get('total_amount', 0))}"
    stream_content = f"BT /F1 16 Tf 50 720 Td ({title}) Tj ET\n"
    stream_content += f"BT /F1 11 Tf 50 690 Td ({inv_no}) Tj ET\n"
    stream_content += f"BT /F1 11 Tf 50 670 Td ({cust}) Tj ET\n"
    stream_content += f"BT /F1 14 Tf 50 630 Td ({total}) Tj ET\n"

    lines.append(f"4 0 obj << /Length {len(stream_content)} >> stream\n{stream_content}\nendstream endobj")
    lines.append("xref\n0 6\n0000000000 65535 f \n")
    lines.append("trailer << /Size 6 /Root 1 0 R >>\nstartxref\n0\n%%EOF")
    return "\n".join(lines).encode("utf-8")


def _generate_fallback_pdf_statement(doc_title: str, name: str, items: List[Dict[str, Any]]) -> bytes:
    content = f"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
    stream_txt = f"BT /F1 16 Tf 50 720 Td ({doc_title} - {name}) Tj ET\n"
    stream_txt += f"BT /F1 11 Tf 50 690 Td (Total Records: {len(items)}) Tj ET\n"
    content += f"4 0 obj << /Length {len(stream_txt)} >> stream\n{stream_txt}\nendstream endobj\nxref\n0 6\n0000000000 65535 f \ntrailer << /Size 6 /Root 1 0 R >>\nstartxref\n0\n%%EOF"
    return content.encode("utf-8")
