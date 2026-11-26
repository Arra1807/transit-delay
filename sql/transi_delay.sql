
truncate transit_delay;

drop view target;

drop table transit_delay;

select * from transit_delay;

select * from transit_delay
where schedule_relationship <> 'SCHEDULED';

drop view if exists target;

CREATE MATERIALIZED VIEW target AS
SELECT DISTINCT on (trip_id, start_date, stop_sequence)
	trip_id, start_date, stop_sequence, stop_id, schedule_relationship, route_id, arrival_delay as actual_delay
from transit_delay
where arrival_delay between -600 and 3600
and fetched_at between '2026-11-10' and '2026-11-13'
order by trip_id, start_date, stop_sequence, fetched_at DESC;

select * from target
where schedule_relationship <> 'SCHEDULED';

SELECT min(actual_delay), max(actual_delay),
	avg(actual_delay)
from target;

select percentile_cont(array[0.01, 0.25, 0.5, 0.75, 0.99])
	within group (order by actual_delay) as persentiler
from target
where actual_delay between -600 and 3600;


select count(distinct fetched_at) as antall_hentinger, 
	min(fetched_at) as første,
	max(fetched_at) as siste
from transit_delay;


