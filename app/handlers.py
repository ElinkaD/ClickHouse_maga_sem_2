"""Read-only HTTP handlers backed by Distributed cluster tables."""

import re
from datetime import date

from .clickhouse import ClickHouse

NOT_FOUND = (404, {"message": "Not found"})


def _invalid(name: str) -> tuple[int, dict]:
    return 400, {"message": f'invalid "{name}" parameter'}


def _date(value: object) -> date | None:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _realty_exists(db: ClickHouse, realty_id: int) -> bool:
    return bool(db.rows(
        "SELECT id FROM energosbyt.dim_realty_dist WHERE id = {id:UInt64} LIMIT 1",
        {"id": realty_id},
    ))


def get_readings(db: ClickHouse, realty_id: int,
                 params: dict[str, list[str]]) -> tuple[int, dict | None]:
    dates = {name: _date(params.get(name, [None])[0])
             for name in ("date_from", "date_to")}
    for name, value in dates.items():
        if value is None:
            return _invalid(name)
    if dates["date_from"] > dates["date_to"]:
        return _invalid("date_from")
    if not _realty_exists(db, realty_id):
        return NOT_FOUND
    rows = db.rows(
        """SELECT reading_date, user_id, tariff_id, gauge_id, day_kw, night_kw
           FROM energosbyt.fact_meter_readings_dist FINAL
           WHERE realty_id = {realty_id:UInt64}
             AND reading_date >= {date_from:Date}
             AND reading_date <= {date_to:Date}
           ORDER BY reading_date""",
        {"realty_id": realty_id,
         "date_from": dates["date_from"].isoformat(),
         "date_to": dates["date_to"].isoformat()},
    )
    return 200, {"readings": rows, "count": len(rows)}


def get_payments(db: ClickHouse, realty_id: int,
                 params: dict[str, list[str]]) -> tuple[int, dict | None]:
    page = {}
    for name, default in (("limit", "10"), ("offset", "0")):
        value = params.get(name, [default])[0]
        if (not isinstance(value, str) or len(value) > 20
                or not value.isascii() or not value.isdecimal()
                or int(value) >= 2**64):
            return _invalid(name)
        page[name] = int(value)
    if not _realty_exists(db, realty_id):
        return NOT_FOUND
    count = db.rows(
        "SELECT count() AS count FROM energosbyt.fact_payments_dist WHERE realty_id = {realty_id:UInt64}",
        {"realty_id": realty_id},
    )[0]["count"]
    rows = db.rows(
        """SELECT price, invoice_deadline, created_at
           FROM energosbyt.fact_payments_dist
           WHERE realty_id = {realty_id:UInt64}
           ORDER BY created_at DESC
           LIMIT {limit:UInt64} OFFSET {offset:UInt64}""",
        {"realty_id": realty_id, **page},
    )
    return 200, {"payments": rows, "count": int(count)}
