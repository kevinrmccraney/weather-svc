import datetime as dt


def validate_lat_lon(lat, lon):
    try:
        lat = float(lat)
        lon = float(lon)
    except (TypeError, ValueError):
        raise ValueError("lat and lon must be numbers")

    if not (-90 <= lat <= 90):
        raise ValueError("lat must be between -90 and 90")

    if not (-180 <= lon <= 180):
        raise ValueError("lon must be between -180 and 180")

    return round(lat, 4), round(lon, 4)


def validate_forecast_payload(json_request):
    validated_payload = {}
    error_messages = []
    lat = json_request.get("location", {}).get("lat", "")
    lon = json_request.get("location", {}).get("lon", "")
    date = json_request.get("date", None)
    utc_hour = json_request.get("utc_hour", None)

    try:
        lat, lon = validate_lat_lon(lat, lon)
        validated_payload["lat"] = lat
        validated_payload["lon"] = lon
    except (ValueError, TypeError):
        error_messages.append("Location was not parsed. Format is +/- 00.0000, truncated to 4 digits.")
        return validated_payload, error_messages

    if date is not None:
        valid_dt = False
        try:
            valid_dt = dt.datetime.strptime(date, "%Y-%m-%d")
        except (TypeError, ValueError):
            error_messages.append("Date was not parsed. Format is YYYY-MM-DD")
        if valid_dt:
            validated_payload["date"] = valid_dt

    if utc_hour is not None:
        try:
            utc_hour_int = int(utc_hour)
            if utc_hour_int in range(0, 24):
                validated_payload["utc_hour"] = utc_hour_int
            else:
                error_messages.append("Value utc_hour is out of range. Range is 0-23")
        except (TypeError, ValueError):
            error_messages.append("Value utc_hour was not parsed. Must be an integer in range 0-23")

    return validated_payload, error_messages
