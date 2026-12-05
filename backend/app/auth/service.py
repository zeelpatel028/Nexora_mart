import datetime
import secrets
import uuid
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.stores._platform.config import settings
from app.auth.permissions import get_store_type_code, resolve_canonical_store_type
from app.auth.security import (
    create_access_token,
    generate_refresh_token,
    get_password_hash,
    hash_refresh_token,
    verify_password,
)
from app.auth.refresh_token_model import RefreshToken
from app.stores._platform.store_model import (
    DocumentSequence,
    ShopCategory,
    Store,
    StoreConfiguration,
)
from app.stores._platform.store_setting_model import StoreSetting
from app.stores._platform.store_type_model import StoreType
from app.auth.store_user_model import StoreUser
from app.stores.grocery.models.employee_model import Employee
from app.auth.user_model import PasswordResetOtp, User
from .dependencies import load_employee_permissions_map
from app.auth.permissions import full_permissions_map
from app.stores._platform.cache import CacheService
from app.stores._legacy.services.report_service import ReportService
from .schemas import (
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SafeUser,
    StoreSummary,
    StoreTypeSummary,
    TokenResponse,
    UpdateProfileRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    VerifyOtpRequest,
)


class AuthService:
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        ident = email.strip().lower()
        return db.query(User).filter(
            (User.email.ilike(ident)) | (User.phone == ident)
        ).first()

    @staticmethod
    def resolve_store_type(db: Session, request_data: UserRegisterRequest) -> StoreType:
        """
        Validates store type from database.
        Never trusts unverified store types.
        """
        if db.query(StoreType).filter(StoreType.is_active == True).count() == 0:
            from app.stores._platform.seed import seed_categories_and_fields
            seed_categories_and_fields(db)
        store_type: Optional[StoreType] = None

        if request_data.store_type_id:
            store_type = db.query(StoreType).filter(
                StoreType.id == request_data.store_type_id,
                StoreType.is_active == True,
            ).first()

        if not store_type and request_data.store_type_code:
            code_clean = request_data.store_type_code.strip().lower()
            store_type = db.query(StoreType).filter(
                func.lower(StoreType.code) == code_clean,
                StoreType.is_active == True,
            ).first()
            if not store_type:
                canonical = resolve_canonical_store_type(code_clean)
                store_type = db.query(StoreType).filter(
                    func.lower(StoreType.code) == canonical,
                    StoreType.is_active == True,
                ).first()

        if not store_type and request_data.storeType:
            st_name = request_data.storeType.strip()
            alias_map = {
                "supermarket": "grocery",
                "supermarket & grocery": "grocery",
                "retail & supermarket": "grocery",
                "grocery store": "grocery",
                "medical store": "medical",
                "pharmacy": "medical",
                "pharmacy & medical": "medical",
                "medical / pharmacy store": "medical",
                "bookstore": "bookstore",
                "book store": "bookstore",
                "books": "bookstore",
                "stationery": "bookstore",
                "stationery store": "bookstore",
                "clothing store": "clothing",
                "clothing & fashion": "clothing",
                "footwear store": "clothing",
                "plastic store": "plastic",
                "hardware store": "plastic",
                "handloom store": "handloom",
                "furniture store": "furniture",
                "agro store": "agro",
                "vegetable & fruit shop": "grocery",
            }
            mapped_code = alias_map.get(st_name.lower())
            if mapped_code:
                store_type = db.query(StoreType).filter(
                    func.lower(StoreType.code) == mapped_code,
                    StoreType.is_active == True,
                ).first()
            if not store_type:
                store_type = db.query(StoreType).filter(
                    (func.lower(StoreType.code) == st_name.lower())
                    | (StoreType.name.ilike(f"%{st_name}%")),
                    StoreType.is_active == True,
                ).first()

        if not store_type:
            raise ValueError("Invalid or inactive store type. Please select a valid store type.")

        return store_type

    @staticmethod
    def register_user(db: Session, request_data: UserRegisterRequest) -> Tuple[User, Store, str, str]:
        """
        Creates user and their empty store using a database transaction.
        Issues 15-minute access JWT and refresh token.
        """
        normalized_email = request_data.email.lower().strip()
        existing = db.query(User).filter(func.lower(User.email) == normalized_email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please log in or use another email.",
            )

        store_type = AuthService.resolve_store_type(db, request_data)

        if request_data.name and not request_data.firstName:
            parts = request_data.name.strip().split(maxsplit=1)
            first_name = parts[0]
            surname = parts[1] if len(parts) > 1 else "Owner"
        else:
            first_name = (request_data.firstName or "Store").strip()
            surname = (request_data.surname or "Owner").strip()

        phone = (request_data.phone or "").strip()

        matching_cat = db.query(ShopCategory).filter(
            (func.lower(ShopCategory.code) == store_type.code.lower())
            | (ShopCategory.name.ilike(f"%{store_type.name}%"))
        ).first()
        cat_id = matching_cat.id if matching_cat else None

        try:
            user = User(
                first_name=first_name,
                surname=surname,
                email=normalized_email,
                phone=phone,
                store_type=store_type.name,
                shop_category=store_type.name,
                shop_category_id=cat_id,
                hashed_password=get_password_hash(request_data.password),
                is_active=True,
            )
            db.add(user)
            db.flush()

            store_title = request_data.store_name.strip() if request_data.store_name else ""
            store = Store(
                user_id=user.id,
                store_type_id=store_type.id,
                shop_category_id=cat_id,
                name=store_title,
                code=f"STR-{user.id:03d}",
                store_code=f"STR-{user.id:03d}",
                store_type=store_type.name,
                store_category="",
                currency="INR",
                currency_symbol="₹",
                is_active=True,
            )
            db.add(store)
            db.flush()

            db.add(StoreUser(store_id=store.id, user_id=user.id, role="OWNER", is_active=True))

            cfg = StoreConfiguration(
                store_id=store.id,
                currency="INR (₹)",
                default_tax_rate=5.0,
                tax_rate=5.0,
                invoice_prefix="INV",
                invoice_starting_number=1,
                low_stock_alert=5,
                low_stock_threshold=5,
                enable_barcode_scanner=True,
                allow_negative_stock=False,
                dark_mode_default=False,
            )
            db.add(cfg)

            db.add(StoreSetting(
                store_id=store.id,
                store_name=(store.name or "")[:200],
                allow_negative_stock=False,
                low_stock_threshold=5,
                enable_barcode_scanner=True,
                tax_inclusive_pricing=False,
            ))

            sequences = [
                DocumentSequence(store_id=store.id, document_type="INVOICE", prefix="INV", next_number=1, padding=6, sample_example=f"INV-STR{user.id:03d}-000001"),
                DocumentSequence(store_id=store.id, document_type="DEBIT_CUSTOMER", prefix="DBC", next_number=1, padding=6, sample_example=f"DBC-STR{user.id:03d}-000001"),
                DocumentSequence(store_id=store.id, document_type="WALKIN_CUSTOMER", prefix="WIC", next_number=1, padding=6, sample_example=f"WIC-STR{user.id:03d}-000001"),
                DocumentSequence(store_id=store.id, document_type="SUPPLIER", prefix="SUP", next_number=1, padding=6, sample_example=f"SUP-STR{user.id:03d}-000001"),
                DocumentSequence(store_id=store.id, document_type="ORDER", prefix="ORD", next_number=1, padding=6, sample_example=f"ORD-STR{user.id:03d}-000001"),
            ]
            for seq in sequences:
                db.add(seq)

            session_id = uuid.uuid4().hex
            plain_refresh = generate_refresh_token()
            token_hash = hash_refresh_token(plain_refresh)
            expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=settings.REFRESH_TOKEN_EXPIRE_HOURS)

            rt = RefreshToken(
                user_id=user.id,
                token_hash=token_hash,
                session_id=session_id,
                expires_at=expires_at,
                revoked_at=None,
            )
            db.add(rt)
            db.commit()
            db.refresh(user)
            db.refresh(store)

            access_token = create_access_token(
                data={
                    "sub": str(user.id),
                    "sid": session_id,
                    "email": user.email,
                    "store_id": store.id,
                    "store_type": store_type.code,
                }
            )
            try:
                CacheService.store_refresh_token(plain_refresh, user.id)
            except Exception:
                pass
            return user, store, access_token, plain_refresh
        except HTTPException:
            db.rollback()
            raise
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please log in or use another email.",
            )
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def authenticate_user(db: Session, request_data: UserLoginRequest) -> Tuple[User, Store, str, str]:
        ident = request_data.email.strip().lower()
        user = db.query(User).filter(
            (User.email.ilike(ident)) | (User.phone == ident)
        ).first()

        if not user or not verify_password(request_data.password, user.hashed_password):
            raise ValueError("Invalid credentials. Please verify your email and password.")

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This user account has been deactivated.",
            )

        user.last_login = datetime.datetime.now(datetime.timezone.utc)

        store = db.query(Store).filter(Store.user_id == user.id, Store.is_active == True).first()
        if not store:
            su = db.query(StoreUser).filter(StoreUser.user_id == user.id).first()
            if su and not su.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your store membership has been deactivated. Please contact the store owner.",
                )
            emp = (
                db.query(Employee)
                .filter(Employee.user_id == user.id)
                .order_by(Employee.id.desc())
                .first()
            )
            if emp:
                if emp.is_deleted or not emp.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Your employee account has been deactivated. Please contact the store owner.",
                    )
            from app.stores._platform.store_service import StoreService
            store = StoreService.get_user_store(db, user)

        session_id = uuid.uuid4().hex
        plain_refresh = generate_refresh_token()
        token_hash = hash_refresh_token(plain_refresh)
        expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=settings.REFRESH_TOKEN_EXPIRE_HOURS)

        rt = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            session_id=session_id,
            expires_at=expires_at,
            revoked_at=None,
        )
        db.add(rt)
        db.commit()
        db.refresh(user)
        db.refresh(store)

        st_code = get_store_type_code(store)
        access_token = create_access_token(
            data={
                "sub": str(user.id),
                "sid": session_id,
                "email": user.email,
                "store_id": store.id,
                "store_type": st_code,
            }
        )
        try:
            CacheService.store_refresh_token(plain_refresh, user.id)
        except Exception:
            pass
        return user, store, access_token, plain_refresh

    @staticmethod
    def refresh_session(db: Session, plain_refresh_token: str) -> Tuple[User, Store, str, str]:
        if not plain_refresh_token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token required")

        if CacheService.is_token_blacklisted(plain_refresh_token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, expired or revoked refresh session. Please log in again.",
            )

        token_hash = hash_refresh_token(plain_refresh_token)
        now = datetime.datetime.now(datetime.timezone.utc)

        rt = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if not rt or rt.revoked_at is not None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, expired or revoked refresh session. Please log in again.",
            )

        exp = rt.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=datetime.timezone.utc)

        if exp <= now:
            rt.revoked_at = now
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired (absolute lifetime reached). Please log in again.",
            )

        user = db.query(User).filter(User.id == rt.user_id, User.is_active == True).first()
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive.")

        store = db.query(Store).filter(Store.user_id == user.id, Store.is_active == True).first()
        if not store:
            su = db.query(StoreUser).filter(StoreUser.user_id == user.id).first()
            if su and not su.is_active:
                rt.revoked_at = now
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your store membership has been deactivated.",
                )
            emp = (
                db.query(Employee)
                .filter(Employee.user_id == user.id)
                .order_by(Employee.id.desc())
                .first()
            )
            if emp and (emp.is_deleted or not emp.is_active):
                rt.revoked_at = now
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your employee account has been deactivated.",
                )
            from app.stores._platform.store_service import StoreService
            store = StoreService.get_user_store(db, user)

        rt.revoked_at = now
        rt.last_used_at = now

        new_plain_refresh = generate_refresh_token()
        new_token_hash = hash_refresh_token(new_plain_refresh)

        new_rt = RefreshToken(
            user_id=user.id,
            token_hash=new_token_hash,
            session_id=rt.session_id,
            expires_at=rt.expires_at,
            revoked_at=None,
        )
        db.add(new_rt)
        db.commit()

        try:
            CacheService.revoke_refresh_token(plain_refresh_token)
            CacheService.store_refresh_token(new_plain_refresh, user.id)
        except Exception:
            pass

        st_code = get_store_type_code(store)
        new_access_token = create_access_token(
            data={
                "sub": str(user.id),
                "sid": rt.session_id,
                "email": user.email,
                "store_id": store.id,
                "store_type": st_code,
            }
        )
        return user, store, new_access_token, new_plain_refresh

    @staticmethod
    def revoke_token(db: Session, plain_refresh_token: Optional[str] = None, user_id: Optional[int] = None) -> bool:
        now = datetime.datetime.now(datetime.timezone.utc)
        if plain_refresh_token:
            try:
                CacheService.revoke_refresh_token(plain_refresh_token)
            except Exception:
                pass
            token_hash = hash_refresh_token(plain_refresh_token)
            rt = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
            if rt:
                rt.revoked_at = now
                db.commit()
                return True
        elif user_id:
            db.query(RefreshToken).filter(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            ).update({"revoked_at": now})
            db.commit()
            return True
        return False


class AuthController:
    @staticmethod
    def format_store_summary(store: Optional[Store]) -> Optional[StoreSummary]:
        if not store:
            return None
        st_summary = None
        if store.store_type_rel:
            st_summary = StoreTypeSummary(
                id=store.store_type_rel.id,
                code=resolve_canonical_store_type(store.store_type_rel.code),
                name=store.store_type_rel.name,
            )
        elif store.shop_category:
            st_summary = StoreTypeSummary(
                id=store.shop_category.id,
                code=resolve_canonical_store_type(store.shop_category.code),
                name=store.shop_category.name,
            )

        return StoreSummary(
            id=store.id,
            name=store.name,
            code=store.code or store.store_code,
            store_type=st_summary,
        )

    @staticmethod
    def format_user_response(user: User, store: Optional[Store] = None, db: Optional[Session] = None) -> UserResponse:
        store_summary = AuthController.format_store_summary(store)
        st_name = store.store_type if (store and store.store_type) else (user.store_type or "")
        st_code = get_store_type_code(store) if store else resolve_canonical_store_type(st_name)

        is_owner = bool(store and store.user_id == user.id) or (str(user.role or "owner").lower() == "owner" and not store)
        account_type = "owner" if is_owner else "employee"
        role_str = "owner" if is_owner else "employee"
        job_role = None
        employee_id = None
        employee_code = None
        permissions = full_permissions_map() if is_owner else None

        if not is_owner and db is not None and store is not None:
            emp = (
                db.query(Employee)
                .filter(
                    Employee.store_id == store.id,
                    Employee.user_id == user.id,
                    Employee.is_deleted == False,
                )
                .first()
            )
            if emp:
                employee_id = emp.id
                employee_code = emp.employee_code
                job_role = emp.role
                permissions = load_employee_permissions_map(db, emp.id)
            else:
                role_str = str(user.role or "employee").lower()

        return UserResponse(
            id=user.id,
            email=user.email,
            name=user.full_name,
            firstName=user.first_name,
            surname=user.surname,
            phone=user.phone or "",
            storeType=st_name,
            storeTypeCode=st_code,
            isActive=user.is_active,
            role=role_str,
            account_type=account_type,
            job_role=job_role,
            employee_id=employee_id,
            employee_code=employee_code,
            permissions=permissions,
            user=SafeUser(id=user.id, name=user.full_name, email=user.email),
            store=store_summary,
        )

    @staticmethod
    def register(db: Session, request_data: UserRegisterRequest) -> TokenResponse:
        try:
            user, store, access_token, refresh_token = AuthService.register_user(db, request_data)
            user_resp = AuthController.format_user_response(user, store, db=db)
            store_summary = AuthController.format_store_summary(store)
            try:
                CacheService.set_user_profile(user.id, user_resp.model_dump())
                if store:
                    dash = ReportService.get_dashboard_summary(db, store)
                    CacheService.set_dashboard_summary(store.id, dash)
            except Exception:
                pass
            return TokenResponse(
                access_token=access_token,
                token=access_token,
                refresh_token=refresh_token,
                tokenType="bearer",
                token_type="bearer",
                expires_in=900,
                user=user_resp,
                store=store_summary,
            )
        except HTTPException:
            raise
        except ValueError as e:
            msg = str(e)
            if "already exists" in msg.lower():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists. Please log in or use another email.",
                )
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    @staticmethod
    def login(db: Session, request_data: UserLoginRequest) -> TokenResponse:
        try:
            user, store, access_token, refresh_token = AuthService.authenticate_user(db, request_data)
            user_resp = AuthController.format_user_response(user, store, db=db)
            store_summary = AuthController.format_store_summary(store)
            try:
                CacheService.set_user_profile(user.id, user_resp.model_dump())
                if store and user_resp.account_type == "owner":
                    dash = ReportService.get_dashboard_summary(db, store)
                    CacheService.set_dashboard_summary(store.id, dash)
            except Exception:
                pass
            return TokenResponse(
                access_token=access_token,
                token=access_token,
                refresh_token=refresh_token,
                tokenType="bearer",
                token_type="bearer",
                expires_in=900,
                user=user_resp,
                store=store_summary,
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    @staticmethod
    def refresh(db: Session, request_data: RefreshTokenRequest) -> TokenResponse:
        user, store, access_token, new_refresh_token = AuthService.refresh_session(
            db, request_data.refresh_token
        )
        user_resp = AuthController.format_user_response(user, store, db=db)
        store_summary = AuthController.format_store_summary(store)
        try:
            CacheService.set_user_profile(user.id, user_resp.model_dump())
            if store and user_resp.account_type == "owner":
                dash = ReportService.get_dashboard_summary(db, store)
                CacheService.set_dashboard_summary(store.id, dash)
        except Exception:
            pass
        return TokenResponse(
            access_token=access_token,
            token=access_token,
            refresh_token=new_refresh_token,
            tokenType="bearer",
            token_type="bearer",
            expires_in=900,
            user=user_resp,
            store=store_summary,
        )

    @staticmethod
    def logout(
        db: Session,
        token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> dict:
        if token:
            try:
                CacheService.blacklist_token(token)
            except Exception:
                pass
        if refresh_token:
            AuthService.revoke_token(db, plain_refresh_token=refresh_token)
        elif user_id:
            AuthService.revoke_token(db, user_id=user_id)

        if user_id:
            try:
                CacheService.invalidate_user(user_id)
            except Exception:
                pass
        return {"success": True, "message": "Successfully logged out and session revoked"}

    @staticmethod
    def forgot_password(db: Session, request_data: ForgotPasswordRequest) -> dict:
        user = AuthService.get_user_by_email(db, request_data.email)
        target_email = (user.email if user else request_data.email).strip().lower()
        otp_code = f"{secrets.randbelow(900000) + 100000}"

        now = datetime.datetime.now(datetime.timezone.utc)
        if user:
            db.query(PasswordResetOtp).filter(
                PasswordResetOtp.email == target_email,
                PasswordResetOtp.is_used == False,
            ).update({"is_used": True})
            db.add(PasswordResetOtp(
                user_id=user.id,
                email=target_email,
                otp_code=otp_code,
                otp_type="RESET_PASSWORD",
                is_used=False,
                expires_at=now + datetime.timedelta(minutes=10),
            ))
            db.commit()

        try:
            CacheService.set_otp(target_email, otp_code, ttl=600)
            req_email_norm = request_data.email.strip().lower()
            if target_email != req_email_norm:
                CacheService.set_otp(req_email_norm, otp_code, ttl=600)
        except Exception:
            pass

        resp = {
            "success": True,
            "message": f"If an account exists for {target_email}, a 6-digit verification OTP has been generated.",
            "email": target_email,
        }
        if settings.is_dev:
            resp["otp"] = otp_code
        return resp

    @staticmethod
    def _is_valid_otp(email: str, provided_otp: str, db: Optional[Session] = None) -> bool:
        clean_email = email.strip().lower()
        code = provided_otp.strip()
        if not code:
            return False
        saved_otp = None
        try:
            saved_otp = CacheService.get_otp(clean_email)
        except Exception:
            pass
        if saved_otp and secrets.compare_digest(saved_otp, code):
            return True
        if db is not None:
            now = datetime.datetime.now(datetime.timezone.utc)
            otp_row = db.query(PasswordResetOtp).filter(
                PasswordResetOtp.email == clean_email,
                PasswordResetOtp.otp_code == code,
                PasswordResetOtp.is_used == False,
            ).order_by(PasswordResetOtp.id.desc()).first()
            if otp_row:
                exp = otp_row.expires_at
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=datetime.timezone.utc)
                if exp > now:
                    return True
        return False

    @staticmethod
    def verify_otp(request_data: VerifyOtpRequest, db: Optional[Session] = None) -> dict:
        if AuthController._is_valid_otp(request_data.email, request_data.otp, db=db):
            return {"success": True, "message": "OTP verification successful"}
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP verification code. Please request a new code.",
        )

    @staticmethod
    def reset_password(db: Session, request_data: ResetPasswordRequest) -> dict:
        clean_email = request_data.email.strip().lower()
        code = request_data.otp.strip()
        if not AuthController._is_valid_otp(clean_email, code, db=db):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP code.")

        user = AuthService.get_user_by_email(db, clean_email)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

        user.hashed_password = get_password_hash(request_data.newPassword)
        db.query(PasswordResetOtp).filter(
            PasswordResetOtp.email == user.email.lower(),
            PasswordResetOtp.is_used == False,
        ).update({"is_used": True})
        db.commit()
        db.refresh(user)

        try:
            CacheService.clear_otp(clean_email)
            CacheService.clear_otp(user.email)
            CacheService.invalidate_user(user.id, user.email)
        except Exception:
            pass

        return {
            "success": True,
            "message": "Password has been successfully reset. Please sign in with your new password.",
        }

    @staticmethod
    def update_profile(db: Session, current_user: User, request_data: UpdateProfileRequest) -> UserResponse:
        db_user = db.query(User).filter(User.id == current_user.id).first()
        if not db_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        if request_data.name and not request_data.firstName:
            parts = request_data.name.strip().split(maxsplit=1)
            db_user.first_name = parts[0]
            if len(parts) > 1:
                db_user.surname = parts[1]
        else:
            if request_data.firstName is not None and request_data.firstName.strip():
                db_user.first_name = request_data.firstName.strip()
            if request_data.surname is not None and request_data.surname.strip():
                db_user.surname = request_data.surname.strip()

        if request_data.phone is not None and request_data.phone.strip():
            db_user.phone = request_data.phone.strip()

        if request_data.newPassword:
            if not request_data.currentPassword:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is required to set a new password.",
                )
            if not verify_password(request_data.currentPassword, db_user.hashed_password):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect current password.")
            db_user.hashed_password = get_password_hash(request_data.newPassword)

        db.commit()
        db.refresh(db_user)

        try:
            CacheService.invalidate_user(db_user.id, db_user.email)
        except Exception:
            pass

        store = db.query(Store).filter(Store.user_id == db_user.id, Store.is_active == True).first()
        if not store:
            from app.stores._platform.store_service import StoreService
            store = StoreService.get_user_store(db, db_user)
        user_resp = AuthController.format_user_response(db_user, store, db=db)
        try:
            CacheService.set_user_profile(db_user.id, user_resp.model_dump())
        except Exception:
            pass
        return user_resp
