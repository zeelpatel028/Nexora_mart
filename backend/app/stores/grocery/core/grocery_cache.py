"""
Consolidated Redis Cache Helpers for the Grocery Store Module.
"""
import json
from typing import Dict, List, Optional
from app.stores._platform.redis_client import redis_client

CACHE_TTL = 1800
SETTINGS_CACHE_TTL = 3600
PREFIXES_CACHE_TTL = 3600
LOOKUP_CACHE_TTL = 86400  # 24 hours

GST_RATES_CACHE_KEY = "grocery:lookup:gst_rates"
UNITS_CACHE_KEY = "grocery:lookup:units"


# --- Products Cache ---
def get_cached_products(store_id: int, query_hash: str) -> Optional[dict]:
    key = f"grocery:products:{store_id}:{query_hash}"
    raw = redis_client.get(key)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_products(store_id: int, query_hash: str, data: dict):
    key = f"grocery:products:{store_id}:{query_hash}"
    try:
        redis_client.set(key, json.dumps(data), expire=CACHE_TTL)
    except Exception:
        pass


def invalidate_products_cache(store_id: int):
    try:
        redis_client.delete_pattern(f"grocery:products:{store_id}:*")
        redis_client.delete_pattern(f"v1:grocery:{store_id}:*")
    except Exception:
        pass


# --- Suppliers Cache ---
def get_cached_suppliers(store_id: int, query_hash: str) -> Optional[dict]:
    key = f"grocery:suppliers:{store_id}:{query_hash}"
    raw = redis_client.get(key)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_suppliers(store_id: int, query_hash: str, data: dict):
    key = f"grocery:suppliers:{store_id}:{query_hash}"
    try:
        redis_client.set(key, json.dumps(data), expire=CACHE_TTL)
    except Exception:
        pass


def invalidate_suppliers_cache(store_id: int):
    try:
        redis_client.delete_pattern(f"grocery:suppliers:{store_id}:*")
    except Exception:
        pass


# --- Khata Customers Cache ---
def get_cached_customers(store_id: int, query_hash: str) -> Optional[dict]:
    key = f"grocery:customers:{store_id}:{query_hash}"
    raw = redis_client.get(key)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_customers(store_id: int, query_hash: str, data: dict):
    key = f"grocery:customers:{store_id}:{query_hash}"
    try:
        redis_client.set(key, json.dumps(data), expire=CACHE_TTL)
    except Exception:
        pass


def invalidate_customers_cache(store_id: int):
    try:
        redis_client.delete_pattern(f"grocery:customers:{store_id}:*")
        redis_client.delete_pattern(f"grocery:bills:{store_id}:*")
        redis_client.delete_pattern(f"v1:grocery:{store_id}:*")
    except Exception:
        pass


# --- Billing Cache ---
def invalidate_billing_cache(store_id: int):
    try:
        redis_client.delete_pattern(f"grocery:bills:{store_id}:*")
        redis_client.delete_pattern(f"grocery:customers:{store_id}:*")
        redis_client.delete_pattern(f"grocery:products:{store_id}:*")
        redis_client.delete_pattern(f"v1:grocery:{store_id}:*")
        redis_client.delete(f"tulsimart:store:overview:{store_id}")
    except Exception:
        pass


# --- Purchase Orders Cache ---
def invalidate_orders_cache(store_id: int):
    try:
        redis_client.delete_pattern(f"grocery:orders:{store_id}:*")
        redis_client.delete_pattern(f"grocery:suppliers:{store_id}:*")
        redis_client.delete_pattern(f"grocery:products:{store_id}:*")
    except Exception:
        pass


# --- Prefixes Cache ---
def get_cached_prefixes(store_id: int) -> Optional[Dict[str, str]]:
    key = f"grocery:prefixes:{store_id}"
    raw = redis_client.get(key)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_prefixes(store_id: int, prefixes: Dict[str, str]):
    key = f"grocery:prefixes:{store_id}"
    try:
        redis_client.set(key, json.dumps(prefixes), expire=PREFIXES_CACHE_TTL)
    except Exception:
        pass


def invalidate_prefixes_cache(store_id: int):
    try:
        redis_client.delete(f"grocery:prefixes:{store_id}")
    except Exception:
        pass


# --- Settings Cache ---
def get_cached_setting(store_id: int) -> Optional[dict]:
    key = f"grocery:settings:{store_id}"
    raw = redis_client.get(key)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_setting(store_id: int, data: dict):
    key = f"grocery:settings:{store_id}"
    try:
        redis_client.set(key, json.dumps(data), expire=SETTINGS_CACHE_TTL)
    except Exception:
        pass


def invalidate_setting_cache(store_id: int):
    try:
        redis_client.delete(f"grocery:settings:{store_id}")
    except Exception:
        pass


# --- Lookup Cache ---
def get_cached_gst_rates() -> Optional[List[dict]]:
    raw = redis_client.get(GST_RATES_CACHE_KEY)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_gst_rates(data: List[dict]):
    try:
        redis_client.set(GST_RATES_CACHE_KEY, json.dumps(data), expire=LOOKUP_CACHE_TTL)
    except Exception:
        pass


def get_cached_units() -> Optional[List[dict]]:
    raw = redis_client.get(UNITS_CACHE_KEY)
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            return None
    return None


def set_cached_units(data: List[dict]):
    try:
        redis_client.set(UNITS_CACHE_KEY, json.dumps(data), expire=LOOKUP_CACHE_TTL)
    except Exception:
        pass


def invalidate_lookup_cache():
    try:
        redis_client.delete(GST_RATES_CACHE_KEY, UNITS_CACHE_KEY)
    except Exception:
        pass
