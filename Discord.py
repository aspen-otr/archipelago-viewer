import os
import requests
import time
import typing

import Common

from datetime import datetime as dt
from hashlib import md5
from urllib.parse import quote

SQLITE_PATH: str = "/auth.db"
DISCORD_API: str = "https://discord.com/api/v10"
REDIRECT_URI: str = os.getenv("APV_AUTH_REDIRECT_URI") or ""

CLIENT_ID: str = os.getenv("APV_CLIENT_ID") or ""
CLIENT_SECRET: str = os.getenv("APV_CLIENT_SECRET") or ""
BOT_TOKEN: str = os.getenv("APV_BOT_TOKEN") or ""

TOKEN_REFRESH_THRESHOLD: int = 3600 * 2

database, db_cur = Common.connect(SQLITE_PATH)


# PUB #


def accept_auth_redirect(code: str, iss: str, state: str) -> bool:

    if not expects_state(state) or iss != "https://discord.com":
        return False

    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    resp = requests.post(
        f"{DISCORD_API}/oauth2/token",
        data=data,
        headers=headers,
        auth=(CLIENT_ID, CLIENT_SECRET),
    )
    # resp.raise_for_status()
    obj = resp.json()

    insert_token(obj, state)

    return True


def generate_redirect_uri(uuid: str) -> str:
    cur_time: str = str(time.time_ns() // 1000000)  # ms precision
    full_state = f"{uuid}{cur_time}"
    hashed_state: str = md5(full_state.encode("utf-8")).hexdigest()
    insert_state(hashed_state, uuid)
    redir_enc = quote(REDIRECT_URI)
    return f"https://discord.com/oauth2/authorize?response_type=code&client_id={CLIENT_ID}&scope=identify%20guilds&state={hashed_state}&redirect_uri={redir_enc}&prompt=consent"


def get_token(uuid: str) -> str | None:
    real_token_row = maybe_request_refresh(uuid)
    return real_token_row and real_token_row["access_token"]


def user_api_request(url: str, uuid: str) -> typing.Any:
    real_url = f"{DISCORD_API}{url}"
    token = get_token(uuid)
    if token is None:
        return token
    bearer_token = f"Bearer {token}"
    headers = {"Content-Type": "application/json", "Authorization": bearer_token}
    r = requests.get(real_url, headers=headers)
    return r.json()


def bot_api_request(url: str) -> typing.Any:
    real_url = f"{DISCORD_API}{url}"
    bot_token = f"Bot {BOT_TOKEN}"
    headers = {"Content-Type": "application/json", "Authorization": bot_token}
    r = requests.get(real_url, headers=headers)
    return r.json()


# PRIV #


def maybe_request_refresh(uuid: str):
    row = get_token_row(uuid)
    if row is None:
        return None

    now_dt = dt.fromisoformat(row["now"])
    then_dt = dt.fromisoformat(row["created_at"])
    delta_ts = (now_dt - then_dt).total_seconds()
    delta = row["expires_in"] - delta_ts

    if delta < TOKEN_REFRESH_THRESHOLD:
        data = {
            "grant_type": "refresh_token",
            "refresh_token": row["refresh_token"],
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        resp = requests.post(
            f"{DISCORD_API}/oauth2/token",
            data=data,
            headers=headers,
            auth=(CLIENT_ID, CLIENT_SECRET),
        )
        # resp.raise_for_status()
        obj = resp.json()
        update_token(obj, uuid)
        row = get_token_row(uuid)

    return row


def get_token_row(uuid: str) -> dict:
    with db_cur() as cur:
        cur.execute(
            "SELECT *, datetime('now') as now FROM tokens WHERE uuid = ?", (uuid,)
        )
        return cur.fetchone()


def update_token(new_row: dict, uuid: str):
    with db_cur() as con:
        con.execute(
            """
        UPDATE tokens
        SET access_token = ?, refresh_token = ?, expires_in = ?
        WHERE uuid = ?
        """,
            (
                new_row["access_token"],
                new_row["refresh_token"],
                new_row["expires_in"],
                uuid,
            ),
        )


def insert_token(token_resp: dict, given_state: str):
    uuid = get_uuid_from_state(given_state)
    if uuid is None:
        return
    remove_state(given_state)
    with db_cur() as con:
        con.execute(
            """
        INSERT INTO tokens (uuid, access_token, refresh_token, expires_in)
        VALUES (?, ?, ?, ?)
        """,
            (
                uuid,
                token_resp["access_token"],
                token_resp["refresh_token"],
                token_resp["expires_in"],
            ),
        )


def insert_state(state: str, uuid: str):
    with db_cur() as con:
        con.execute(
            """
        INSERT INTO states (state, uuid) VALUES (?, ?)
            """,
            (state, uuid),
        )


def remove_state(state: str):
    with db_cur() as con:
        con.execute("DELETE FROM states WHERE state = ?", (state,))


def get_uuid_from_state(state: str) -> str | None:
    with db_cur() as cur:
        cur.execute("SELECT uuid FROM states WHERE state = ?", (state,))
        return cur.fetchone()["uuid"]


def expects_state(state_recv: str) -> bool:
    with db_cur() as cur:
        cur.execute("SELECT * FROM states WHERE state = ? LIMIT 1", (state_recv,))
        return cur.fetchone() is not None
