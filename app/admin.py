"""Cluster schema, Kafka consumers, CSV loading, and teardown."""

import argparse
import subprocess
import time

from .clickhouse import ClickHouse
from .config import ROOT
from .generate import TABLES

SQL_DIR = ROOT / "sql"
DATA_DIR = ROOT / "data"


def wait_for_clickhouse(client: ClickHouse) -> None:
    for attempt in range(120):
        try:
            client.execute("SELECT 1", database="default")
            return
        except (OSError, RuntimeError):
            if attempt == 119:
                raise RuntimeError("ClickHouse was not ready after 120 seconds")
            time.sleep(1)


def topics() -> None:
    for kind in ("gauges", "payments"):
        for shard in (1, 2, 3):
            command = [
                "docker", "compose", "--env-file", ".env.local", "exec", "-T",
                "energosbyt_kafka", "kafka-topics", "--bootstrap-server", "localhost:9092",
                "--create", "--if-not-exists", "--partitions", "1",
                "--replication-factor", "1", "--topic", f"{kind}_shard{shard}",
            ]
            for attempt in range(30):
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
                if result.returncode == 0:
                    print(f"Created {kind}_shard{shard}")
                    break
                if attempt == 29:
                    raise RuntimeError(f"Cannot create topic: {result.stderr.strip()}")
                time.sleep(2)


def schema(client: ClickHouse) -> None:
    client.execute("CREATE DATABASE IF NOT EXISTS energosbyt ON CLUSTER energosbyt", database="default")
    for directory in ("ddl", "dist"):
        for path in sorted((SQL_DIR / directory).glob("*.sql")):
            client.execute(path.read_text(encoding="utf-8"))
            print(f"Created {path.stem}")


def kafka_consumers() -> None:
    templates = ("kafka_gauge_readings", "kafka_payments",
                 "mv_kafka_to_meter_readings", "mv_kafka_to_payments")
    for shard, port in ((1, 8123), (2, 8125), (3, 8127)):
        client = ClickHouse(port=port)
        wait_for_clickhouse(client)
        for name in templates:
            sql = (SQL_DIR / "kafka" / f"{name}.sql").read_text(encoding="utf-8")
            client.execute(sql.replace("__SHARD__", str(shard)))
        print(f"Created Kafka consumers on shard {shard}")


def load(client: ClickHouse) -> None:
    files = {table: DATA_DIR / f"{table}.csv" for table in TABLES}
    missing = [str(path) for path in files.values() if not path.is_file()]
    if missing:
        raise RuntimeError("Missing CSV files: " + ", ".join(missing))
    for table in TABLES:
        client.execute(f"TRUNCATE TABLE energosbyt.{table} ON CLUSTER energosbyt SYNC")
    for table, path in files.items():
        start = time.perf_counter()
        client.insert_csv(f"energosbyt.{table}_dist", path)
        print(f"Loaded {table} in {time.perf_counter() - start:.1f} seconds")


def teardown(client: ClickHouse) -> None:
    for shard, port in ((1, 8123), (2, 8125), (3, 8127)):
        local = ClickHouse(port=port)
        for name in (f"mv_kafka_to_meter_readings_shard{shard}",
                     f"mv_kafka_to_payments_shard{shard}",
                     f"kafka_gauge_readings_shard{shard}",
                     f"kafka_payments_shard{shard}"):
            local.execute(f"DROP TABLE IF EXISTS energosbyt.{name} SYNC")
    client.execute("DROP DATABASE IF EXISTS energosbyt ON CLUSTER energosbyt SYNC", database="default")
    print("Dropped energosbyt on all cluster nodes")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("schema", "topics", "consumers", "load", "teardown"))
    command = parser.parse_args().command
    if command == "topics":
        topics()
        return
    client = ClickHouse()
    wait_for_clickhouse(client)
    {"schema": schema, "consumers": lambda _: kafka_consumers(),
     "load": load, "teardown": teardown}[command](client)


if __name__ == "__main__":
    main()
