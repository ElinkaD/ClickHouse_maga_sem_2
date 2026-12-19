CREATE TABLE IF NOT EXISTS energosbyt.dim_tariffs_dist ON CLUSTER energosbyt AS energosbyt.dim_tariffs ENGINE = Distributed(energosbyt, energosbyt, dim_tariffs, id);
