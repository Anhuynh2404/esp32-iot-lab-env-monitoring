import sqlite3

DB_PATH = "database.db"

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

CREATE TABLE IF NOT EXISTS measurements (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  node_id       TEXT NOT NULL,
  ts            INTEGER NOT NULL,
  temp          REAL,
  hum           REAL,
  pressure      REAL,
  lux           REAL,
  eco2          INTEGER,
  tvoc          INTEGER,
  status        TEXT,
  raw_json      TEXT NOT NULL,
  received_at   INTEGER NOT NULL
);

-- Chống trùng (Node-RED đôi khi resend)
CREATE UNIQUE INDEX IF NOT EXISTS ux_measurements_node_ts
ON measurements(node_id, ts);

CREATE INDEX IF NOT EXISTS ix_measurements_node_ts
ON measurements(node_id, ts DESC);

CREATE TABLE IF NOT EXISTS latest (
  node_id     TEXT PRIMARY KEY,
  ts          INTEGER NOT NULL,
  temp        REAL,
  hum         REAL,
  pressure    REAL,
  lux         REAL,
  eco2        INTEGER,
  tvoc        INTEGER,
  status      TEXT,
  raw_json    TEXT NOT NULL,
  received_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS risk_events (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  station_id    TEXT NOT NULL,
  ts            INTEGER NOT NULL,
  node01_ts     INTEGER,
  node02_ts     INTEGER,
  temp_avg      REAL,
  hum           REAL,
  pressure      REAL,
  lux           REAL,
  eco2          INTEGER,
  tvoc          INTEGER,
  risk_level    TEXT NOT NULL,     -- VERY_LOW..VERY_HIGH
  risk_score    INTEGER NOT NULL,  -- 0..100
  fire_score    INTEGER,
  gas_score     INTEGER,
  env_score     INTEGER,
  sensor_fail   INTEGER NOT NULL,  -- 0/1
  raw_json      TEXT NOT NULL,
  received_at   INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_risk_events_station_ts
ON risk_events(station_id, ts DESC);

"""

def main():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    print("DB initialized:", DB_PATH)

if __name__ == "__main__":
    main()
