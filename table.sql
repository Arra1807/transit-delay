DROP TABLE transit_delay;

select column_name, data_type
from information_schema.columns
where table_name= 'transit_delay';


CREATE TABLE transit_delay(
	id              BIGSERIAL PRIMARY KEY,
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    feed_timestamp  TIMESTAMPTZ,
    trip_id         TEXT,
    route_id        TEXT,
    start_date      TEXT,
	stop_id         TEXT,
    stop_sequence   INT,
    arrival_delay   INT,
    departure_delay INT,
    arrival_time    TIMESTAMPTZ
	);

	