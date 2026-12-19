CREATE TABLE IF NOT EXISTS energosbyt.fact_payments_dist ON CLUSTER energosbyt AS energosbyt.fact_payments ENGINE = Distributed(energosbyt, energosbyt, fact_payments, (realty_id - 1) % 3);
