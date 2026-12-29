CREATE TABLE IF NOT EXISTS energosbyt.kafka_payments_shard__SHARD__ (
    realty_id UInt64,
    user_id UInt64,
    price UInt64,
    invoice_deadline Date,
    created_at DateTime
) ENGINE = Kafka SETTINGS
    kafka_broker_list = 'energosbyt_kafka:29092',
    kafka_topic_list = 'payments_shard__SHARD__',
    kafka_group_name = 'clickhouse_payments_shard__SHARD__',
    kafka_format = 'JSONEachRow',
    kafka_num_consumers = 1,
    kafka_max_block_size = 1000;
