"""Run inside the app container. Creates and cleans up two isolated test users."""
import json
import secrets
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from accounts import db, provision


def call(path, payload=None, cookie="", status=200, csrf=True):
    headers = {"Content-Type": "application/json", "Cookie": cookie}
    if csrf:
        headers["X-Scout"] = "1"
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request("http://localhost:8080/" + path, data=data, headers=headers)
    try:
        response = urlopen(req, timeout=15)
    except HTTPError as exc:
        response = exc
    assert response.status == status, (path, response.status)
    return json.load(response), response.headers.get("Set-Cookie", "")


def check():
    names = ["check_" + secrets.token_hex(10) for _ in range(2)]
    password = secrets.token_urlsafe(24)
    try:
        call("v1/players", status=401)
        call("v1/scouting", status=401)
        call("auth/login", {}, status=403, csrf=False)
        cookies = []
        for name in names:
            provision(name, password)
            call("auth/login", {"username": name, "password": "wrong"}, status=401)
            _, header = call("auth/login", {"username": name, "password": password})
            assert all(x in header for x in ("Secure", "HttpOnly", "SameSite=lax"))
            cookies.append(header.split(";")[0])
        a, b = cookies
        player = call("v1/players?limit=1", cookie=a)[0]["players"][0]["player_id"]
        assert call("v1/scouting", cookie=a)[0]["profiles"]
        call("auth/favorite", {"player": player, "saved": True}, a)
        assert call("auth/me", cookie=a)[0]["favorites"] == [player]
        assert call("auth/me", cookie=b)[0]["favorites"] == []
        call("auth/logout", {}, a)
        call("v1/models", cookie=a, status=401)
        provision(names[1], secrets.token_urlsafe(24))
        call("v1/models", cookie=b, status=401)
        print("OK: sessions, access control, data, private favorites, revocation")
    finally:
        with db() as conn:
            conn.execute("DELETE FROM recruiters WHERE username=ANY(%s)", (names,))


if __name__ == "__main__":
    check()
