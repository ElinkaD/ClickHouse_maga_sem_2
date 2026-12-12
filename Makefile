.PHONY: prepare run rund services schema gen load setup teardown test stop clean topics consumers streamer-start streamer-stop
.DEFAULT_GOAL = run
ifeq ($(OS),Windows_NT)
PYTHON ?= python
else
PYTHON ?= python3
endif

# Ensure non-root Keeper, Kafka, Grafana and Prometheus can write to bind mounts on Linux.
prepare:
	$(PYTHON) -m app.prepare

# Runs all services in detached mode.
run: prepare
	docker compose --env-file .env.local up -d --build

# Runs all services without detached mode (for debugging).
rund: prepare
	docker compose --env-file .env.local up --build

# Shows all service statuses.
services:
	docker compose --env-file .env.local ps

# Creates the database and applies DDL from sql/ddl/.
schema:
	$(PYTHON) -m app.admin schema

gen:
	$(PYTHON) -m app.generate

load:
	$(PYTHON) -m app.admin load

setup:
	$(MAKE) topics
	$(MAKE) schema
	$(MAKE) gen
	$(MAKE) load
	$(MAKE) consumers

topics:
	$(PYTHON) -m app.admin topics

consumers:
	$(PYTHON) -m app.admin consumers

streamer-start:
	docker compose --env-file .env.local --profile manual up -d --build --no-deps energosbyt_streamer

streamer-stop:
	docker compose --env-file .env.local --profile manual stop energosbyt_streamer

teardown: streamer-stop
	$(PYTHON) -m app.admin teardown

test:
	$(PYTHON) -m unittest discover -s tests -v

# Stops all running services.
stop:
	docker compose --env-file .env.local down

# Removes containers; bind-mounted data in volume/ remains on disk.
clean:
	docker compose --env-file .env.local down -v
