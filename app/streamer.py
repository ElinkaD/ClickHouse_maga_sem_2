"""Replay three years of daily readings and invoice payments into shard topics."""

from __future__ import annotations

import csv
import json
import math
import random
import time
from datetime import date, timedelta

from .config import ROOT, setting
from .generate import END, REALTY_COUNT, REPLACEMENT_DATE, START


def shard_for(realty_id: int) -> int:
    return (realty_id - 1) % 3 + 1


def invoices() -> list[dict]:
    path = ROOT / "data" / "fact_invoice.csv"
    if not path.is_file():
        raise RuntimeError("Run make gen and make load before streamer-start")
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.reader(source))
    result = [{"realty_id": int(row[0]), "user_id": int(row[1]),
               "price": int(row[6]), "invoice_deadline": row[7]} for row in rows]
    result.sort(key=lambda row: (row["invoice_deadline"], row["realty_id"]))
    return result


def payments_for(invoice: dict) -> list[dict]:
    realty_id = invoice["realty_id"]
    deadline = date.fromisoformat(invoice["invoice_deadline"])
    category = (realty_id + deadline.month) % 10
    if category == 0:  # unpaid debt
        return []
    first_day = deadline - timedelta(days=5)
    if category == 1:  # two partial payments
        amounts = (invoice["price"] // 2, invoice["price"] - invoice["price"] // 2)
    else:
        amounts = (invoice["price"],)
    return [{**invoice, "price": amount,
             "created_at": f"{first_day + timedelta(days=offset)} 12:00:00"}
            for offset, amount in enumerate(amounts)]


DELIVERY_ERRORS: list[str] = []


def _delivered(error, _message) -> None:
    if error is not None and len(DELIVERY_ERRORS) < 10:
        DELIVERY_ERRORS.append(str(error))


def send(producer: Producer, kind: str, record: dict) -> None:
    topic = f"{kind}_shard{shard_for(record['realty_id'])}"
    payload = json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode()
    while True:
        try:
            producer.produce(topic, value=payload, key=str(record["realty_id"]),
                             on_delivery=_delivered)
            return
        except BufferError:
            producer.poll(0.1)


def stream(producer: Producer) -> None:
    bills = invoices()
    days = (END - START).days + 1
    bills_per_day = math.ceil(len(bills) / days)
    bill_index = 0
    rngs = [random.Random(20231101 + realty_id)
            for realty_id in range(1, REALTY_COUNT + 1)]
    counters = [[0, 0] for _ in range(REALTY_COUNT)]
    current = START
    sent = 0
    while current <= END:
        for index in range(REALTY_COUNT):
            realty_id = index + 1
            rng = rngs[index]
            counters[index][0] += rng.randint(3, 10)
            counters[index][1] += rng.randint(1, 5)
            gauge_id = (REALTY_COUNT + 1 + realty_id // 20
                        if realty_id % 20 == 0 and current >= REPLACEMENT_DATE
                        else (1 if realty_id == 1 else realty_id + 1))
            reading = {
                "realty_id": realty_id, "user_id": realty_id, "tariff_id": 1,
                "gauge_id": gauge_id, "reading_date": current.isoformat(),
                "day_kw": counters[index][0], "night_kw": counters[index][1],
                "created_at": f"{current} 12:00:00",
            }
            send(producer, "gauges", reading)
            sent += 1
            if rng.random() < 0.03:
                send(producer, "gauges", {**reading, "day_kw": reading["day_kw"] + 1,
                                          "created_at": f"{current} 13:00:00"})
                sent += 1
            if sent % 5000 == 0:
                producer.poll(0)

        for invoice in bills[bill_index:bill_index + bills_per_day]:
            for payment in payments_for(invoice):
                send(producer, "payments", payment)
        bill_index += bills_per_day
        if current.day == 1:
            print(f"Streamed through {current}: {sent} readings", flush=True)
        current += timedelta(days=1)
    remaining = producer.flush(120)
    if remaining:
        raise RuntimeError(f"Kafka still has {remaining} unsent messages")
    if DELIVERY_ERRORS:
        raise RuntimeError("Kafka delivery failed: " + "; ".join(DELIVERY_ERRORS))
    print(f"Finished: {sent} readings, {len(bills)} invoices considered", flush=True)


def main() -> None:
    from confluent_kafka import Producer

    producer = Producer({
        "bootstrap.servers": f"{setting('KAFKA_HOST')}:{setting('KAFKA_PORT')}",
        "client.id": "energosbyt-streamer", "linger.ms": 50,
        "batch.num.messages": 5000, "queue.buffering.max.messages": 100000,
        "compression.type": "lz4", "acks": "all",
    })
    started = time.monotonic()
    stream(producer)
    print(f"Elapsed: {time.monotonic() - started:.1f}s", flush=True)


if __name__ == "__main__":
    main()
