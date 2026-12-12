CREATE TABLE IF NOT EXISTS energosbyt.kafka_gauge_readings_shard__SHARD__ (
    realty_id UInt64,
    user_id UInt64,
    tariff_id UInt64,
    gauge_id UInt64,
    reading_date Date,
    day_kw UInt32,
    night_kw UInt32,
    created_at DateTime
) ENGINE = Kafka SETTINGS
    kafka_broker_list = 'energosbyt_kafka:29092',
    kafka_topic_list = 'gauges_shard__SHARD__',
    kafka_group_name = 'clickhouse_gauges_shard__SHARD__',
    kafka_format = 'JSONEachRow',
    kafka_num_consumers = 1,
    kafka_max_block_size = 1000;
