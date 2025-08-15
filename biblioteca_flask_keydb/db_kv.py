# db_kv.py
import os
import json
import redis
from typing import Dict, Iterable, Tuple
from dotenv import load_dotenv

load_dotenv()

HOST = os.getenv("KEYDB_HOST", "127.0.0.1")
PORT = int(os.getenv("KEYDB_PORT", "6379"))
PASSWORD = os.getenv("KEYDB_PASSWORD") or None
NAMESPACE = os.getenv("APP_NAMESPACE", "biblioteca")

def get_r() -> redis.Redis:
    # decode_responses=True -> str en lugar de bytes
    return redis.Redis(host=HOST, port=PORT, password=PASSWORD, decode_responses=True)

def key_book(book_id: str) -> str:
    return f"{NAMESPACE}:libro:{book_id}"

def key_seq() -> str:
    return f"{NAMESPACE}:libros:seq"

def next_id(r: redis.Redis) -> str:
    return str(r.incr(key_seq()))

def get_book(r: redis.Redis, book_id: str) -> Dict | None:
    raw = r.get(key_book(book_id))
    if not raw:
        return None
    return json.loads(raw)

def save_book(r: redis.Redis, book_id: str, doc: Dict) -> None:
    r.set(key_book(book_id), json.dumps(doc))

def delete_book(r: redis.Redis, book_id: str) -> int:
    return r.delete(key_book(book_id))

def iter_books(r: redis.Redis) -> Iterable[Tuple[str, Dict]]:
    pattern = key_book("*")
    for k in r.scan_iter(pattern):
        raw = r.get(k)
        if not raw:
            continue
        try:
            doc = json.loads(raw)
        except Exception:
            continue
        book_id = k.split(":")[-1]
        yield book_id, doc