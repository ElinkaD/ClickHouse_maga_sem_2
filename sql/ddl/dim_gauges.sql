CREATE TABLE IF NOT EXISTS energosbyt.dim_gauges ON CLUSTER energosbyt (
    id UInt64,
    name String,
    country String,
    created_at DateTime
) ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/dim_gauges', '{replica}')
ORDER BY id;
