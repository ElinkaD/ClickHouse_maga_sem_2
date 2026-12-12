CREATE TABLE IF NOT EXISTS energosbyt.fact_meter_readings ON CLUSTER energosbyt (
    realty_id UInt64,
    user_id UInt64,
    tariff_id UInt64,
    gauge_id UInt64,
    reading_date Date,
    day_kw UInt32,
    night_kw UInt32,
    created_at DateTime
) ENGINE = ReplicatedReplacingMergeTree('/clickhouse/tables/{shard}/fact_meter_readings', '{replica}', created_at)
PARTITION BY toYYYYMM(reading_date)
ORDER BY (realty_id, reading_date);
