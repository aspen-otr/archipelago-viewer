#!/usr/bin/env python3

from Discord import (
    accept_auth_redirect,
    generate_redirect_uri,
    get_token,
    user_api_request,
    bot_api_request,
)

from Archipelago import execute_sql, bounty_filtering

import json

from dotenv import load_dotenv
from flask import Flask, request, jsonify

load_dotenv()
app: Flask = Flask(__name__)


# POST /api/discord-auth
#      data: request.form["redirect_state"] = <UUID>
# GET is a redirect from discord.
# Returns a URL to open w/ href
@app.route("/api/discord-auth", methods=["GET", "POST"])
def route_discord_auth():
    code = request.args.get("code", None)
    if code is not None and request.method == "GET":
        accept_auth_redirect(
            code=code,
            iss=request.args.get("iss", ""),
            state=request.args.get("state", ""),
        )
    elif (
        (redirect_state := request.form.get("redirect_state", None)) is not None
    ) and request.method == "POST":
        return generate_redirect_uri(redirect_state)


# /servers?uuid=<UUID COOKIE>
@app.route("/servers", methods=["GET"])
def get_token_route():
    uuid = request.args.get("uuid", None)
    if uuid is None:
        return json.dumps(None)
    if get_token(uuid) is None:
        return jsonify({"redirect_uri": generate_redirect_uri(uuid)})
    user_info = user_api_request("/users/@me/guilds", uuid)
    return jsonify(user_info)


# /userinfo?uuid=<UUID COOKIE>
# /userinfo?id=<DISCORD USER ID>
@app.route("/userinfo", methods=["GET"])
def userinfo_route():
    uuid = request.args.get("uuid", None)
    user_id = request.args.get("id", None)
    if uuid is not None:
        return jsonify(user_api_request("/users/@me", uuid))
    elif user_id is not None:
        return jsonify(bot_api_request(f"/users/{user_id}"))
    return jsonify(None)


# Many options for this route!
# /bounties?server&slot&user_id&rowid
# server: filters to just the server's bounties. Required.
@app.route("/bounties", methods=["GET"])
def bounty_route():
    server_id = request.args.get("server", None)
    if server_id is None or len(server_id) == 0:
        return jsonify(None)
    server_id = int(server_id)
    slot = request.args.get("slot", None)
    user_id = request.args.get("user_id", None)
    row_id = request.args.get("rowid", None)

    return jsonify(
        bounty_filtering(server_id, slot=slot, user_id=user_id, row_id=row_id)
    )


@app.route("/games", methods=["GET"])
def games_route():
    server_id = request.args.get("server", None)
    return jsonify(
        list(
            map(
                lambda row: row["game_name"],
                execute_sql(
                    "SELECT game_name FROM game WHERE server_id = ?",
                    (server_id,),
                    fetch=True,
                ),
            )
        )
    )


@app.route("/test", methods=["GET"])
def test_route():
    return jsonify(
        execute_sql(
            "SELECT bounty.rowid, player.rowid, * FROM bounty NATURAL JOIN player NATURAL JOIN useralias",
            (),
            fetch=True,
        )
    )
