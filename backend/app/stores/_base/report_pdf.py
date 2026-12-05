"""
Comprehensive Sales & Store Operations PDF Report Generator.
Supports single-day or multi-day ranges, selective checkbox sections,
clean formatted tables with totals, and page numbers ("Page X of Y").
"""
import datetime
import io
from typing import Any, Dict, List, Optional

from .comprehensive_report_service import REPORT_SECTIONS


def _fmt_curr(val: float, sym: str = "Rs. ") -> str:
    return f"{sym}{float(val or 0.0):,.2f}"


def _pdf_currency_symbol(raw_sym: Optional[str]) -> str:
    # Core ReportLab Helvetica lacks the Unicode rupee glyph cleanly on all viewers;
    # keep ASCII-safe "Rs. " for crisp PDF alignment while preserving USD/EUR/etc.
    s = (raw_sym or "").strip()
    if not s or s == "₹":
        return "Rs. "
    return f"{s} "


def _normalize_sections(sections: Optional[List[str]]) -> List[str]:
    if not sections:
        return list(REPORT_SECTIONS)
    cleaned = []
    for s in sections:
        key = str(s or "").strip().lower()
        if key == "all":
            return list(REPORT_SECTIONS)
        if key in REPORT_SECTIONS and key not in cleaned:
            cleaned.append(key)
    return cleaned if cleaned else list(REPORT_SECTIONS)


def generate_comprehensive_report_pdf(
    report: Dict[str, Any],
    selected_sections: Optional[List[str]] = None,
) -> bytes:
    sections_to_render = _normalize_sections(selected_sections)
    store_meta = report.get("store") or {}
    filters = report.get("filters") or {}
    summary = report.get("summary_cards") or {}
    sec_data = report.get("sections") or {}

    store_name = str(store_meta.get("name") or "Tulsi Mart Store")
    sym = _pdf_currency_symbol(store_meta.get("currency_symbol"))
    start_d = str(filters.get("start_date") or "")
    end_d = str(filters.get("end_date") or "")
    date_label = start_d if start_d == end_d else f"{start_d} to {end_d}"

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.pdfgen import canvas
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        class NumberedCanvas(canvas.Canvas):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._saved_page_states = []

            def showPage(self):
                self._saved_page_states.append(dict(self.__dict__))
                self._startPage()

            def save(self):
                num_pages = len(self._saved_page_states)
                for state in self._saved_page_states:
                    self.__dict__.update(state)
                    self._draw_page_footer(num_pages)
                    super().showPage()
                super().save()

            def _draw_page_footer(self, page_count: int):
                self.saveState()
                self.setFont("Helvetica", 8)
                self.setFillColor(colors.HexColor("#64748B"))
                self.drawString(36, 20, f"{store_name} | Report Period: {date_label}")
                self.drawRightString(
                    letter[0] - 36,
                    20,
                    f"Page {self._pageNumber} of {page_count}",
                )
                self.restoreState()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=38,
        )

        styles = getSampleStyleSheet()
        orange_primary = colors.HexColor("#E65100")
        orange_soft = colors.HexColor("#FFF3E0")
        slate_dark = colors.HexColor("#0F172A")
        slate_muted = colors.HexColor("#64748B")
        row_alt = colors.HexColor("#F8FAFC")
        grid_color = colors.HexColor("#E2E8F0")

        title_style = ParagraphStyle(
            "RptTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            textColor=colors.white,
            spaceAfter=2,
        )
        sub_style = ParagraphStyle(
            "RptSub",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            textColor=colors.HexColor("#FFE0B2"),
        )
        h2_style = ParagraphStyle(
            "RptH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=orange_primary,
            spaceBefore=10,
            spaceAfter=5,
        )
        cell_style = ParagraphStyle(
            "RptCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            textColor=slate_dark,
            leading=11,
        )
        cell_bold = ParagraphStyle(
            "RptCellBold",
            parent=cell_style,
            fontName="Helvetica-Bold",
        )
        muted_note = ParagraphStyle(
            "RptNote",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9,
            textColor=slate_muted,
            spaceAfter=6,
        )

        elements = []

        # Branded Banner Header
        gen_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        banner = Table(
            [
                [
                    Paragraph(f"{store_name} - Business & Sales Report", title_style),
                    Paragraph(f"Period: <b>{date_label}</b><br/>Generated: {gen_time}", sub_style),
                ]
            ],
            colWidths=[355, 185],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), orange_primary),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        elements.append(banner)
        elements.append(Spacer(1, 12))

        def styled_table(rows_data: List[List[Any]], col_widths: List[int], has_total: bool = True):
            tbl = Table(rows_data, colWidths=col_widths, repeatRows=1)
            cmds = [
                ("BACKGROUND", (0, 0), (-1, 0), orange_primary),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.4, grid_color),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
            end_alt = len(rows_data) - 1 if has_total else len(rows_data)
            for idx in range(1, end_alt):
                if idx % 2 == 0:
                    cmds.append(("BACKGROUND", (0, idx), (-1, idx), row_alt))
            if has_total and len(rows_data) >= 2:
                cmds.extend(
                    [
                        ("BACKGROUND", (0, -1), (-1, -1), orange_soft),
                        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                        ("TEXTCOLOR", (0, -1), (-1, -1), orange_primary),
                    ]
                )
            tbl.setStyle(TableStyle(cmds))
            return tbl

        # ------------------------------------------------------------------
        # REPORT SUMMARY SECTION
        # ------------------------------------------------------------------
        if "summary" in sections_to_render:
            elements.append(Paragraph("Report Summary", h2_style))
            bills_sec = sec_data.get("bills") or {}
            cust_sec = sec_data.get("customers") or {}
            supp_sec = sec_data.get("suppliers") or {}
            exp_sec = sec_data.get("expenses") or {}
            emp_sec = sec_data.get("employees") or {}
            inv_sec = sec_data.get("inventory") or {}

            summary_rows = [
                ["Metric", "Value", "Metric", "Value"],
                [
                    Paragraph("Date / Range", cell_bold),
                    Paragraph(date_label, cell_style),
                    Paragraph("Total Bills / Sales", cell_bold),
                    Paragraph(
                        f"{bills_sec.get('bill_count', 0)} bills ({_fmt_curr(summary.get('total_sales_revenue', 0), sym)})",
                        cell_style,
                    ),
                ],
                [
                    Paragraph("Total Profit (Net)", cell_bold),
                    Paragraph(_fmt_curr(summary.get("total_profit", 0), sym), cell_style),
                    Paragraph("Pending Customer Due", cell_bold),
                    Paragraph(_fmt_curr(cust_sec.get("pending_payments", 0), sym), cell_style),
                ],
                [
                    Paragraph("Customers (Total / Buyers)", cell_bold),
                    Paragraph(
                        f"{cust_sec.get('total_customers', 0)} / {cust_sec.get('active_buyers_count', 0)} active",
                        cell_style,
                    ),
                    Paragraph("Customer Paid Amount", cell_bold),
                    Paragraph(_fmt_curr(cust_sec.get("paid_payments", 0), sym), cell_style),
                ],
                [
                    Paragraph("Supplier Purchases", cell_bold),
                    Paragraph(_fmt_curr(supp_sec.get("total_purchases", 0), sym), cell_style),
                    Paragraph("Pending Supplier Due", cell_bold),
                    Paragraph(_fmt_curr(supp_sec.get("pending_payments", 0), sym), cell_style),
                ],
                [
                    Paragraph("Store Expenses", cell_bold),
                    Paragraph(
                        f"{_fmt_curr(exp_sec.get('total_expenses', 0), sym)} ({exp_sec.get('expense_count', 0)})",
                        cell_style,
                    ),
                    Paragraph("Employee Salaries Paid", cell_bold),
                    Paragraph(_fmt_curr(emp_sec.get("salaries_paid", 0), sym), cell_style),
                ],
                [
                    Paragraph("Stock Valuation (Cost)", cell_bold),
                    Paragraph(_fmt_curr(inv_sec.get("stock_valuation_cost", 0), sym), cell_style),
                    Paragraph("Incoming Stock Value", cell_bold),
                    Paragraph(_fmt_curr(inv_sec.get("incoming_stock_value", 0), sym), cell_style),
                ],
            ]
            elements.append(styled_table(summary_rows, [130, 140, 130, 140], has_total=False))
            elements.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # DETAILED RECORDS: BILLS
        # ------------------------------------------------------------------
        if "bills" in sections_to_render:
            b_sec = sec_data.get("bills") or {}
            b_items = b_sec.get("items") or []
            elements.append(Paragraph(f"Bills & Payment Details ({b_sec.get('bill_count', 0)} Bills)", h2_style))
            if not b_items:
                elements.append(Paragraph("No bills recorded in this date range.", muted_note))
            else:
                rows = [["Bill No.", "Date", "Customer", "Method", "Status", "Total", "Paid", "Pending"]]
                for item in b_items:
                    rows.append(
                        [
                            Paragraph(str(item.get("bill_number", "")), cell_style),
                            Paragraph(str(item.get("date", "")), cell_style),
                            Paragraph(str(item.get("customer_name", "Walk-in")), cell_style),
                            Paragraph(str(item.get("payment_method", "CASH")), cell_style),
                            Paragraph(str(item.get("payment_status", "")).upper(), cell_style),
                            _fmt_curr(item.get("total_amount", 0), sym),
                            _fmt_curr(item.get("paid_amount", 0), sym),
                            _fmt_curr(item.get("pending_amount", 0), sym),
                        ]
                    )
                rows.append(
                    [
                        "TOTAL",
                        "",
                        f"{b_sec.get('bill_count', 0)} Bills",
                        "",
                        "",
                        _fmt_curr(b_sec.get("total_amount", 0), sym),
                        _fmt_curr(b_sec.get("paid_amount", 0), sym),
                        _fmt_curr(b_sec.get("pending_amount", 0), sym),
                    ]
                )
                elements.append(styled_table(rows, [76, 62, 108, 48, 48, 66, 66, 66]))
                elements.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # DETAILED RECORDS: CUSTOMERS
        # ------------------------------------------------------------------
        if "customers" in sections_to_render:
            c_sec = sec_data.get("customers") or {}
            c_items = c_sec.get("items") or []
            elements.append(
                Paragraph(
                    f"Customer Sales Summary ({c_sec.get('active_buyers_count', 0)} Active Buyers / {c_sec.get('total_customers', 0)} Total)",
                    h2_style,
                )
            )
            if not c_items:
                elements.append(Paragraph("No registered customer purchases in this date range.", muted_note))
            else:
                rows = [["Code", "Customer Name", "Phone", "Bills", "Total Sales", "Paid", "Pending"]]
                for item in c_items:
                    rows.append(
                        [
                            Paragraph(str(item.get("customer_code", "")), cell_style),
                            Paragraph(str(item.get("name", "")), cell_style),
                            Paragraph(str(item.get("phone", "-")), cell_style),
                            str(item.get("bill_count", 0)),
                            _fmt_curr(item.get("total_amount", 0), sym),
                            _fmt_curr(item.get("paid_amount", 0), sym),
                            _fmt_curr(item.get("pending_amount", 0), sym),
                        ]
                    )
                tot_cust_sales = sum(float(i.get("total_amount", 0)) for i in c_items)
                tot_cust_paid = sum(float(i.get("paid_amount", 0)) for i in c_items)
                tot_cust_pend = sum(float(i.get("pending_amount", 0)) for i in c_items)
                rows.append(
                    [
                        "TOTAL",
                        f"{len(c_items)} Customers",
                        "",
                        str(sum(int(i.get("bill_count", 0)) for i in c_items)),
                        _fmt_curr(tot_cust_sales, sym),
                        _fmt_curr(tot_cust_paid, sym),
                        _fmt_curr(tot_cust_pend, sym),
                    ]
                )
                elements.append(styled_table(rows, [68, 138, 76, 40, 74, 72, 72]))
                elements.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # DETAILED RECORDS: SUPPLIERS
        # ------------------------------------------------------------------
        if "suppliers" in sections_to_render:
            s_sec = sec_data.get("suppliers") or {}
            s_items = s_sec.get("items") or []
            elements.append(
                Paragraph(
                    f"Supplier Purchases & Payments ({s_sec.get('total_suppliers', 0)} Suppliers)",
                    h2_style,
                )
            )
            if not s_items:
                elements.append(Paragraph("No supplier purchase orders recorded in this date range.", muted_note))
            else:
                rows = [["Code", "Supplier Name", "Phone", "Orders", "Purchases", "Paid", "Pending"]]
                for item in s_items:
                    rows.append(
                        [
                            Paragraph(str(item.get("supplier_code", "")), cell_style),
                            Paragraph(str(item.get("name", "")), cell_style),
                            Paragraph(str(item.get("phone", "-")), cell_style),
                            str(item.get("order_count", 0)),
                            _fmt_curr(item.get("purchase_amount", 0), sym),
                            _fmt_curr(item.get("paid_amount", 0), sym),
                            _fmt_curr(item.get("pending_amount", 0), sym),
                        ]
                    )
                rows.append(
                    [
                        "TOTAL",
                        f"{len(s_items)} Suppliers",
                        "",
                        str(sum(int(i.get("order_count", 0)) for i in s_items)),
                        _fmt_curr(s_sec.get("total_purchases", 0), sym),
                        _fmt_curr(s_sec.get("payments_made", 0), sym),
                        _fmt_curr(s_sec.get("pending_payments", 0), sym),
                    ]
                )
                elements.append(styled_table(rows, [68, 138, 76, 40, 74, 72, 72]))
                elements.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # DETAILED RECORDS: STORE EXPENSES
        # ------------------------------------------------------------------
        if "expenses" in sections_to_render:
            ex_sec = sec_data.get("expenses") or {}
            ex_items = ex_sec.get("items") or []
            elements.append(Paragraph(f"Store Expenses ({ex_sec.get('expense_count', 0)} Entries)", h2_style))
            if not ex_items:
                elements.append(Paragraph("No store expenses recorded in this date range.", muted_note))
            else:
                rows = [["Code", "Date", "Category", "Method", "Notes", "Amount"]]
                for item in ex_items:
                    rows.append(
                        [
                            Paragraph(str(item.get("expense_code", "")), cell_style),
                            Paragraph(str(item.get("expense_date", "")), cell_style),
                            Paragraph(str(item.get("category", "")), cell_style),
                            Paragraph(str(item.get("payment_method", "CASH")), cell_style),
                            Paragraph(str(item.get("description") or "-"), cell_style),
                            _fmt_curr(item.get("amount", 0), sym),
                        ]
                    )
                rows.append(
                    [
                        "TOTAL",
                        "",
                        f"{ex_sec.get('expense_count', 0)} Expenses",
                        "",
                        "",
                        _fmt_curr(ex_sec.get("total_expenses", 0), sym),
                    ]
                )
                elements.append(styled_table(rows, [74, 68, 102, 62, 152, 82]))
                elements.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # DETAILED RECORDS: EMPLOYEES & SALARIES
        # ------------------------------------------------------------------
        if "employees" in sections_to_render:
            em_sec = sec_data.get("employees") or {}
            em_items = em_sec.get("items") or []
            elements.append(
                Paragraph(
                    f"Employee Salary Details ({em_sec.get('total_employees', 0)} Active Staff)",
                    h2_style,
                )
            )
            if not em_items:
                elements.append(Paragraph("No employee salary entries in this date range.", muted_note))
            else:
                rows = [["Code", "Employee", "Role", "Month", "Status", "Paid Date", "Net Salary"]]
                for item in em_items:
                    rows.append(
                        [
                            Paragraph(str(item.get("employee_code", "")), cell_style),
                            Paragraph(str(item.get("name", "")), cell_style),
                            Paragraph(str(item.get("role", "")), cell_style),
                            Paragraph(str(item.get("salary_month", "")), cell_style),
                            Paragraph(str(item.get("status", "")).upper(), cell_style),
                            Paragraph(str(item.get("payment_date") or "-"), cell_style),
                            _fmt_curr(item.get("net_salary", 0), sym),
                        ]
                    )
                rows.append(
                    [
                        "TOTAL",
                        f"Paid: {_fmt_curr(em_sec.get('salaries_paid', 0), sym)}",
                        f"Pending: {_fmt_curr(em_sec.get('pending_salaries', 0), sym)}",
                        "",
                        "",
                        "",
                        _fmt_curr(float(em_sec.get("salaries_paid", 0)) + float(em_sec.get("pending_salaries", 0)), sym),
                    ]
                )
                elements.append(styled_table(rows, [62, 128, 72, 56, 56, 76, 90]))
                elements.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # DETAILED RECORDS: LOW-STOCK PRODUCTS & INVENTORY SUMMARY
        # ------------------------------------------------------------------
        if "low_stock" in sections_to_render:
            inv_sec = sec_data.get("inventory") or {}
            low_items = inv_sec.get("low_stock_products") or []
            elements.append(
                Paragraph(
                    f"Low-Stock Products & Inventory Valuation ({len(low_items)} Low Stock)",
                    h2_style,
                )
            )
            val_rows = [
                ["Total Active SKUs", "Total Units", "Stock Valuation (Cost)", "Retail Value", "Incoming Stock Value"],
                [
                    str(inv_sec.get("total_products", 0)),
                    str(inv_sec.get("total_units", 0)),
                    _fmt_curr(inv_sec.get("stock_valuation_cost", 0), sym),
                    _fmt_curr(inv_sec.get("stock_valuation_retail", 0), sym),
                    _fmt_curr(inv_sec.get("incoming_stock_value", 0), sym),
                ],
            ]
            elements.append(styled_table(val_rows, [96, 86, 122, 118, 118], has_total=False))
            elements.append(Spacer(1, 6))

            if not low_items:
                elements.append(Paragraph("All active products are above their low-stock thresholds.", muted_note))
            else:
                rows = [["Product ID", "Product Name", "Unit", "Available Qty", "Low-Stock Threshold"]]
                for item in low_items:
                    rows.append(
                        [
                            Paragraph(str(item.get("product_code") or item.get("id") or ""), cell_style),
                            Paragraph(str(item.get("name", "")), cell_style),
                            Paragraph(str(item.get("unit", "pcs")), cell_style),
                            str(item.get("available_stock", 0)),
                            str(item.get("low_stock_qty", 0)),
                        ]
                    )
                elements.append(styled_table(rows, [110, 200, 62, 82, 86], has_total=False))

        doc.build(elements, canvasmaker=NumberedCanvas)
        return buffer.getvalue()
    except ImportError:
        return _build_pure_python_report_pdf(report, sections_to_render, sym, date_label)


def _pdf_esc(val: Any) -> str:
    s = str(val if val is not None else "")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pure_python_report_pdf(
    report: Dict[str, Any],
    sections_to_render: List[str],
    sym: str,
    date_label: str,
) -> bytes:
    """
    Pure-Python multi-page PDF writer producing styled headers, bordered tables,
    totals rows, selective sections, and "Page X of Y" footers without external deps.
    """
    store_meta = report.get("store") or {}
    summary = report.get("summary_cards") or {}
    sec_data = report.get("sections") or {}
    store_name = str(store_meta.get("name") or "Tulsi Mart Store")
    gen_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    page_w, page_h = 612, 792
    margin = 36
    usable_w = page_w - 2 * margin  # 540
    bottom_limit = 54

    pages_cmds: List[List[str]] = [[]]
    y = [page_h - 42]

    def cur() -> List[str]:
        return pages_cmds[-1]

    def new_page():
        pages_cmds.append([])
        y[0] = page_h - 42

    def ensure_space(needed: float):
        if y[0] - needed < bottom_limit:
            new_page()

    def rect_fill(x: float, ry: float, w: float, h: float, r: float, g: float, b: float):
        cur().append(f"q {r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {ry:.1f} {w:.1f} {h:.1f} re f Q")

    def rect_stroke(x: float, ry: float, w: float, h: float):
        cur().append(f"q 0.86 0.89 0.92 RG 0.5 w {x:.1f} {ry:.1f} {w:.1f} {h:.1f} re S Q")

    def text_at(x: float, ty: float, txt: str, size: float = 9.0, bold: bool = False, rgb=(0.06, 0.09, 0.16)):
        font = "/F2" if bold else "/F1"
        r, g, b = rgb
        cur().append(
            f"BT {font} {size:.1f} Tf {r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {ty:.1f} Td ({_pdf_esc(txt)}) Tj ET"
        )

    def section_heading(title: str):
        ensure_space(42)
        y[0] -= 8
        text_at(margin, y[0], title, size=11.5, bold=True, rgb=(0.90, 0.32, 0.00))
        y[0] -= 10

    def empty_note(msg: str):
        ensure_space(18)
        text_at(margin, y[0], msg, size=8.5, bold=False, rgb=(0.40, 0.45, 0.55))
        y[0] -= 16

    def fit_text(txt: str, col_w: float, size: float = 8.0) -> str:
        s = str(txt or "")
        max_chars = max(4, int((col_w - 8) / (size * 0.50)))
        if len(s) > max_chars:
            return s[: max_chars - 2] + ".."
        return s

    def draw_table(
        headers: List[str],
        rows: List[List[str]],
        widths: List[float],
        has_total: bool = True,
    ):
        row_h = 18.0
        hdr_h = 20.0
        ensure_space(hdr_h + row_h + 6)

        def draw_header():
            ry = y[0] - hdr_h
            rect_fill(margin, ry, usable_w, hdr_h, 0.90, 0.32, 0.00)
            cx = margin
            for i, htxt in enumerate(headers):
                text_at(cx + 4, ry + 6, fit_text(htxt, widths[i], 8.2), size=8.2, bold=True, rgb=(1, 1, 1))
                cx += widths[i]
            y[0] = ry

        draw_header()
        for r_idx, row in enumerate(rows):
            if y[0] - row_h < bottom_limit:
                new_page()
                draw_header()
            is_tot = has_total and (r_idx == len(rows) - 1)
            ry = y[0] - row_h
            if is_tot:
                rect_fill(margin, ry, usable_w, row_h, 1.00, 0.95, 0.88)
            elif r_idx % 2 == 1:
                rect_fill(margin, ry, usable_w, row_h, 0.97, 0.98, 0.99)
            rect_stroke(margin, ry, usable_w, row_h)
            cx = margin
            for c_idx, cell in enumerate(row):
                col_rgb = (0.90, 0.32, 0.00) if is_tot else (0.06, 0.09, 0.16)
                text_at(
                    cx + 4,
                    ry + 5.5,
                    fit_text(cell, widths[c_idx], 8.0),
                    size=8.0,
                    bold=is_tot,
                    rgb=col_rgb,
                )
                cx += widths[c_idx]
            y[0] = ry
        y[0] -= 8

    # Top Orange Banner
    banner_h = 44.0
    by = y[0] - banner_h
    rect_fill(margin, by, usable_w, banner_h, 0.90, 0.32, 0.00)
    text_at(margin + 12, by + 25, f"{store_name} - Business & Sales Report", size=14.0, bold=True, rgb=(1, 1, 1))
    text_at(margin + 12, by + 9, f"Period: {date_label}   |   Generated: {gen_time}", size=8.8, bold=False, rgb=(1, 0.93, 0.85))
    y[0] = by - 12

    if "summary" in sections_to_render:
        b_sec = sec_data.get("bills") or {}
        c_sec = sec_data.get("customers") or {}
        s_sec = sec_data.get("suppliers") or {}
        e_sec = sec_data.get("expenses") or {}
        emp_sec = sec_data.get("employees") or {}
        inv_sec = sec_data.get("inventory") or {}
        section_heading("Report Summary")
        draw_table(
            ["Metric", "Value", "Metric", "Value"],
            [
                ["Date / Range", date_label, "Total Bills / Sales", f"{b_sec.get('bill_count', 0)} ({_fmt_curr(summary.get('total_sales_revenue', 0), sym)})"],
                ["Total Profit (Net)", _fmt_curr(summary.get("total_profit", 0), sym), "Pending Customer Due", _fmt_curr(c_sec.get("pending_payments", 0), sym)],
                ["Customers (Tot / Act)", f"{c_sec.get('total_customers', 0)} / {c_sec.get('active_buyers_count', 0)}", "Customer Paid Amount", _fmt_curr(c_sec.get("paid_payments", 0), sym)],
                ["Supplier Purchases", _fmt_curr(s_sec.get("total_purchases", 0), sym), "Pending Supplier Due", _fmt_curr(s_sec.get("pending_payments", 0), sym)],
                ["Store Expenses", f"{_fmt_curr(e_sec.get('total_expenses', 0), sym)} ({e_sec.get('expense_count', 0)})", "Salaries Paid", _fmt_curr(emp_sec.get("salaries_paid", 0), sym)],
                ["Stock Valuation (Cost)", _fmt_curr(inv_sec.get("stock_valuation_cost", 0), sym), "Incoming Stock Value", _fmt_curr(inv_sec.get("incoming_stock_value", 0), sym)],
            ],
            [130, 140, 130, 140],
            has_total=False,
        )

    if "bills" in sections_to_render:
        b_sec = sec_data.get("bills") or {}
        b_items = b_sec.get("items") or []
        section_heading(f"Bills & Payment Details ({b_sec.get('bill_count', 0)} Bills)")
        if not b_items:
            empty_note("No bills recorded in this date range.")
        else:
            rows = [
                [
                    str(it.get("bill_number", "")),
                    str(it.get("date", "")),
                    str(it.get("customer_name", "Walk-in")),
                    str(it.get("payment_method", "CASH")),
                    str(it.get("payment_status", "")).upper(),
                    _fmt_curr(it.get("total_amount", 0), sym),
                    _fmt_curr(it.get("paid_amount", 0), sym),
                    _fmt_curr(it.get("pending_amount", 0), sym),
                ]
                for it in b_items
            ]
            rows.append(
                [
                    "TOTAL",
                    "",
                    f"{b_sec.get('bill_count', 0)} Bills",
                    "",
                    "",
                    _fmt_curr(b_sec.get("total_amount", 0), sym),
                    _fmt_curr(b_sec.get("paid_amount", 0), sym),
                    _fmt_curr(b_sec.get("pending_amount", 0), sym),
                ]
            )
            draw_table(["Bill No.", "Date", "Customer", "Method", "Status", "Total", "Paid", "Pending"], rows, [76, 62, 108, 48, 48, 66, 66, 66])

    if "customers" in sections_to_render:
        c_sec = sec_data.get("customers") or {}
        c_items = c_sec.get("items") or []
        section_heading(f"Customer Sales Summary ({c_sec.get('active_buyers_count', 0)} Active / {c_sec.get('total_customers', 0)} Total)")
        if not c_items:
            empty_note("No registered customer purchases in this date range.")
        else:
            rows = [
                [
                    str(it.get("customer_code", "")),
                    str(it.get("name", "")),
                    str(it.get("phone", "-")),
                    str(it.get("bill_count", 0)),
                    _fmt_curr(it.get("total_amount", 0), sym),
                    _fmt_curr(it.get("paid_amount", 0), sym),
                    _fmt_curr(it.get("pending_amount", 0), sym),
                ]
                for it in c_items
            ]
            rows.append(
                [
                    "TOTAL",
                    f"{len(c_items)} Customers",
                    "",
                    str(sum(int(i.get("bill_count", 0)) for i in c_items)),
                    _fmt_curr(sum(float(i.get("total_amount", 0)) for i in c_items), sym),
                    _fmt_curr(sum(float(i.get("paid_amount", 0)) for i in c_items), sym),
                    _fmt_curr(sum(float(i.get("pending_amount", 0)) for i in c_items), sym),
                ]
            )
            draw_table(["Code", "Customer Name", "Phone", "Bills", "Total Sales", "Paid", "Pending"], rows, [68, 138, 76, 40, 74, 72, 72])

    if "suppliers" in sections_to_render:
        s_sec = sec_data.get("suppliers") or {}
        s_items = s_sec.get("items") or []
        section_heading(f"Supplier Purchases & Payments ({s_sec.get('total_suppliers', 0)} Suppliers)")
        if not s_items:
            empty_note("No supplier purchase orders recorded in this date range.")
        else:
            rows = [
                [
                    str(it.get("supplier_code", "")),
                    str(it.get("name", "")),
                    str(it.get("phone", "-")),
                    str(it.get("order_count", 0)),
                    _fmt_curr(it.get("purchase_amount", 0), sym),
                    _fmt_curr(it.get("paid_amount", 0), sym),
                    _fmt_curr(it.get("pending_amount", 0), sym),
                ]
                for it in s_items
            ]
            rows.append(
                [
                    "TOTAL",
                    f"{len(s_items)} Suppliers",
                    "",
                    str(sum(int(i.get("order_count", 0)) for i in s_items)),
                    _fmt_curr(s_sec.get("total_purchases", 0), sym),
                    _fmt_curr(s_sec.get("payments_made", 0), sym),
                    _fmt_curr(s_sec.get("pending_payments", 0), sym),
                ]
            )
            draw_table(["Code", "Supplier Name", "Phone", "Orders", "Purchases", "Paid", "Pending"], rows, [68, 138, 76, 40, 74, 72, 72])

    if "expenses" in sections_to_render:
        ex_sec = sec_data.get("expenses") or {}
        ex_items = ex_sec.get("items") or []
        section_heading(f"Store Expenses ({ex_sec.get('expense_count', 0)} Entries)")
        if not ex_items:
            empty_note("No store expenses recorded in this date range.")
        else:
            rows = [
                [
                    str(it.get("expense_code", "")),
                    str(it.get("expense_date", "")),
                    str(it.get("category", "")),
                    str(it.get("payment_method", "CASH")),
                    str(it.get("description") or "-"),
                    _fmt_curr(it.get("amount", 0), sym),
                ]
                for it in ex_items
            ]
            rows.append(["TOTAL", "", f"{ex_sec.get('expense_count', 0)} Expenses", "", "", _fmt_curr(ex_sec.get("total_expenses", 0), sym)])
            draw_table(["Code", "Date", "Category", "Method", "Notes", "Amount"], rows, [74, 68, 102, 62, 152, 82])

    if "employees" in sections_to_render:
        em_sec = sec_data.get("employees") or {}
        em_items = em_sec.get("items") or []
        section_heading(f"Employee Salary Details ({em_sec.get('total_employees', 0)} Active Staff)")
        if not em_items:
            empty_note("No employee salary entries in this date range.")
        else:
            rows = [
                [
                    str(it.get("employee_code", "")),
                    str(it.get("name", "")),
                    str(it.get("role", "")),
                    str(it.get("salary_month", "")),
                    str(it.get("status", "")).upper(),
                    str(it.get("payment_date") or "-"),
                    _fmt_curr(it.get("net_salary", 0), sym),
                ]
                for it in em_items
            ]
            tot_sal = float(em_sec.get("salaries_paid", 0)) + float(em_sec.get("pending_salaries", 0))
            rows.append(
                [
                    "TOTAL",
                    f"Paid: {_fmt_curr(em_sec.get('salaries_paid', 0), sym)}",
                    f"Pend: {_fmt_curr(em_sec.get('pending_salaries', 0), sym)}",
                    "",
                    "",
                    "",
                    _fmt_curr(tot_sal, sym),
                ]
            )
            draw_table(["Code", "Employee", "Role", "Month", "Status", "Paid Date", "Net Salary"], rows, [62, 128, 72, 56, 56, 76, 90])

    if "low_stock" in sections_to_render:
        inv_sec = sec_data.get("inventory") or {}
        low_items = inv_sec.get("low_stock_products") or []
        section_heading(f"Low-Stock Products & Inventory Valuation ({len(low_items)} Low Stock)")
        draw_table(
            ["Total SKUs", "Total Units", "Stock Value (Cost)", "Retail Value", "Incoming PO Value"],
            [[
                str(inv_sec.get("total_products", 0)),
                str(inv_sec.get("total_units", 0)),
                _fmt_curr(inv_sec.get("stock_valuation_cost", 0), sym),
                _fmt_curr(inv_sec.get("stock_valuation_retail", 0), sym),
                _fmt_curr(inv_sec.get("incoming_stock_value", 0), sym),
            ]],
            [96, 86, 122, 118, 118],
            has_total=False,
        )
        if not low_items:
            empty_note("All active products are above their low-stock thresholds.")
        else:
            rows = [
                [
                    str(it.get("product_code") or it.get("id") or ""),
                    str(it.get("name", "")),
                    str(it.get("unit", "pcs")),
                    str(it.get("available_stock", 0)),
                    str(it.get("low_stock_qty", 0)),
                ]
                for it in low_items
            ]
            draw_table(["Product ID", "Product Name", "Unit", "Available Qty", "Threshold"], rows, [110, 200, 62, 82, 86], has_total=False)

    # Stamp footers ("Page X of Y") across all generated pages & assemble valid PDF bytes
    total_pages = len(pages_cmds)
    for idx, cmds in enumerate(pages_cmds):
        pnum = idx + 1
        cmds.append(
            f"BT /F1 8.0 Tf 0.40 0.45 0.55 rg {margin:.1f} 20.0 Td ({_pdf_esc(f'{store_name} | Period: {date_label}')}) Tj ET"
        )
        page_lbl = f"Page {pnum} of {total_pages}"
        cmds.append(
            f"BT /F1 8.0 Tf 0.40 0.45 0.55 rg {page_w - margin - len(page_lbl) * 4.2:.1f} 20.0 Td ({_pdf_esc(page_lbl)}) Tj ET"
        )

    objects: List[bytes] = []
    # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold, then pairs of (Page, ContentStream)
    page_obj_ids = []
    for idx in range(total_pages):
        page_obj_ids.append(5 + idx * 2)

    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(f"2 0 obj << /Type /Pages /Kids [{kids_str}] /Count {total_pages} >> endobj\n".encode("latin-1"))
    objects.append(b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objects.append(b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n")

    for idx, cmds in enumerate(pages_cmds):
        p_id = 5 + idx * 2
        c_id = p_id + 1
        stream_bytes = "\n".join(cmds).encode("latin-1", errors="replace")
        objects.append(
            f"{p_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w} {page_h}] "
            f"/Contents {c_id} 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >> endobj\n".encode("latin-1")
        )
        objects.append(
            f"{c_id} 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream endobj\n"
        )

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1"))
    return bytes(out)
