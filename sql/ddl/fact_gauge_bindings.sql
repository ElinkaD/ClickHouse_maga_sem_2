CREATE TABLE IF NOT EXISTS energosbyt.fact_gauge_bindings ON CLUSTER energosbyt (
    gauge_id UInt64,
    realty_id UInt64,
    created_at DateTime,
    sign Int8, -- 1: установка, -1: аннулирование
    version UInt64
) ENGINE = ReplicatedVersionedCollapsingMergeTree('/clickhouse/tables/{shard}/fact_gauge_bindings', '{replica}', sign, version)
ORDER BY (realty_id, gauge_id);
