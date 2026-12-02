import datetime
from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import or_
from fastapi import HTTPException, status
from .models import GroceryBill, GroceryBillItem, GroceryInvoice
from .schemas import MakeBillRequest
from .cache import invalidate_billing_cache
from ..grocery_product.models import GroceryProduct, GroceryProductBatch, GroceryStockMovement
from ..grocery_product.cache import invalidate_products_cache
from ..grocery_khata_customer.models import GroceryCustomer
from ..grocery_khata_customer.cache import invalidate_customers_cache
from ..grocery_finance.models import GroceryPayment
from ..grocery_setting.models import GrocerySetting
from ....models.store import Store, StoreInvoicePreference
from ....services.cache_service import CacheService
from ....services.billing_service import normalize_payment_method
from ....utils.id_generator import generate_next_id
from ....utils.pdf import generate_invoice_pdf


class GroceryBillingService:
    @staticmethod
    def make_bill(db: Session, store: Store, user_id: int, data: MakeBillRequest) -> dict:
        if not data.items:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one item is required.")

        # Idempotent duplicate-bill protection
        if data.idempotency_key:
            existing_bill = db.query(GroceryBill).filter(
                GroceryBill.store_id == store.id,
                GroceryBill.idempotency_key == data.idempotency_key,
                GroceryBill.is_deleted == False,
            ).first()
            if existing_bill:
                return GroceryBillingService.get_invoice_detail(db, store.id, existing_bill.id)

        raw_cust_type = (data.customer_type or "walk_in").lower().strip()
        raw_method = (data.payment_method or ("KHATA" if raw_cust_type == "khata" else "CASH")).strip().upper()
        norm_method = normalize_payment_method(raw_method)

        is_khata = norm_method == "KHATA"
        cust_type = "khata" if is_khata else ("khata" if raw_cust_type == "khata" and data.customer_id else "walk_in")

        customer = None
        if data.customer_id:
            customer = db.query(GroceryCustomer).filter(
                GroceryCustomer.id == data.customer_id,
                GroceryCustomer.store_id == store.id,
                GroceryCustomer.is_deleted == False
            ).first()
            if not customer:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

        if is_khata and not customer:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Debit (Khata) billing requires selecting a customer.")

        # Generate sequential invoice code: S001_INV_0001
        invoice_code = generate_next_id(db, store.id, "invoice")
        now = datetime.datetime.now(datetime.timezone.utc)

        # Single transactional pass
        total_subtotal = 0.0
        total_tax_amount = 0.0
        grand_total_amount = 0.0

        bill_items: List[GroceryBillItem] = []
        stock_movements: List[GroceryStockMovement] = []

        # Fetch all referenced products
        pids = [item.product_id for item in data.items]
        prod_map = {
            p.id: p for p in db.query(GroceryProduct).filter(
                GroceryProduct.id.in_(pids),
                GroceryProduct.store_id == store.id
            ).all()
        }

        for item_in in data.items:
            prod = prod_map.get(item_in.product_id)
            if not prod:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product '{item_in.product_name}' not found."
                )

            # Check stock (prevent negative stock)
            if prod.available_stock < item_in.qty:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock for '{prod.name}'. Available: {prod.available_stock}, Requested: {item_in.qty}."
                )

            # GST formula: Taxable = PriceWithTax / (1 + GST / 100)
            gst_rate = float(item_in.gst_rate or 0.0)
            unit_price_with_tax = float(item_in.price_with_tax)
            unit_base_price = round(unit_price_with_tax / (1.0 + (gst_rate / 100.0)), 4) if gst_rate > 0 else unit_price_with_tax
            unit_tax_amt = round(unit_price_with_tax - unit_base_price, 4)

            line_tot = round(unit_price_with_tax * item_in.qty, 2)
            line_subtotal = round(unit_base_price * item_in.qty, 2)
            line_tax = round(unit_tax_amt * item_in.qty, 2)

            total_subtotal += line_subtotal
            total_tax_amount += line_tax
            grand_total_amount += line_tot

            # Reduce product stock & deduct active batches FEFO
            prod.available_stock = round(prod.available_stock - item_in.qty, 4)
            prod.updated_at = now

            rem_to_deduct = float(item_in.qty)
            active_batches = db.query(GroceryProductBatch).filter(
                GroceryProductBatch.store_id == store.id,
                GroceryProductBatch.product_id == prod.id,
                GroceryProductBatch.remaining_qty > 0,
                GroceryProductBatch.is_deleted == False,
            ).order_by(GroceryProductBatch.expiry_date.asc(), GroceryProductBatch.received_at.asc()).all()
            for b in active_batches:
                if rem_to_deduct <= 0:
                    break
                take = min(float(b.remaining_qty), rem_to_deduct)
                b.remaining_qty = round(float(b.remaining_qty) - take, 4)
                rem_to_deduct -= take

            # Stock movement
            movement = GroceryStockMovement(
                store_id=store.id,
                user_id=user_id,
                product_id=prod.id,
                type="sale",
                qty=item_in.qty,
                ref_id=invoice_code
            )
            stock_movements.append(movement)

            # Bill line item - saved ONLY here!
            b_item = GroceryBillItem(
                store_id=store.id,
                product_id=prod.id,
                product_name=item_in.product_name or prod.name,
                price_with_tax=unit_price_with_tax,
                base_price=unit_base_price,
                gst_rate=gst_rate,
                tax_amount=unit_tax_amt,
                unit=item_in.unit or prod.selling_unit,
                qty=item_in.qty,
                line_total=line_tot
            )
            bill_items.append(b_item)

        discount_val = min(float(data.discount_amount or 0.0), grand_total_amount)
        final_grand_total = round(max(0.0, grand_total_amount - discount_val), 2)

        # Payment logic:
        # - Debit (Khata): paid_amount MUST be 0.0, entire bill is unpaid/outstanding
        # - Cash / UPI / Card: mark paid when full amount received (defaults to full amount for walk-in/non-khata)
        if is_khata:
            paid_val = 0.0
            payment_status_val = "unpaid"
            paid_at_val = None
        elif cust_type == "khata" and (data.paid_amount is None or float(data.paid_amount) < final_grand_total):
            paid_val = round(max(0.0, float(data.paid_amount or 0.0)), 2)
            payment_status_val = "unpaid"
            paid_at_val = None
        else:
            raw_paid = final_grand_total if data.paid_amount is None else float(data.paid_amount)
            is_paid = (raw_paid >= final_grand_total) or (cust_type == "walk_in" and data.paid_amount is None)
            paid_val = final_grand_total if is_paid else round(max(0.0, raw_paid), 2)
            payment_status_val = "paid" if is_paid else "unpaid"
            paid_at_val = now if is_paid else None

        # Resolve active invoice template from store preferences if not explicitly passed
        resolved_tpl = (data.template_id or "").strip()
        if not resolved_tpl:
            pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store.id).first()
            if pref and pref.template_id:
                resolved_tpl = pref.template_id
            else:
                gs = db.query(GrocerySetting).filter(GrocerySetting.store_id == store.id).first()
                resolved_tpl = gs.bill_template_id if gs and gs.bill_template_id else "modern_orange"

        bill = GroceryBill(
            store_id=store.id,
            user_id=user_id,
            invoice_code=invoice_code,
            customer_type=cust_type,
            customer_id=customer.id if customer else None,
            walk_in_name=customer.name if customer else data.walk_in_name,
            walk_in_phone=customer.phone if customer else data.walk_in_phone,
            walk_in_address=customer.address if customer else data.walk_in_address,
            subtotal=round(total_subtotal, 2),
            total_tax=round(total_tax_amount, 2),
            discount_amount=round(discount_val, 2),
            grand_total=final_grand_total,
            paid_amount=round(paid_val, 2),
            payment_method=norm_method,
            idempotency_key=data.idempotency_key,
            payment_status=payment_status_val,
            paid_at=paid_at_val,
            template_id=resolved_tpl,
            created_by=user_id
        )

        db.add(bill)
        db.flush()

        for bi in bill_items:
            bi.bill_id = bill.id
            db.add(bi)
        for sm in stock_movements:
            db.add(sm)

        db.add(
            GroceryInvoice(
                store_id=store.id,
                user_id=user_id,
                bill_id=bill.id,
                customer_id=bill.customer_id,
                invoice_number=invoice_code,
                subtotal=bill.subtotal,
                total_tax=bill.total_tax,
                grand_total=bill.grand_total,
                payment_status=payment_status_val,
                template_id=bill.template_id,
                invoice_date=now,
            )
        )

        if paid_val > 0:
            db.add(
                GroceryPayment(
                    store_id=store.id,
                    user_id=user_id,
                    reference_type="bill",
                    reference_id=bill.id,
                    reference_code=invoice_code,
                    amount=round(paid_val, 2),
                    payment_method=bill.payment_method,
                    payment_date=now,
                    notes=f"Invoice {invoice_code}",
                )
            )

        db.commit()
        db.refresh(bill)
        invalidate_billing_cache(store.id)
        invalidate_products_cache(store.id)
        invalidate_customers_cache(store.id)
        try:
            CacheService.invalidate_dashboard_summary(store.id)
            CacheService.invalidate_sales_analytics(store.id)
        except Exception:
            pass

        return GroceryBillingService.get_invoice_detail(db, store.id, bill.id)

    @staticmethod
    def list_invoices(
        db: Session,
        store_id: int,
        customer_id: Optional[int] = None,
        payment_status: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 50,
        date: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Tuple[List[dict], int]:
        query = db.query(GroceryBill).filter(
            GroceryBill.store_id == store_id,
            GroceryBill.is_deleted == False
        )

        if date:
            try:
                day = datetime.datetime.strptime(date[:10], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
                query = query.filter(GroceryBill.created_at >= day, GroceryBill.created_at < day + datetime.timedelta(days=1))
            except ValueError:
                pass
        else:
            if start_date:
                try:
                    sd = datetime.datetime.strptime(start_date[:10], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
                    query = query.filter(GroceryBill.created_at >= sd)
                except ValueError:
                    pass
            if end_date:
                try:
                    ed = datetime.datetime.strptime(end_date[:10], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
                    query = query.filter(GroceryBill.created_at < ed + datetime.timedelta(days=1))
                except ValueError:
                    pass

        if customer_id:
            query = query.filter(GroceryBill.customer_id == customer_id)
        if payment_status:
            query = query.filter(GroceryBill.payment_status == payment_status.lower())
        if search and search.strip():
            term = f"%{search.strip()}%"
            matching_cids = [
                r[0] for r in db.query(GroceryCustomer.id).filter(
                    GroceryCustomer.store_id == store_id,
                    GroceryCustomer.is_deleted == False,
                    or_(
                        GroceryCustomer.name.ilike(term),
                        GroceryCustomer.phone.ilike(term),
                    ),
                ).all()
            ]
            search_clauses = [
                GroceryBill.invoice_code.ilike(term),
                GroceryBill.walk_in_name.ilike(term),
                GroceryBill.walk_in_phone.ilike(term),
            ]
            if matching_cids:
                search_clauses.append(GroceryBill.customer_id.in_(matching_cids))
            query = query.filter(or_(*search_clauses))

        total = query.count()
        offset = (max(page, 1) - 1) * limit
        bills = (
            query.options(selectinload(GroceryBill.items))
            .order_by(GroceryBill.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        cust_ids = list({b.customer_id for b in bills if b.customer_id})
        cust_map = {}
        if cust_ids:
            for c in db.query(GroceryCustomer).filter(
                GroceryCustomer.id.in_(cust_ids),
                GroceryCustomer.store_id == store_id,
            ).all():
                cust_map[c.id] = (c.name, c.phone)

        results = []
        for b in bills:
            cust_name = b.walk_in_name or "Walk-in Customer"
            cust_phone = b.walk_in_phone or ""
            if b.customer_id and b.customer_id in cust_map:
                cust_name, cust_phone = cust_map[b.customer_id]

            paid_val = float(b.paid_amount if b.paid_amount is not None else (b.grand_total if b.payment_status == "paid" else 0.0))
            rem_val = round(max(0.0, float(b.grand_total or 0.0) - paid_val), 2)
            items_payload = [
                {
                    "id": it.id,
                    "product_id": it.product_id,
                    "product_name": it.product_name,
                    "price_with_tax": it.price_with_tax,
                    "unit_price": it.price_with_tax,
                    "base_price": it.base_price,
                    "gst_rate": it.gst_rate,
                    "tax_amount": it.tax_amount,
                    "unit": it.unit,
                    "qty": it.qty,
                    "quantity": it.qty,
                    "line_total": it.line_total,
                    "total_amount": it.line_total,
                    "total_price": it.line_total,
                    "subtotal": it.line_total,
                }
                for it in (b.items or [])
            ]

            results.append({
                "id": b.id,
                "store_id": b.store_id,
                "invoice_code": b.invoice_code,
                "invoice_number": b.invoice_code,
                "customer_type": b.customer_type,
                "customer_id": b.customer_id,
                "customer_name": cust_name,
                "customer_phone": cust_phone,
                "subtotal": b.subtotal,
                "total_tax": b.total_tax,
                "tax_amount": b.total_tax,
                "discount_amount": b.discount_amount,
                "grand_total": b.grand_total,
                "total_amount": b.grand_total,
                "paid_amount": paid_val,
                "remaining_amount": rem_val,
                "balance_amount": rem_val,
                "payment_method": b.payment_method,
                "payment_status": b.payment_status,
                "paid_at": str(b.paid_at) if b.paid_at else None,
                "template_id": b.template_id,
                "created_at": str(b.created_at),
                "items": items_payload,
            })

        return results, total

    @staticmethod
    def get_invoice_detail(db: Session, store_id: int, bill_id: int) -> dict:
        bill = db.query(GroceryBill).options(
            selectinload(GroceryBill.items)
        ).filter(
            GroceryBill.id == bill_id,
            GroceryBill.store_id == store_id,
            GroceryBill.is_deleted == False
        ).first()

        if not bill:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

        store = db.query(Store).filter(Store.id == store_id).first()
        store_name = (store.name if store and store.name else "") or "Tulsi Mart"
        owner_name = (store.owner_details.owner_name if store and store.owner_details and store.owner_details.owner_name else "")
        owner_phone = (store.owner_details.contact_phone if store and store.owner_details and store.owner_details.contact_phone else "")
        store_phone = (
            (getattr(store, "phone", None))
            or (store.business_details.business_phone if store and store.business_details and store.business_details.business_phone else "")
            or owner_phone
            or ""
        )
        store_email = (
            (store.business_details.business_email if store and store.business_details and store.business_details.business_email else "")
            or (store.owner_details.contact_email if store and store.owner_details and store.owner_details.contact_email else "")
            or ""
        )
        addr_obj = store.addresses[0] if store and store.addresses else None
        addr_parts = [
            addr_obj.address_line1 if addr_obj else "",
            addr_obj.landmark if addr_obj else "",
            addr_obj.city if addr_obj else "",
            addr_obj.state if addr_obj else "",
            addr_obj.postal_code if addr_obj else "",
        ]
        built_addr = ", ".join([p for p in addr_parts if p and str(p).strip()])
        store_address = (getattr(store, "address", None) or built_addr or "")
        store_gst = (
            getattr(store, "gst_number", None)
            or (store.business_details.gstin if store and store.business_details and store.business_details.gstin else None)
            or ""
        )
        store_pan = (store.business_details.pan_number if store and store.business_details and store.business_details.pan_number else "")
        bank = store.bank_details if store else None
        bank_dict = {
            "account_holder_name": (bank.account_holder_name or "") if bank else "",
            "bank_name": (bank.bank_name or "") if bank else "",
            "account_number": (bank.account_number or "") if bank else "",
            "ifsc_code": (bank.ifsc_code or "") if bank else "",
            "branch_name": (bank.branch_name or "") if bank else "",
            "upi_id": (bank.upi_id or "") if bank else "",
        }
        pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store_id).first()
        pref_dict = {
            "template_id": bill.template_id or (pref.template_id if pref else "modern_orange"),
            "show_store_address": bool(pref.show_store_address) if pref else True,
            "show_owner_contact": bool(pref.show_owner_contact) if pref else True,
            "show_gst": bool(pref.show_gst) if pref else True,
            "show_bank_details": bool(pref.show_bank_details) if pref else True,
            "show_khata_balance": bool(pref.show_khata_balance) if pref else True,
            "footer_note": (pref.footer_note or "") if pref else "",
        }

        cust_name = bill.walk_in_name or "Walk-in Customer"
        cust_phone = bill.walk_in_phone or ""
        cust_addr = bill.walk_in_address or ""
        customer_balance = 0.0

        if bill.customer_id:
            c = db.query(GroceryCustomer).filter(
                GroceryCustomer.id == bill.customer_id,
                GroceryCustomer.store_id == store_id,
            ).first()
            if c:
                cust_name = c.name
                cust_phone = c.phone
                cust_addr = c.address or ""
            unpaid_rows = db.query(GroceryBill).filter(
                GroceryBill.store_id == store_id,
                GroceryBill.customer_id == bill.customer_id,
                GroceryBill.payment_status == "unpaid",
                GroceryBill.is_deleted == False,
            ).all()
            customer_balance = round(
                sum(max(0.0, float(ub.grand_total or 0.0) - float(ub.paid_amount or 0.0)) for ub in unpaid_rows),
                2,
            )

        items_list = []
        for it in bill.items:
            items_list.append({
                "id": it.id,
                "product_id": it.product_id,
                "product_name": it.product_name,
                "price_with_tax": it.price_with_tax,
                "unit_price": it.price_with_tax,
                "base_price": it.base_price,
                "gst_rate": it.gst_rate,
                "tax_amount": it.tax_amount,
                "unit": it.unit,
                "qty": it.qty,
                "quantity": it.qty,
                "line_total": it.line_total,
                "total_amount": it.line_total,
                "total_price": it.line_total,
                "subtotal": it.line_total,
            })

        paid_val = float(bill.paid_amount if bill.paid_amount is not None else (bill.grand_total if bill.payment_status == "paid" else 0.0))
        rem_val = round(max(0.0, float(bill.grand_total or 0.0) - paid_val), 2)

        invoice_dict = {
            "id": bill.id,
            "store_id": bill.store_id,
            "invoice_code": bill.invoice_code,
            "invoice_number": bill.invoice_code,
            "store_name": store_name,
            "store_phone": store_phone,
            "store_email": store_email,
            "store_address": store_address,
            "store_gst": store_gst,
            "store_pan": store_pan,
            "owner_name": owner_name,
            "owner_phone": owner_phone,
            "bank_details": bank_dict,
            "invoice_preferences": pref_dict,
            "customer_type": bill.customer_type,
            "customer_id": bill.customer_id,
            "customer_name": cust_name,
            "customer_phone": cust_phone,
            "customer_address": cust_addr,
            "customer_balance": customer_balance,
            "subtotal": bill.subtotal,
            "total_tax": bill.total_tax,
            "tax_amount": bill.total_tax,
            "discount_amount": bill.discount_amount,
            "grand_total": bill.grand_total,
            "total_amount": bill.grand_total,
            "paid_amount": paid_val,
            "remaining_amount": rem_val,
            "balance_amount": rem_val,
            "payment_method": bill.payment_method,
            "payment_status": bill.payment_status,
            "paid_at": str(bill.paid_at) if bill.paid_at else None,
            "template_id": bill.template_id,
            "created_at": str(bill.created_at),
            "items": items_list,
        }
        return {
            **invoice_dict,
            "invoice": invoice_dict,
            "store": {
                "id": store_id,
                "name": store_name,
                "phone": store_phone,
                "address": store_address,
                "gst_number": store_gst,
            },
        }

    @staticmethod
    def generate_pdf(db: Session, store_id: int, bill_id: int) -> bytes:
        data = GroceryBillingService.get_invoice_detail(db, store_id, bill_id)
        return generate_invoice_pdf(data)
