auth_sqlite_path := "/auth.db"

run:
    flask run --port 56111 --host 0.0.0.0

generate:
    sed 's/=".*"/=""/' .env > .env.example
    sqlite3 {{auth_sqlite_path}} < ./auth.sql

type-check:
    mypy .
