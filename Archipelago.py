import Common

SQLITE_PATH = "/bot_data.db"

database, db_cur = Common.connect(SQLITE_PATH)

# PUB #


def execute_sql(
    stmt: str, args: tuple, /, fetch: int | bool = False
) -> dict | list | None:
    with db_cur() as cur:
        cur.execute(stmt, args)
        if fetch is not False and not fetch < 0:
            if fetch is True:
                return cur.fetchall()
            elif fetch == 1:
                return cur.fetchone()
            return cur.fetchmany(fetch)
        return None


def bounty_filtering(
    server_id: int,
    /,
    slot: str | None,
    user_id: str | None,
    row_id: str | None,
) -> list:
    if not server_id > 0:
        raise ValueError("server_id is a positive number")

    res: dict | list[dict] | None = []
    if row_id is not None:
        res = execute_sql(
            "SELECT rowid, * FROM bounty WHERE rowid = ?",
            (row_id,),
            fetch=1,
        )

    if slot is not None and int(slot) > 0:
        res = execute_sql(
            "SELECT rowid, * FROM bounty WHERE slot = ? AND server_id = ?",
            (
                slot,
                server_id,
            ),
            fetch=True,
        )

    if user_id is not None and int(user_id) > 0:
        res = execute_sql(
            """
        SELECT bounty.rowid, bounty.* FROM bounty NATURAL JOIN useralias
        WHERE user_id = ? AND server_id = ?
        """,
            (
                user_id,
                server_id,
            ),
            fetch=True,
        )

    res = execute_sql(
        "SELECT * FROM bounty WHERE server_id = ?", (server_id,), fetch=True
    )

    if not isinstance(res, list):
        res = [res]  # type: ignore[list-item]

    return list(map(single_bounty_collate, filter(lambda x: x is not None, res)))


def single_bounty_collate(bounty: dict) -> dict:
    recv_ids = bounty["received_ids"]
    bounty["received_items"] = []
    for rowid in recv_ids:
        recv_item = execute_sql(
            "SELECT * FROM received_item WHERE rowid = ?", (rowid,), fetch=1
        )
        bounty["received_items"].append(recv_item)
    return bounty
