#!/usr/bin/env python3

import sqlite3
import threading

from contextlib import contextmanager
from typing import ContextManager


def connect(
    path: str,
) -> tuple[sqlite3.Connection, ContextManager[sqlite3.Cursor]]:
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = row_dict_factory
    lock = threading.Lock()

    @contextmanager
    def __get_cursor():
        with lock:
            cur = db.cursor()
            try:
                yield cur
            finally:
                cur.close()
                db.commit()

    return db, __get_cursor


def row_dict_factory(cursor: sqlite3.Cursor, row: tuple[...]):
    res = {}
    for i, col in enumerate(cursor.description):
        name: str = col[0]
        cur = res
        elems: list[str] = name.split(":")
        for el in elems[:-1]:
            cur = cur.setdefault(el, {})
        cur[elems[-1]] = row[i]
    return res
