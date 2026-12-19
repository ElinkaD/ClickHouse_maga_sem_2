CREATE TABLE IF NOT EXISTS energosbyt.fact_invoice_dist ON CLUSTER energosbyt AS energosbyt.fact_invoice ENGINE = Distributed(energosbyt, energosbyt, fact_invoice, (realty_id - 1) % 3);
