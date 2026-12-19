"""Generate local credentials exactly once, without printing them."""
import secrets
from pathlib import Path

with Path(".env").open("x", encoding="ascii") as out:
    for key in ("DB_ADMIN", "DB_PASSWORD"):
        print(key, secrets.token_hex(32), sep="=", file=out)
