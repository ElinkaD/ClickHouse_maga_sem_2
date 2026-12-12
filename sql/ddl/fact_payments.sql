CREATE TABLE IF NOT EXISTS energosbyt.fact_payments ON CLUSTER energosbyt (
    realty_id UInt64,
    user_id UInt64,
    price UInt64,
    invoice_deadline Date,
    created_at DateTime
) ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/fact_payments', '{replica}')
PARTITION BY toYYYYMM(invoice_deadline)
ORDER BY (realty_id, invoice_deadline, created_at);
