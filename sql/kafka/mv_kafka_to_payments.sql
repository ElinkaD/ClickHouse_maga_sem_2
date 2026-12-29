CREATE MATERIALIZED VIEW IF NOT EXISTS energosbyt.mv_kafka_to_payments_shard__SHARD__
TO energosbyt.fact_payments AS
SELECT realty_id, user_id, price, invoice_deadline, created_at
FROM energosbyt.kafka_payments_shard__SHARD__;
