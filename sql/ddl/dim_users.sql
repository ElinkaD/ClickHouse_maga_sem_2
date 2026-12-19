CREATE TABLE IF NOT EXISTS energosbyt.dim_users ON CLUSTER energosbyt (
    id UInt64,
    fio String, -- SCD 1: новое значение заменяет прежнее
    phone String, -- SCD 3: текущий телефон
    phone_prev String, -- SCD 3: предыдущий телефон
    created_at DateTime,
    updated_at DateTime
) ENGINE = ReplicatedReplacingMergeTree('/clickhouse/tables/{shard}/dim_users', '{replica}', updated_at)
ORDER BY id;
