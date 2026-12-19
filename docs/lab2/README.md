# Лабораторная работа №2 — кластер ClickHouse и поток Kafka

Реализация [задания](https://github.com/sitnikovik/abds/tree/master/lab/02) для «ЭнергоСбыта». Конфигурация Keeper, макросов и `Distributed`.

## Запуск

Нужны Docker Compose, Python 3.12+ и `make`. Из корня репозитория:

```sh
make run
make setup
make streamer-start
```

`make run` подготавливает каталоги `volume/` для сервисов с непривилегированными пользователями и поднимает 3 Keeper, 6 ClickHouse, Kafka, Kafka UI, kafka-exporter, Prometheus, Grafana и HTTP-сервис. `make setup` последовательно выполняет `schema`, `kafka-schema`, `gen` и `load`: создаёт базу, локальные таблицы и `Distributed`-обёртки, затем 6 топиков Kafka, Kafka-таблицы и материализованные представления на `ch1`, `ch3`, `ch5`, после чего генерирует и загружает CSV. `make kafka-schema` можно запустить отдельно после `make schema`. `make streamer-start` запускает продюсер в фоне. `make streamer-stop` останавливает поток; `make teardown` удаляет базу на всех узлах; `make stop` останавливает контейнеры. Повторный `make load` очищает и загружает заново только статические таблицы. Повторный запуск стримера повторно отправляет поток. `make teardown && make setup` пересоздаёт таблицы, но не очищает сообщения и offsets в Kafka.

Локальные адреса: API `http://localhost:8080`, Kafka UI `http://localhost:8081`, Prometheus `http://localhost:9090`, Grafana `http://localhost:3000` (`admin`/`admin`). Настройки подключения находятся в `.env.local` и предназначены только для локальной лабораторной среды.

## Данные и движки

`make gen` создаёт CSV в `data/`: 1 000 объектов, 1 000 пользователей, 1 051 счётчик, 2 версии тарифа, привязки и 36 000 счетов. Период: 2023-11-01 … 2026-10-31. Показания и платежи в CSV не создаются: `app.streamer` публикует дневные показания и платежи в `gauges_shard1..3` и `payments_shard1..3` в `JSONEachRow`. Показания и платежи перемежаются по мере ускоренного воспроизведения периода. Kafka producer библиотеки `confluent-kafka` использует буфер и отправку батчами.

Локальные таблицы `dim_realty`, `dim_gauges`, `fact_invoice`, `fact_payments` используют `ReplicatedMergeTree`; `dim_tariffs`, `dim_users`, `fact_meter_readings` — `ReplicatedReplacingMergeTree`; `fact_gauge_bindings` — `ReplicatedVersionedCollapsingMergeTree`. Путь репликации — `/clickhouse/tables/{shard}/<table>`, имя реплики — `{replica}`. Для каждой локальной таблицы есть одноимённая `_dist`-обёртка. Факты шардируются по `(realty_id - 1) % 3`, объекты — по `(id - 1) % 3`, поэтому данные объекта лежат на том же шарде. Остальные измерения распределяются по `id`: все версии одной сущности попадают на один шард. Каждый шард содержит 2 реплики, `internal_replication=true`.

Для `fact_meter_readings` партиция — месяц `reading_date`, ключ сортировки `(realty_id, reading_date)`: это позволяет `FINAL` выбрать позднюю корректировку за день. Для `fact_payments` партиция — месяц срока счёта, ключ `(realty_id, invoice_deadline, created_at)`; для счетов ключ `(realty_id, created_at)`. Привязки сортируются по `(realty_id, gauge_id)`, чтобы пара строк `sign=+1/-1` с одинаковой версией схлопывалась. Таблицы измерений сортируются по `id`, тарифы — по `(id, valid_from)` для хранения SCD 2.

Каждый из 3 первых узлов шарда имеет две Kafka-таблицы и два материализованных представления. Представления пишут в локальные реплицируемые факты, вторые реплики получают записи через Keeper. Группы читателей различны: `clickhouse_gauges_shard1..3` и `clickhouse_payments_shard1..3`. Из Kafka-таблиц вручную `SELECT` не выполняется, чтобы не сдвинуть offset.

## API и дашборд

`GET /ping` возвращает `200` с пустым телом. `GET /realty/{id}/readings?date_from=YYYY-MM-DD&date_to=YYYY-MM-DD` читает `fact_meter_readings_dist FINAL`, обе границы включены. `GET /realty/{id}/payments?limit=10&offset=0` читает `fact_payments_dist`, сортирует по `created_at DESC` и возвращает `count` без пагинации. Оба запроса проверяют объект через `dim_realty_dist`. Вставок через API нет.

Grafana автоматически получает Prometheus и ClickHouse datasource. Дашборд содержит состояние 6 узлов ClickHouse и 3 Keeper, lag 6 consumer groups, потребление по месяцам, распределение показаний по шардам, собираемость и топ объектов за последний месяц.

## Ручная проверка сценариев

Команды ниже запускаются после полного `make setup` и `make streamer-start`. Они задают способ проверки; фактические результаты зависят от выполненного прогона.

```sh
# Топология: 3 шарда, у каждого 2 реплики.
docker compose exec energosbyt_ch1 clickhouse-client --query "SELECT shard_num, count() FROM system.clusters WHERE cluster='energosbyt' GROUP BY shard_num ORDER BY shard_num"

# Показания на первых репликах всех трёх шардов.
docker compose exec energosbyt_ch1 clickhouse-client --query "SELECT hostName(), count() FROM cluster('energosbyt', energosbyt.fact_meter_readings) GROUP BY hostName() ORDER BY hostName()"

# Репликация внутри каждого шарда: ch1=ch2, ch3=ch4, ch5=ch6 после выравнивания очереди.
docker compose exec energosbyt_ch1 clickhouse-client --query "SELECT hostName(), count() FROM clusterAllReplicas('energosbyt', energosbyt.fact_meter_readings) GROUP BY hostName() ORDER BY hostName()"

# Шесть Kafka-таблиц существуют только на ch1, ch3, ch5.
docker compose exec energosbyt_ch1 clickhouse-client --query "SELECT hostName(), name, engine_full FROM clusterAllReplicas('energosbyt', system.tables) WHERE database='energosbyt' AND engine='Kafka' ORDER BY hostName(), name"

# Платежей больше нуля, но меньше начислений; есть счета с несколькими платежами.
docker compose exec energosbyt_ch1 clickhouse-client --query "SELECT (SELECT sum(price) FROM energosbyt.fact_payments_dist) AS paid, (SELECT sum(price) FROM energosbyt.fact_invoice_dist) AS charged"
docker compose exec energosbyt_ch1 clickhouse-client --query "SELECT realty_id, invoice_deadline, count() AS n FROM energosbyt.fact_payments_dist GROUP BY realty_id, invoice_deadline HAVING n > 1 LIMIT 5"
```

Для точечной проверки отправьте в `gauges_shard1` JSON-сообщение с `realty_id=1`, действительными `user_id`, `tariff_id`, `gauge_id` и датой периода. Затем запросите локальную `fact_meter_readings` на `ch1` и `ch2`: строка должна появиться на обеих репликах и отсутствовать на шардах 2–3. Отправьте то же показание с более поздним `created_at` и изменённым `day_kw`; `SELECT ... FINAL` и API должны вернуть последнюю версию. Для проверки отказа остановите `energosbyt_ch2`, убедитесь, что строки продолжают поступать на `ch1`, запустите `ch2` и дождитесь равенства счётчиков. После `make streamer-stop` проверьте lag через `kafka-consumer-groups --bootstrap-server localhost:9092 --describe --group clickhouse_gauges_shard1` в контейнере `energosbyt_kafka`.

Локальные проверки кода: `make test` и `docker compose --env-file .env.local config --quiet`.

## Пример результатов локального прогона — 12.12.2026

Ниже зафиксирован один локальный прогон проверок из задания. Числа относятся к этому запуску и при повторной проверке могут отличаться:

| Проверка | Наблюдение |
| --- | --- |
| Топология | 3 шарда × 2 реплики; все 8 локальных таблиц `Replicated*`, все 8 `_dist` — `Distributed` |
| Генерация и поток | 1 000 объектов, 36 000 счетов; продюсер отправил 1 129 120 сообщений с показаниями за 15 с; 36 000 платежных сообщений распределены по 3 топикам |
| Размещение и репликация | после контрольных сообщений `ch1=ch2: 366 068`, `ch3=ch4: 364 968`, `ch5=ch6: 364 968` сырых строк показаний; очереди репликации фактов пусты |
| Consumer lag | после `make streamer-stop` все 6 групп имеют `CURRENT-OFFSET = LOG-END-OFFSET`, `LAG=0` |
| Платежи | оплачено `4 262 426 490` коп., начислено `4 735 939 790` коп.; есть счета с 2 платежами и без платежа |
| Полнота периода | у объекта 1 — 1 096 дат от 2023-11-01 до 2026-10-31; запрос потребления возвращает все 36 месяцев |
| API | `/ping` — 200; показания и платежи — 200; неверные параметры — 400, отсутствующий объект — 404 |
| Мониторинг | Prometheus: 6 ClickHouse, 3 Keeper и Kafka exporter `up`; Grafana: оба datasource работают, дашборд загружен, запросы всех 4 панелей ClickHouse возвращают данные |

Для контрольной проверки маршрутизации и корректировки использованы сообщения ниже. В PowerShell строку JSON можно передать в stdin `kafka-console-producer`:

```powershell
'{"realty_id":1,"user_id":1,"tariff_id":1,"gauge_id":1,"reading_date":"2026-10-31","day_kw":7147,"night_kw":3344,"created_at":"2026-10-31 20:00:00"}' | docker compose exec -T energosbyt_kafka kafka-console-producer --bootstrap-server localhost:9092 --topic gauges_shard1
'{"realty_id":1,"user_id":1,"tariff_id":1,"gauge_id":1,"reading_date":"2026-10-31","day_kw":7148,"night_kw":3345,"created_at":"2026-10-31 21:00:00"}' | docker compose exec -T energosbyt_kafka kafka-console-producer --bootstrap-server localhost:9092 --topic gauges_shard1
docker compose exec -T energosbyt_ch1 clickhouse-client --query "SELECT hostName(), count(), max(day_kw), max(created_at) FROM clusterAllReplicas('energosbyt', energosbyt.fact_meter_readings) FINAL WHERE realty_id=1 AND reading_date='2026-10-31' GROUP BY hostName() ORDER BY hostName()"
```

Первое сообщение с `created_at=20:00` появилось только на `ch1/ch2`; остальные 4 узла его не получили. После второго сообщения `FINAL` на `ch1/ch2` вернуло по одной строке с `day_kw=7148`, `created_at=21:00`, а API вернул ту же версию.

Проверка отказа второй реплики выполнена так:

```powershell
docker compose stop energosbyt_ch2
'{"realty_id":1,"user_id":1,"tariff_id":1,"gauge_id":1,"reading_date":"2026-10-31","day_kw":7149,"night_kw":3346,"created_at":"2026-10-31 22:00:00"}' | docker compose exec -T energosbyt_kafka kafka-console-producer --bootstrap-server localhost:9092 --topic gauges_shard1
docker compose exec -T energosbyt_ch1 clickhouse-client --query "SELECT day_kw, created_at FROM energosbyt.fact_meter_readings FINAL WHERE realty_id=1 AND reading_date='2026-10-31'"
docker compose start energosbyt_ch2
docker compose exec -T energosbyt_ch2 clickhouse-client --query "SELECT day_kw, created_at FROM energosbyt.fact_meter_readings FINAL WHERE realty_id=1 AND reading_date='2026-10-31'"
docker compose exec -T energosbyt_kafka kafka-consumer-groups --bootstrap-server localhost:9092 --describe --all-groups
```

При остановленной `ch2` первая реплика вернула `day_kw=7149`, `created_at=22:00`; после запуска `ch2` вернула ту же строку. Для повторного эксперимента задайте новое `created_at`, которое позже текущей версии: значения из примера уже вставлены.
