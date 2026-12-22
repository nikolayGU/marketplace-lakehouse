# 24. Аудит показательности, 22.12.2026

Три `auditor` по дереву `0f6690f`, только чтение: документация глазами нового читателя, ошибки в
коде, безопасность. Высоких ошибок и дыр нет. Работа разбита на четыре пакета.

## Пакет 1, README и сайт: закрыт 22.12, коммит `d100dde`

Ссылка на GitHub и данные для превью на каждой странице сайта, обзорная схема D22, новый верх README,
путь Quick start до дашборда, `SECURITY.md`, дополнения к ADR-026 (уязвимости MinIO без открытого
исправления) и ADR-029 (replayer и `mc` под root, DNS rebinding). Ревью в два круга, итог и проверки
в «Состоянии» `docs/HANDOFF.md`.

## Пакет 3, проверки chaos и smoke: закрыт 22.12, коммит `296b624`

`require_cdc` в `scripts/chaos/lib.sh`: `postgres-restart.sh`, `kafka-down.sh` и (следующим коммитом)
`connect-pause.sh` без CDC-событий в окне сбоя выходят с `inconclusive`. Smoke играет два круга и требует UPDATE и DELETE по ключам, которые silver
уже слил: прогон 51020039257 зелёный, 31 update и 1 delete. По bronze прежние прогоны 23.10 и 29.10 шли
с трафиком. Вживую новые chaos-скрипты не запускались. Не сделано: профиль `stateful` (ниже).

## Не начато

- Пакет 2, безопасность: `USER` в `oltp/Dockerfile`; права 0600 до записи в `scripts/make_env.py:75`;
  `uv lock -P certifi -P filelock -P msgpack -P opentelemetry-api -P virtualenv`; `no-new-privileges`
  в compose; пробелы «Not covered» в `docs/supply-chain.md` (зависимости справочника, плагин Grafana,
  бинарник gitleaks). Настройки GitHub только по «ок»: Dependabot alerts (после `uv.lock`), ruleset
  без удаления и force-push на `main` и теги `v*`, homepage, своя картинка превью репозитория.
- Остаток пакета 3: обслуживание silver падает без профиля `stateful`
  (`airflow/dags/lakehouse/settings.py:44`, `orders_per_minute`).
- Пакет 4, стенд: gold и Superset на выборке, снимок Grafana во время отказа для README.

## Не проверено

- Вид превью ссылки в Telegram: владелец проверяет, отправив ссылку себе.
- DNS rebinding на стенде не воспроизводился, новые версии chaos-скриптов не запускались.
