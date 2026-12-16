"""Summarize one synthetic playback session by minute and device."""
import csv
from pathlib import Path
import sqlite3

THRESHOLD = 5


def analyze(path, threshold=THRESHOLD):
    db = sqlite3.connect(":memory:")
    try:
        db.execute("""CREATE TABLE playback (
            minute_utc TEXT, device TEXT, attempts INTEGER, failures INTEGER,
            CHECK (attempts >= 0 AND failures BETWEEN 0 AND attempts))""")
        with open(path, newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                db.execute("INSERT INTO playback VALUES (?, ?, ?, ?)",
                           (row["minute_utc"], row["device"],
                            int(row["attempts"]), int(row["failures"])))
        # Sum counts first so larger batches receive the correct weight.
        rates = db.execute("""
            SELECT minute_utc, device, 100.0 * SUM(failures) / NULLIF(SUM(attempts), 0)
            FROM playback GROUP BY minute_utc, device ORDER BY minute_utc, device
        """)
        return [(minute, device, rate, rate is not None and rate >= threshold)
                for minute, device, rate in rates]
    finally:
        db.close()


if __name__ == "__main__":
    results = analyze(Path(__file__).with_name("playback.csv"))
    print(f"StreamGuard | simulated data | alert at {THRESHOLD}% or higher")
    for minute, device, rate, alert in results:
        if rate is None:
            print(f"{minute} UTC  {device:8}     N/A  NO DATA")
            continue
        print(f"{minute} UTC  {device:8} {rate:6.2f}%  {'ALERT' if alert else 'OK'}")
    print("Alerts:", sum(row[3] for row in results))
