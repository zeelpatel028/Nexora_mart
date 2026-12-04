import json
from typing import Optional
from app.common.redis_client import redis_client

CACHE_TTL = 1800


def invalidate_billing_cache(store_id: int):
    try:
        redis_client.delete_pattern(f"grocery:bills:{store_id}:*")
        redis_client.delete_pattern(f"grocery:customers:{store_id}:*")
        redis_client.delete_pattern(f"grocery:products:{store_id}:*")
        redis_client.delete_pattern(f"v1:grocery:{store_id}:*")
        redis_client.delete(f"tulsimart:store:overview:{store_id}")
    except Exception:
        pass
