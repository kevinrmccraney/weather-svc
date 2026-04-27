import time
from datetime import datetime, timezone
import db

# 60 minutes in seconds
SCHEDULE_INTERVAL = 3600

def scheduler_loop():
    next_run = time.time()

    while True:
        now = time.time()

        if now >= next_run:
            try:
                print(f"[scheduler] starting load at {datetime.now(timezone.utc).isoformat()}")
                db.load_hourly_data()
                print(f"[scheduler] finished load at {datetime.now(timezone.utc).isoformat()}")
            except Exception as e:
                print(f"[scheduler] error: {e}")

            next_run += SCHEDULE_INTERVAL

        remaining = max(0, next_run - time.time())
        time.sleep(min(remaining, 1))

if __name__ == "__main__":
    db.init_db()
    scheduler_loop()