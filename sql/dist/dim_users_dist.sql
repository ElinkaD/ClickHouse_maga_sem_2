CREATE TABLE IF NOT EXISTS energosbyt.dim_users_dist ON CLUSTER energosbyt AS energosbyt.dim_users ENGINE = Distributed(energosbyt, energosbyt, dim_users, id);
