auth_sqlite_path := "/auth.db"

port := "56111"
host := "0.0.0.0"

run:
    flask run --port {{port}} --host {{host}}

generate:
    sed 's/=".*"/=""/' .env > .env.example
    sqlite3 {{auth_sqlite_path}} < ./auth.sql

type-check:
    mypy .
