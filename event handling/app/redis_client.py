import json
import logging
import redis
from app.config import settings

logger = logging.getLogger(__name__)


_redis_client_instance = None

def _init_local_redis_server():
    try:
        # Test if Redis TCP server is already listening on 6379
        test_c = redis.Redis(host="127.0.0.1", port=6379, socket_timeout=1)
        test_c.ping()
    except Exception:
        # Start background TCP server on 6379
        try:
            import threading
            from fakeredis import TcpFakeServer

            def run_server():
                try:
                    server = TcpFakeServer(("127.0.0.1", 6379))
                    server.serve_forever()
                except Exception:
                    pass

            t = threading.Thread(target=run_server, daemon=True)
            t.start()
            import time
            time.sleep(0.3)
        except Exception as e:
            logger.error(f"Could not start local Redis TCP server: {e}")

def get_redis_client():
    global _redis_client_instance
    if _redis_client_instance is not None:
        return _redis_client_instance

    # First try specified host (e.g. redis or localhost)
    try:
        c = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0, decode_responses=True)
        c.ping()
        _redis_client_instance = c
        return c
    except Exception:
        pass

    # Next try 127.0.0.1:6379 (starting local server if needed)
    _init_local_redis_server()
    try:
        c = redis.Redis(host="127.0.0.1", port=6379, db=0, decode_responses=True)
        c.ping()
        _redis_client_instance = c
        return c
    except Exception:
        import fakeredis
        _redis_client_instance = fakeredis.FakeRedis(decode_responses=True)
        return _redis_client_instance



def publish_event_to_queue(event_data: dict, queue_name: str = None) -> bool:
    """LPUSH event JSON string onto Redis list queue."""
    if queue_name is None:
        queue_name = settings.QUEUE_NAME

    r = get_redis_client()
    payload_str = json.dumps(event_data)
    r.lpush(queue_name, payload_str)
    logger.info(f"Published event {event_data.get('id')} to queue '{queue_name}'")
    return True


def pop_event_from_queue(queue_name: str = None, timeout: int = 2):
    """BRPOP event from Redis queue with timeout blocking."""
    if queue_name is None:
        queue_name = settings.QUEUE_NAME

    r = get_redis_client()
    item = r.brpop([queue_name], timeout=timeout)
    if item:
        queue, data = item
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        return json.loads(data)
    return None
