"""Contracts and shard routing without external services."""

import unittest
from datetime import date
from unittest.mock import patch

from app import handlers, streamer


class FakeDB:
    def __init__(self):
        self.queries = []

    def rows(self, sql, params):
        self.queries.append((sql, params))
        if "dim_realty_dist" in sql:
            return [{"id": 1}]
        if "count()" in sql:
            return [{"count": 2}]
        if "fact_meter_readings_dist" in sql:
            return [{"reading_date": "2026-10-01", "day_kw": 1250}]
        return [{"price": 100, "invoice_deadline": "2026-11-10",
                 "created_at": "2026-11-05 12:00:00"}]


class HandlerTests(unittest.TestCase):
    def test_readings_use_distributed_final_and_inclusive_period(self):
        db = FakeDB()
        status, body = handlers.get_readings(
            db, 1, {"date_from": ["2026-10-01"], "date_to": ["2026-10-31"]})
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], 1)
        self.assertIn("fact_meter_readings_dist FINAL", db.queries[1][0])
        self.assertIn("reading_date <=", db.queries[1][0])
        self.assertEqual(handlers.get_readings(db, 1, {"date_from": ["bad"]})[0], 400)

    def test_payments_count_and_pagination(self):
        db = FakeDB()
        status, body = handlers.get_payments(db, 1, {"limit": ["1"], "offset": ["1"]})
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], 2)
        self.assertEqual(len(body["payments"]), 1)
        self.assertIn("fact_payments_dist", db.queries[2][0])
        self.assertEqual(handlers.get_payments(db, 1, {"limit": ["-1"]})[0], 400)

    def test_shard_mapping_and_partial_payment(self):
        self.assertEqual([streamer.shard_for(i) for i in (1, 2, 3, 4)], [1, 2, 3, 1])
        invoice = {"realty_id": 10, "user_id": 10, "price": 101,
                   "invoice_deadline": "2026-11-10"}
        rows = streamer.payments_for(invoice)
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(row["price"] for row in rows), 101)

    def test_stream_interleaves_all_shard_topics(self):
        class FakeProducer:
            def __init__(self):
                self.topics = []

            def produce(self, topic, **kwargs):
                self.topics.append(topic)

            def poll(self, _timeout):
                pass

            def flush(self, _timeout):
                return 0

        producer = FakeProducer()
        bills = [{"realty_id": i, "user_id": i, "price": 100,
                  "invoice_deadline": "2026-11-10"} for i in (1, 2, 3)]
        with (patch.object(streamer, "START", date(2026, 10, 1)),
              patch.object(streamer, "END", date(2026, 10, 2)),
              patch.object(streamer, "REALTY_COUNT", 3),
              patch.object(streamer, "invoices", return_value=bills)):
            streamer.stream(producer)
        for shard in (1, 2, 3):
            self.assertIn(f"gauges_shard{shard}", producer.topics)
            self.assertIn(f"payments_shard{shard}", producer.topics)


if __name__ == "__main__":
    unittest.main()
