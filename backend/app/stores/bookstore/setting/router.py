from ..._base.router import build_setting_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreSettingService

router = build_setting_router(BOOKSTORE_BUNDLE, service_cls=BookstoreSettingService)
