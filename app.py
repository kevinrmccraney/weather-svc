from flask import Flask, jsonify, request
import validation as v
import db as db
import api as a

app = Flask(__name__)


@app.route("/health")
def health():
    return jsonify({"ok": True})

@app.route("/track-location", methods=["POST"])
def track_location():
    request_data = request.get_json()
    if not request_data:
        return jsonify({"error": True, "message": "Request body is required."})

    lat = request_data.get("location", {}).get("lat", "")
    lon = request_data.get("location", {}).get("lon", "")
    try:
        lat, lon = v.validate_lat_lon(lat, lon)
    except (TypeError, ValueError):
        return jsonify(
            {
                "error": True,
                "message": "Could not get lat or lon to track location. Please ensure proper format."
            }
        )

    db.insert_location(lat, lon)

    return jsonify(
        {
            "success": True,
            "message": f"Tracking location {lat}, {lon} for 72-hour forecasting updates."
        }
    )


@app.route("/retrieve-forecast", methods=["POST"])
def retrieve_forecast():
    request_data = request.get_json()
    if not request_data:
        return jsonify({"error": True, "message": "Request body is required."})

    validated_payload, error_messages = v.validate_forecast_payload(request_data)

    if "lat" in validated_payload and "lon" in validated_payload:
        row_id, msg = db.check_location_is_present(
            validated_payload["lat"], validated_payload["lon"]
        )
        if len(row_id) == 0:
            error_messages.append(msg)

    if len(error_messages) > 0:
        return jsonify({"error": True, "message": error_messages})

    response = db.retrieve_matching_data(validated_payload)
    return jsonify({"data": response})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
