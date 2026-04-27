from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import api as a

DB_PATH = "/app/data/weather.db"

def load_hourly_data():
    upsert_hourly()

def get_conn():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            UNIQUE(lat, lon)
        );

        CREATE TABLE IF NOT EXISTS hourly_weather (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id INTEGER NOT NULL,
            forecast_ts_start TEXT NOT NULL,
            forecast_ts_end TEXT NOT NULL,
            temperature INTEGER NOT NULL,
            fetched_at TEXT NOT NULL,
            FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE CASCADE,
            UNIQUE(location_id, forecast_ts_start)
        );
        """)


def upsert_hourly():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM locations").fetchall()

        for row in rows:
            location_id, lat, lon = row["id"], row["lat"], row["lon"]

            # get the weather data from the api for the location
            data = a.retrieve_location_data(lat, lon)
            fetch_time = datetime.now(timezone.utc)

            if len(data) > 0:

                records = [
                    (
                        location_id,
                        rec["startTime"].strftime("%Y-%m-%dT%H:%M:%S"),
                        rec["endTime"].strftime("%Y-%m-%dT%H:%M:%S"),
                        rec["temperature"],
                        fetch_time.strftime("%Y-%m-%dT%H:%M:%S"),
                    )
                    for rec in data
                ]

                conn.executemany("""
                INSERT INTO hourly_weather (
                    location_id,
                    forecast_ts_start,
                    forecast_ts_end,
                    temperature,
                    fetched_at
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(location_id, forecast_ts_start)
                DO UPDATE SET
                    forecast_ts_end = excluded.forecast_ts_end,
                    temperature = excluded.temperature,
                    fetched_at = excluded.fetched_at
            """, records)


def retrieve_matching_data(payload):
    lat = payload["lat"]
    lon = payload["lon"]
    date = payload.get("date", None)
    utc_hour = payload.get("utc_hour", None)

    location_id_row, msg = check_location_is_present(lat, lon)
    if len(location_id_row) == 0:
        return {"error": True, "message": msg}

    location_id = location_id_row[0]

    # Build the WHERE clause dynamically based on which filters are present
    filters = ["location_id = ?"]
    params = [location_id]

    if date is not None and utc_hour is not None:
        # match exact date and hour, e.g. "2026-04-25T14%"
        ts_prefix = f"{date.strftime('%Y-%m-%d')}T{str(utc_hour).zfill(2)}"
        filters.append("forecast_ts_start LIKE ?")
        params.append(f"{ts_prefix}%")
    elif date is not None:
        # match all hours on a given date, e.g. "2026-04-25%"
        filters.append("forecast_ts_start LIKE ?")
        params.append(f"{date.strftime('%Y-%m-%d')}%")
    elif utc_hour is not None:
        # match a specific hour across all dates, e.g. "%T14%"
        filters.append("forecast_ts_start LIKE ?")
        params.append(f"%T{str(utc_hour).zfill(2)}%")

    query = f"""
    SELECT
        max_t.temperature      AS highest_forecast,
        max_t.forecast_ts_start AS highest_ts,
        min_t.temperature      AS lowest_forecast,
        min_t.forecast_ts_start AS lowest_ts
    FROM
        (SELECT temperature, forecast_ts_start
         FROM hourly_weather
         WHERE {' AND '.join(filters)}
         ORDER BY temperature DESC
         LIMIT 1) AS max_t,

        (SELECT temperature, forecast_ts_start
         FROM hourly_weather
         WHERE {' AND '.join(filters)}
         ORDER BY temperature ASC
         LIMIT 1) AS min_t
    """

    with get_conn() as conn:
        row = conn.execute(query, params + params).fetchone()

    if row is None or row["highest_forecast"] is None:
        return {
            "error": True,
            "message": "No forecast data found for the specified filters."
        }

    return {
        "lat": lat,
        "lon": lon,
        "highest_forecast": row["highest_forecast"],
        "highest_date": row["highest_ts"][:10],
        "highest_utc_hour": int(row["highest_ts"][11:13]),
        "lowest_forecast": row["lowest_forecast"],
        "lowest_date": row["lowest_ts"][:10],
        "lowest_utc_hour": int(row["lowest_ts"][11:13]),
    }


def check_location_is_present(lat, lon):
    error = "Location not found in database."
    with get_conn() as conn:
        row = conn.execute("""
            SELECT id FROM locations
            WHERE lat = ? AND lon = ?
        """, (lat, lon)).fetchone()
        if row is None:
            return [], error
        return [row["id"]], ""

def insert_location(lat, lon):
    with get_conn() as conn:
        conn.execute("""
        INSERT INTO locations (
                    lat,
                    lon
                )
                VALUES (?, ?)
                ON CONFLICT DO NOTHING;
        """, (lat, lon))
