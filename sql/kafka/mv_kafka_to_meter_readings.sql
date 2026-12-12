CREATE MATERIALIZED VIEW IF NOT EXISTS energosbyt.mv_kafka_to_meter_readings_shard__SHARD__
TO energosbyt.fact_meter_readings AS
SELECT realty_id, user_id, tariff_id, gauge_id, reading_date, day_kw, night_kw, created_at
FROM energosbyt.kafka_gauge_readings_shard__SHARD__;
