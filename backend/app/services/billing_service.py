import datetime
from typing import List, Optional, Tuple, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from ..models.invoice import Invoice, InvoiceItem
from ..models.product import Product, ProductInventory
from ..models.inventory import Inventory, ProductStock
from ..models.partner import Customer, DebitCustomer
from ..models.ledger import CustomerLedger, StockMovementRecord, InvoicePayment
from ..models.store import Store, StoreInvoicePreference
from ..models.user import User
from ..services.prefix_service import PrefixService
from ..services.cache_service import CacheService
from ..schemas.invoice_schema import InvoiceCreate


_PAYMENT_METHOD_ALIASES = {
    "CASH": "CASH",
    "UPI": "UPI",
    "UPI / QR": "UPI",
    "CARD": "CARD",
    "CREDIT/DEBIT CARD": "CARD",
    "CREDIT_DEBIT_CARD": "CARD",
    "DEBIT / CREDIT CARD": "CARD",
    "KHATA": "KHATA",
    "DEBIT": "KHATA",
    "DEBIT (KHATA)": "KHATA",
    "DEBIT_CUSTOMER": "KHATA",
    "STORE KHATA (CREDIT)": "KHATA",
    "CREDIT": "KHATA",
}


def normalize_payment_method(raw: Optional[str]) -> str:
    key = (raw or "CASH").strip().upper()
    if key in _PAYMENT_METHOD_ALIASES:
        return _PAYMENT_METHOD_ALIASES[key]
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported payment method. Choose Cash, UPI, Credit/Debit Card, or Debit (Khata).",
    )


class BillingService:
    """
    High-performance, transaction-safe billing service:
    - Calculates GST according to Indian GST standards (Inclusive / Exclusive)
    - Supports Walk-in Customers and Khata Credit Customers
    - Allows bill-time custom unit prices without modifying master catalog prices
    - Performs atomic stock deduction with concurrency safeguards
    - Synchronizes customer Khata ledgers and generates compliant invoice sequences
    """

    @classmethod
    def calculate_gst_breakdown(cls, total_selling_price: float, gst_rate: float) -> Tuple[float, float]:
        """
        Calculates taxable base amount and total GST amount from GST-inclusive selling price:
        Taxable Amount = Selling Price / (1 + GST Rate / 100)
        GST Amount = Selling Price - Taxable Amount
        """
        if gst_rate <= 0:
            return round(total_selling_price, 2), 0.0
        taxable = total_selling_price / (1.0 + (gst_rate / 100.0))
        gst = total_selling_price - taxable
        return round(taxable, 2), round(gst, 2)

    @classmethod
    def make_bill(
        cls,
        db: Session,
        store: Store,
        user: User,
        data: InvoiceCreate
    ) -> Dict[str, Any]:
        """
        Generates and saves customer bill in a single atomic database transaction.
        """
        if not data.items:
            raise HTTPException(status_code=400, detail="Cannot generate bill with empty item list.")

        payment_method = normalize_payment_method(data.payment_method)

        # Idempotent duplicate-bill protection
        idem_key = (getattr(data, "idempotency_key", None) or "").strip()
        if idem_key:
            existing_inv = db.query(Invoice).filter(
                Invoice.store_id == store.id,
                Invoice.notes.contains(f"[IDEM:{idem_key}]")
            ).first()
            if existing_inv:
                return cls.get_invoice_detail(db, store.id, existing_inv.id)

        # 2. Check Customer & Khata status
        customer = None
        if data.customer_id:
            customer = db.query(Customer).filter(
                Customer.id == data.customer_id,
                Customer.store_id == store.id,
                Customer.is_active == True,
            ).with_for_update().first()
            if not customer:
                raise HTTPException(status_code=404, detail="Selected customer not found in your store.")

        if payment_method == "KHATA" and not customer:
            raise HTTPException(
                status_code=400,
                detail="Debit (Khata) billing requires selecting an existing customer."
            )

        # 1. Generate unique invoice number
        invoice_number = PrefixService.generate_id(db, store.id, "invoice")

        customer_name = customer.name if customer else (data.customer_name or "Walk-in Customer")
        customer_phone = customer.phone if customer else (data.customer_phone or "")

        # 3. Process items and calculate totals
        total_taxable = 0.0
        total_gst = 0.0
        subtotal = 0.0
        processed_items = []

        for item_data in data.items:
            product = db.query(Product).filter(
                Product.id == item_data.product_id,
                Product.store_id == store.id,
                Product.is_active == True,
            ).with_for_update().first()

            if not product:
                raise HTTPException(status_code=404, detail=f"Product '{item_data.product_id}' not found.")

            # Validate and decrement stock across stock tables
            inv_rec = db.query(ProductInventory).filter(
                ProductInventory.product_id == product.id
            ).first()
            prod_stock = db.query(ProductStock).filter(
                ProductStock.store_id == store.id,
                ProductStock.product_id == product.id
            ).first()
            current_qty = float(
                product.current_stock
                if product.current_stock is not None
                else (inv_rec.current_stock if inv_rec else (prod_stock.quantity if prod_stock else 0.0))
            )
            if current_qty <= 0 or current_qty < item_data.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for '{product.name}'. Available: {current_qty}, Requested: {item_data.quantity}"
                )

            # Atomic Stock update on Product & synchronized inventory tables
            new_qty = max(0.0, round(current_qty - item_data.quantity, 4))
            product.current_stock = new_qty
            if inv_rec is not None:
                inv_rec.current_stock = new_qty
                inv_rec.last_stock_update = datetime.datetime.now(datetime.timezone.utc)
            if prod_stock is not None:
                prod_stock.quantity = new_qty

            # Update Inventory table
            inv = db.query(Inventory).filter(
                Inventory.store_id == store.id,
                Inventory.product_id == product.id
            ).first()
            if inv:
                inv.quantity = new_qty

            # Record stock movement audit log
            movement = StockMovementRecord(
                store_id=store.id,
                product_id=product.id,
                adjustment_type="SALE",
                quantity=item_data.quantity,
                reason=f"Invoice #{invoice_number} sold to {customer_name}",
                adjusted_by=user.id
            )
            db.add(movement)

            # Calculate item line totals
            line_total = round(item_data.quantity * item_data.selling_price, 2)
            subtotal += line_total
            item_gst = item_data.gst_rate if item_data.gst_rate is not None else (
                float(product.pricing.gst_rate) if getattr(product, "pricing", None) and product.pricing.gst_rate else 0.0
            )
            taxable, gst = cls.calculate_gst_breakdown(line_total, item_gst)
            total_taxable += taxable
            total_gst += gst

            processed_items.append({
                "product_id": str(product.id),
                "product_name": product.name,
                "quantity": item_data.quantity,
                "unit": item_data.unit or product.unit or "Piece",
                "selling_price": item_data.selling_price,
                "gst_rate": item_gst,
                "taxable_amount": taxable,
                "gst_amount": gst,
                "total_amount": line_total
            })

        # Apply discount
        discount = min(float(data.discount_amount or 0.0), subtotal)
        grand_total = round(max(0.0, subtotal - discount), 2)

        # Payment logic:
        # - Debit (Khata): force paid_amount = 0.0, entire grand_total becomes outstanding, status = UNPAID
        # - Cash / UPI / Card: mark PAID when full amount received (defaults to full amount if omitted)
        if payment_method == "KHATA":
            paid_amount = 0.0
            pending_amount = grand_total
            payment_status = "UNPAID"
            eff_cust_type = "KHATA"
        else:
            eff_cust_type = "WALK_IN" if not customer else (data.customer_type or "WALK_IN").upper()
            raw_paid = grand_total if data.paid_amount is None else float(data.paid_amount)
            paid_amount = round(min(grand_total, max(0.0, raw_paid)), 2)
            pending_amount = round(max(0.0, grand_total - paid_amount), 2)
            if paid_amount >= grand_total:
                payment_status = "PAID"
            elif paid_amount > 0:
                payment_status = "PARTIAL"
            else:
                payment_status = "UNPAID"

        # Resolve store invoice template preference for newly created bill
        pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store.id).first()
        tpl_id = (getattr(data, "template_id", None) or "").strip() or (pref.template_id if pref and pref.template_id else "modern_orange")

        note_parts = [f"TYPE:{eff_cust_type}", f"Customer: {customer_name}", f"[TPL:{tpl_id}]"]
        if data.notes:
            note_parts.append(data.notes.strip())
        if idem_key:
            note_parts.append(f"[IDEM:{idem_key}]")

        # 4. Save Invoice
        invoice = Invoice(
            store_id=store.id,
            customer_id=customer.id if customer else None,
            invoice_number=invoice_number,
            invoice_date=datetime.datetime.now(datetime.timezone.utc),
            subtotal=round(subtotal, 2),
            tax_amount=round(total_gst, 2),
            discount_amount=round(discount, 2),
            total_amount=grand_total,
            paid_amount=paid_amount,
            payment_status=payment_status,
            payment_method=payment_method,
            notes=" | ".join(note_parts),
        )
        db.add(invoice)
        db.flush()

        # 5. Save Invoice Items
        for it in processed_items:
            inv_item = InvoiceItem(
                store_id=store.id,
                invoice_id=invoice.id,
                product_id=int(it["product_id"]),
                quantity=it["quantity"],
                unit_price=it["selling_price"],
                discount=0.0,
                tax_amount=it["gst_amount"],
                total_price=it["total_amount"]
            )
            db.add(inv_item)

        # 6. Save Payment entry ONLY when paid_amount > 0
        if paid_amount > 0:
            payment_rec = InvoicePayment(
                store_id=store.id,
                invoice_id=invoice.id,
                amount=paid_amount,
                payment_method=payment_method,
                payment_date=datetime.datetime.now(datetime.timezone.utc),
                notes=f"Initial payment for {invoice_number}"
            )
            db.add(payment_rec)

        # 7. Update Customer Balance & Khata Ledger if Khata or pending balance > 0
        if customer and (payment_method == "KHATA" or pending_amount > 0):
            now_utc = datetime.datetime.now(datetime.timezone.utc)
            customer.balance = round(float(customer.balance or 0.0) + pending_amount, 2)

            deb = db.query(DebitCustomer).filter(
                DebitCustomer.customer_id == customer.id,
                DebitCustomer.store_id == store.id
            ).first()
            if deb:
                deb.outstanding_balance = round(float(deb.outstanding_balance or 0.0) + pending_amount, 2)
                deb.last_payment_date = now_utc
            else:
                db.add(DebitCustomer(
                    store_id=store.id,
                    customer_id=customer.id,
                    total_credit_limit=float(customer.credit_limit or 10000.0),
                    outstanding_balance=pending_amount,
                    last_payment_date=now_utc,
                    status="ACTIVE"
                ))

            ledger_entry = CustomerLedger(
                store_id=store.id,
                customer_id=customer.id,
                transaction_type="SALE",
                reference_type="INVOICE",
                reference_id=invoice_number,
                debit=grand_total,
                credit=paid_amount,
                balance=customer.balance,
                description=f"Bill #{invoice_number} ({payment_method} - Paid: ₹{paid_amount:,.2f}, Balance: ₹{pending_amount:,.2f})"
            )
            db.add(ledger_entry)

        db.commit()
        db.refresh(invoice)

        try:
            CacheService.invalidate_products_cache(store.id)
            CacheService.invalidate_dashboard_summary(store.id)
            CacheService.invalidate_sales_analytics(store.id)
        except Exception:
            pass

        # Store branding for invoice template (saved store info only, zero dummy defaults)
        owner_name = store.owner_details.owner_name if store.owner_details and store.owner_details.owner_name else ""
        owner_phone = store.owner_details.contact_phone if store.owner_details and store.owner_details.contact_phone else ""
        addr_obj = store.addresses[0] if store.addresses else None
        address = ", ".join([p for p in [
            addr_obj.address_line1 if addr_obj else "",
            addr_obj.landmark if addr_obj else "",
            addr_obj.city if addr_obj else "",
            addr_obj.state if addr_obj else "",
            addr_obj.postal_code if addr_obj else "",
        ] if p and str(p).strip()])
        phone = (store.business_details.business_phone if store.business_details and store.business_details.business_phone else "") or owner_phone
        store_email = (store.business_details.business_email if store.business_details and store.business_details.business_email else "") or (store.owner_details.contact_email if store.owner_details and store.owner_details.contact_email else "")
        bank = store.bank_details
        bank_dict = {
            "account_holder_name": (bank.account_holder_name or "") if bank else "",
            "bank_name": (bank.bank_name or "") if bank else "",
            "account_number": (bank.account_number or "") if bank else "",
            "ifsc_code": (bank.ifsc_code or "") if bank else "",
            "branch_name": (bank.branch_name or "") if bank else "",
            "upi_id": (bank.upi_id or "") if bank else "",
        }
        pref_dict = {
            "template_id": tpl_id,
            "show_store_address": bool(pref.show_store_address) if pref else True,
            "show_owner_contact": bool(pref.show_owner_contact) if pref else True,
            "show_gst": bool(pref.show_gst) if pref else True,
            "show_bank_details": bool(pref.show_bank_details) if pref else True,
            "show_khata_balance": bool(pref.show_khata_balance) if pref else True,
            "footer_note": (pref.footer_note or "") if pref else "",
        }

        return {
            "success": True,
            "message": f"Bill {invoice_number} generated successfully.",
            "id": invoice.id,
            "invoice_id": invoice.id,
            "invoice_number": invoice_number,
            "invoice_date": invoice.invoice_date.isoformat(),
            "template_id": tpl_id,
            "customer_id": customer.id if customer else None,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "customer_balance": round(float(customer.balance or 0.0), 2) if customer else 0.0,
            "store_name": store.name or "Tulsi Mart",
            "store_address": address,
            "store_phone": phone,
            "store_email": store_email,
            "owner_name": owner_name,
            "owner_phone": owner_phone,
            "store_gst": store.business_details.gstin if store.business_details and store.business_details.gstin else "",
            "store_pan": store.business_details.pan_number if store.business_details and store.business_details.pan_number else "",
            "bank_details": bank_dict,
            "invoice_preferences": pref_dict,
            "subtotal": round(subtotal, 2),
            "taxable_amount": round(total_taxable, 2),
            "gst_amount": round(total_gst, 2),
            "tax_amount": round(total_gst, 2),
            "discount_amount": round(discount, 2),
            "grand_total": grand_total,
            "total_amount": grand_total,
            "paid_amount": paid_amount,
            "pending_amount": pending_amount,
            "remaining_amount": pending_amount,
            "balance_amount": pending_amount,
            "payment_status": payment_status,
            "payment_method": payment_method,
            "items": processed_items
        }

    @classmethod
    def get_invoice_detail(cls, db: Session, store_id: int, invoice_id: int) -> Dict[str, Any]:
        """Fetch complete invoice data formatted for printable templates & PDF sharing."""
        invoice = db.query(Invoice).filter(
            Invoice.id == invoice_id,
            Invoice.store_id == store_id
        ).first()

        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found.")

        store = invoice.store
        cust = invoice.customer
        cust_name = cust.name if cust else "Walk-in Customer"
        cust_phone = cust.phone if cust else ""
        if invoice.notes and "Customer: " in invoice.notes:
            try:
                cust_name = invoice.notes.split("Customer: ")[1].split(" |")[0]
            except Exception:
                pass

        items_data = []
        for it in invoice.items:
            prod_name = it.product.name if it.product else "Item"
            unit = it.product.unit if it.product and it.product.unit else "Piece"
            line_total = it.total_price
            taxable, gst = cls.calculate_gst_breakdown(line_total, 0.0)

            items_data.append({
                "id": it.id,
                "product_id": str(it.product_id),
                "product_name": prod_name,
                "quantity": it.quantity,
                "unit": unit,
                "selling_price": it.unit_price,
                "gst_rate": 0.0,
                "taxable_amount": taxable,
                "gst_amount": it.tax_amount or 0.0,
                "total_amount": line_total
            })

        addr_obj = store.addresses[0] if store.addresses else None
        address = ", ".join([p for p in [
            addr_obj.address_line1 if addr_obj else "",
            addr_obj.landmark if addr_obj else "",
            addr_obj.city if addr_obj else "",
            addr_obj.state if addr_obj else "",
            addr_obj.postal_code if addr_obj else "",
        ] if p and str(p).strip()])
        owner_name = store.owner_details.owner_name if store.owner_details and store.owner_details.owner_name else ""
        owner_phone = store.owner_details.contact_phone if store.owner_details and store.owner_details.contact_phone else ""
        phone = (store.business_details.business_phone if store.business_details and store.business_details.business_phone else "") or owner_phone
        store_email = (store.business_details.business_email if store.business_details and store.business_details.business_email else "") or (store.owner_details.contact_email if store.owner_details and store.owner_details.contact_email else "")
        bank = store.bank_details
        bank_dict = {
            "account_holder_name": (bank.account_holder_name or "") if bank else "",
            "bank_name": (bank.bank_name or "") if bank else "",
            "account_number": (bank.account_number or "") if bank else "",
            "ifsc_code": (bank.ifsc_code or "") if bank else "",
            "branch_name": (bank.branch_name or "") if bank else "",
            "upi_id": (bank.upi_id or "") if bank else "",
        }
        pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store_id).first()
        tpl_id = pref.template_id if pref and pref.template_id else "modern_orange"
        if invoice.notes and "[TPL:" in invoice.notes:
            try:
                tpl_id = invoice.notes.split("[TPL:")[1].split("]")[0].strip() or tpl_id
            except Exception:
                pass
        pref_dict = {
            "template_id": tpl_id,
            "show_store_address": bool(pref.show_store_address) if pref else True,
            "show_owner_contact": bool(pref.show_owner_contact) if pref else True,
            "show_gst": bool(pref.show_gst) if pref else True,
            "show_bank_details": bool(pref.show_bank_details) if pref else True,
            "show_khata_balance": bool(pref.show_khata_balance) if pref else True,
            "footer_note": (pref.footer_note or "") if pref else "",
        }
        pending_amt = max(0.0, float(invoice.total_amount or 0.0) - float(invoice.paid_amount or 0.0))

        return {
            "id": invoice.id,
            "store_id": invoice.store_id,
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
            "created_at": invoice.invoice_date.isoformat() if invoice.invoice_date else "",
            "template_id": tpl_id,
            "customer_id": invoice.customer_id,
            "customer_type": "KHATA" if invoice.customer_id else "WALK_IN",
            "customer_name": cust_name,
            "customer_phone": cust_phone,
            "customer_balance": round(float(cust.balance or 0.0), 2) if cust else 0.0,
            "store_name": store.name or "Tulsi Mart",
            "store_address": address,
            "store_phone": phone,
            "store_email": store_email,
            "owner_name": owner_name,
            "owner_phone": owner_phone,
            "store_gst": store.business_details.gstin if store.business_details and store.business_details.gstin else "",
            "store_pan": store.business_details.pan_number if store.business_details and store.business_details.pan_number else "",
            "bank_details": bank_dict,
            "invoice_preferences": pref_dict,
            "subtotal": invoice.subtotal,
            "taxable_amount": max(0.0, invoice.subtotal - invoice.tax_amount),
            "gst_amount": invoice.tax_amount,
            "tax_amount": invoice.tax_amount,
            "discount_amount": invoice.discount_amount,
            "total_amount": invoice.total_amount,
            "grand_total": invoice.total_amount,
            "paid_amount": invoice.paid_amount,
            "pending_amount": pending_amt,
            "remaining_amount": pending_amt,
            "payment_status": invoice.payment_status,
            "payment_method": invoice.payment_method,
            "notes": invoice.notes,
            "items": items_data
        }
