generate: generate-env generate-routes

generate-env:
    sed 's/=".*"/=""/' .env > .env.example

generate-routes:
