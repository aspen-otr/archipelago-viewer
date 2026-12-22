CREATE TABLE IF NOT EXISTS states(
       state TEXT PRIMARY KEY NOT NULL,
       uuid TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tokens(
       uuid TEXT PRIMARY KEY NOT NULL,
       access_token TEXT NOT NULL,
       refresh_token TEXT NOT NULL,
       expires_in INTEGER NOT NULL,
       created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
