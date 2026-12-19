# Лабораторный проект

[![labs](https://github.com/ElinkaD/ClickHouse_maga_sem_2/actions/workflows/energosbyt.energosbyt.lab.yml/badge.svg)](https://github.com/ElinkaD/ClickHouse_maga_sem_2/actions/workflows/energosbyt.energosbyt.lab.yml)

Backend-сервис вымышленной ЖКХ-компании «ЭнергоСбыт» для курса «Архитектура систем обработки больших данных». Лабораторные работы развивают один проект: от SCD в ClickHouse до кластера и потока Kafka.

## Лабораторные работы

| Работа | Что реализовано | Подробности |
| --- | --- | --- |
| №1 — SCD в ClickHouse | Генерация и загрузка данных, таблицы с историей изменений, HTTP API | [README лабораторной №1](docs/lab1/README.md) |
| №2 — кластер ClickHouse и Kafka | 3 шарда по 2 реплики, поток показаний и платежей, мониторинг | [README лабораторной №2](docs/lab2/README.md) |

Текущая ветка содержит реализацию лабораторной №2. Для запуска:

```sh
make run
make setup
make streamer-start
```

Команда `make kafka-schema` создаёт топики Kafka, Kafka-таблицы и материализованные представления. Остальные команды, схема данных и способы проверки описаны в [README лабораторной №2](docs/lab2/README.md).

Технические задания: [лабораторная №1](https://github.com/sitnikovik/abds/tree/master/lab/01), [лабораторная №2](https://github.com/sitnikovik/abds/tree/master/lab/02). Правила работы с репозиторием — в [CONTRIBUTING.md](CONTRIBUTING.md).
