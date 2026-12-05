from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload, selectinload
from app.stores._platform.store_model import (
    Store,
    ShopCategory,
    StoreOwnerDetails,
    StoreAddress,
    StoreBusinessDetails,
    StoreConfiguration,
    DocumentSequence,
)
from app.auth.user_model import User
from app.auth.store_user_model import StoreUser
from app.stores._platform.store_setting_model import StoreSetting

class StoreService:
    @staticmethod
    def _store_eager_options():
        return (
            joinedload(Store.shop_category),
            joinedload(Store.store_type_rel),
            joinedload(Store.owner_details),
            joinedload(Store.business_details),
            joinedload(Store.configuration),
            joinedload(Store.bank_details),
            selectinload(Store.addresses),
        )

    @staticmethod
    def get_user_stores(db: Session, user: User) -> List[Store]:
        """
        Retrieves all active stores owned by or assigned to the user.
        """
        opts = StoreService._store_eager_options()
        stores = db.query(Store).options(*opts).filter(Store.user_id == user.id, Store.is_active == True).all()
        if not stores:
            su_rows = db.query(StoreUser).filter(StoreUser.user_id == user.id, StoreUser.is_active == True).all()
            if su_rows:
                store_ids = [su.store_id for su in su_rows]
                stores = db.query(Store).options(*opts).filter(Store.id.in_(store_ids), Store.is_active == True).all()
        if not stores:
            # Auto-provision primary store if none exists
            primary = StoreService.get_user_store(db, user)
            return [primary]
        return stores

    @staticmethod
    def get_user_store(db: Session, user: User, store_id: Optional[int] = None) -> Store:
        """
        Retrieves active store for user. If store_id is provided, strictly validates ownership/access.
        Otherwise returns the primary store owned by or assigned to user.
        Rejects cross-store access with 403 Forbidden.
        """
        opts = StoreService._store_eager_options()
        if store_id is not None:
            store = db.query(Store).options(*opts).filter(Store.id == store_id, Store.is_active == True).first()
            if not store:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Store not found."
                )
            if store.user_id != user.id:
                su = db.query(StoreUser).filter(
                    StoreUser.store_id == store_id,
                    StoreUser.user_id == user.id,
                    StoreUser.is_active == True
                ).first()
                if not su:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied to requested store."
                    )
            return store

        store = db.query(Store).options(*opts).filter(Store.user_id == user.id, Store.is_active == True).first()

        if not store:
            su = db.query(StoreUser).filter(StoreUser.user_id == user.id).first()
            if su:
                if not su.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Your store membership has been deactivated."
                    )
                store = db.query(Store).options(*opts).filter(Store.id == su.store_id, Store.is_active == True).first()
                if store:
                    return store

        if not store:
            # Auto-provision primary store
            category = None
            if user.store_type:
                st_lower = user.store_type.lower()
                for c in db.query(ShopCategory).all():
                    if c.name.lower() in st_lower or c.code.lower() in st_lower or st_lower in c.name.lower():
                        category = c
                        break
            if not category:
                category = db.query(ShopCategory).first()

            if not category:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Store categories not initialized."
                )

            store = Store(
                name="",
                shop_category_id=category.id,
                user_id=user.id,
                code=f"STORE-{user.id:03d}",
                store_category="",
                currency="INR",
                currency_symbol="₹",
                is_active=True
            )
            db.add(store)
            db.commit()
            db.refresh(store)

            # Configuration (operational defaults only; Store Information forms start empty)
            cfg = StoreConfiguration(
                store_id=store.id,
                enable_barcode_scanner=True,
                low_stock_threshold=5,
                tax_rate=0.0,
                invoice_prefix="INV",
                allow_negative_stock=False,
                dark_mode_default=False
            )
            db.add(cfg)

            db.add(StoreSetting(
                store_id=store.id,
                store_name="",
                allow_negative_stock=False,
                low_stock_threshold=5,
                enable_barcode_scanner=True,
                tax_inclusive_pricing=False,
            ))

            # Document sequences
            for doc_type, prefix in [('INVOICE', 'INV'), ('ORDER', 'ORD'), ('PURCHASE', 'PUR'), ('RETURN', 'RET'), ('REFUND', 'REF')]:
                seq = DocumentSequence(
                    store_id=store.id,
                    document_type=doc_type,
                    prefix=prefix,
                    next_number=1001,
                    padding=4
                )
                db.add(seq)

            db.commit()
            db.refresh(store)

        return store

    @staticmethod
    def verify_store_access(user: User, store_id: int, db: Session):
        """
        Enforces strict multi-tenant store isolation:
        Verifies that the user actually owns or manages store_id.
        """
        store = db.query(Store).filter(Store.id == store_id, Store.is_active == True).first()
        if not store or store.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You do not have permission to access another store's records."
            )
        return store
