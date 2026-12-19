CREATE TABLE IF NOT EXISTS energosbyt.fact_invoice ON CLUSTER energosbyt (
    realty_id UInt64,
    user_id UInt64,
    tariff_id UInt64,
    gauge_id UInt64,
    day_kw UInt32,
    night_kw UInt32,
    price UInt64, -- Копейки
    deadline Date,
    created_at DateTime
) ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/fact_invoice', '{replica}')
ORDER BY (realty_id, created_at);
