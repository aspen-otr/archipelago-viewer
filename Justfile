run:
    flask run --port 56111 --host 0.0.0.0

generate: generate-env

generate-env:
    sed 's/=".*"/=""/' .env > .env.example

type-check:
    mypy .

update-schemas:
