import os
import time
from datetime import datetime, timezone

import psycopg
import requests
from dotenv import load_dotenv
from google.transit import gtfs_realtime_pb2

load_dotenv()

URL = "https://api.entur.io/realtime/v1/gtfs-rt/trip-updates"
HEADERS = {"ET-Client-Name": "ara-transitdelay"}

TRIP_REL = gtfs_realtime_pb2.TripDescriptor.ScheduleRelationship
STOP_REL = gtfs_realtime_pb2.TripUpdate.StopTimeUpdate.ScheduleRelationship


def ts(sec):
    return datetime.fromtimestamp(sec, tz=timezone.utc) if sec else None


def delay(event, s):
    # None hvis Entur ikke sendte verdien, i stedet for en falsk 0
    if s.HasField(event) and getattr(s, event).HasField("delay"):
        return getattr(s, event).delay
    return None


def hent_og_lagre():
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(resp.content)
    feed_ts = ts(feed.header.timestamp)

    rows = []
    for e in feed.entity:
        tu = e.trip_update
        if not tu.trip.route_id.startswith("RUT:"):
            continue
        trip_rel = TRIP_REL.Name(tu.trip.schedule_relationship)
        for s in tu.stop_time_update:
            # innstilt tur overstyrer status per stopp
            rel = trip_rel if trip_rel == "CANCELED" else STOP_REL.Name(s.schedule_relationship)
            rows.append((
                feed_ts, tu.trip.trip_id, tu.trip.route_id, tu.trip.start_date,
                s.stop_id, s.stop_sequence,
                delay("arrival", s), delay("departure", s), rel,
            ))

    with psycopg.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        dbname=os.environ["DB_NAME"],
    ) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO transit_delay
                   (feed_timestamp, trip_id, route_id, start_date, stop_id,
                    stop_sequence, arrival_delay, departure_delay, schedule_relationship)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                rows,
            )
    print(f"{datetime.now():%H:%M:%S}  satte inn {len(rows)} rader")


if __name__ == "__main__":
    while True:
        try:
            hent_og_lagre()
        except Exception as e:
            print("Feil:", e)
        time.sleep(60)