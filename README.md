# weather-svc

An application that tracks variation in weather temperature forecasts over time for a given location, using the weather.gov API and a local SQLite datastore.

## Building and Running

**Build and start all services:**
```bash
docker compose up -d --build
```

This starts two containers:
- `weather-svc` — the Flask API, accessible at `http://localhost:8000`
- `weather-scheduler` — background process that fetches and stores forecast data at a configurable interval (default: 60 minutes)

**Stop the application:**
```bash
docker compose down
```

## Quickstart: Preload a Location

After starting the containers, register a location so the scheduler has something to fetch. The following command registers a default location in Kansas:

```bash
curl -X POST http://localhost:8000/track-location \
  -H "Content-Type: application/json" \
  -d '{"location": {"lat": "39.7456", "lon": "-97.0892"}}'
```

The scheduler will fetch forecast data for this location on its next tick. Wait up to 60 minutes (or reduce `SCHEDULE_INTERVAL` in `scheduler.py` for testing) before querying.

## API Usage

### Health check
```bash
curl http://localhost:8000/health
```

### Register a location to track
```bash
curl -X POST http://localhost:8000/track-location \
  -H "Content-Type: application/json" \
  -d '{"location": {"lat": "39.7456", "lon": "-97.0892"}}'
```

### Retrieve forecast min/max for a location
All fields except `location` are optional. Omitting `date` or `utc_hour` broadens the query across all stored records for that location.

```bash
# filter by date and hour
curl -X POST http://localhost:8000/retrieve-forecast \
  -H "Content-Type: application/json" \
  -d '{"location": {"lat": "39.7456", "lon": "-97.0892"}, "date": "2026-04-25", "utc_hour": 17}'

# filter by date only
curl -X POST http://localhost:8000/retrieve-forecast \
  -H "Content-Type: application/json" \
  -d '{"location": {"lat": "39.7456", "lon": "-97.0892"}, "date": "2026-04-25"}'

# filter by hour only (across all stored dates)
curl -X POST http://localhost:8000/retrieve-forecast \
  -H "Content-Type: application/json" \
  -d '{"location": {"lat": "39.7456", "lon": "-97.0892"}, "utc_hour": 17}'

# no filter — returns min/max across all stored records for the location
curl -X POST http://localhost:8000/retrieve-forecast \
  -H "Content-Type: application/json" \
  -d '{"location": {"lat": "39.7456", "lon": "-97.0892"}}'
```

**Response:**
```json
{
  "data": {
    "lat": 39.7456,
    "lon": -97.0892,
    "date": "2026-04-25",
    "utc_hour": 17,
    "highest_forecast": 72,
    "lowest_forecast": 72
  }
}
```

## Assumptions

- Latitude and longitude are truncated to 4 decimal places of precision.
- Both `startTime` and `endTime` for a given forecast hour are stored for each forecast period to avoid ambiguity around DST transitions.
- All timestamps are stored in UTC without timezone offset (e.g. `2026-04-25T17:00:00`)
- The weather.gov API returns hourly forecast periods. Only periods whose `endTime` falls within the next 72 hours from the time of retrieval are stored.
- Forecast records are upserted on `(location_id, forecast_ts_start)` — if the same hour is fetched again, the stored temperature is updated to reflect the latest forecast.
- `date` and `utc_hour` are treated as independent optional filters on the `/retrieve-forecast` endpoint. Omitting one or both broadens the result set.
- `utc_hour` is validated to be an integer in the range 0–23. Values outside this range return a validation error.
- The application does not backfill historical data. Forecast records only exist from the time the scheduler first ran for a given location.
- The scheduler interval defaults to 60 minutes and is configured via `SCHEDULE_INTERVAL` in `scheduler.py`.
- The SQLite database is persisted in `./data/weather.db` on the host via a Docker volume mount. Deleting this file resets all stored data.
- Multiple locations can be tracked simultaneously by calling `/track-location` for each one, but data can only be queried for one location at a time.