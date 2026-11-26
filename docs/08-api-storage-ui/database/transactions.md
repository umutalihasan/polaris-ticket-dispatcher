# Транзакционные контракты

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Ниже исходный v1. [Транзакции двух профилей](../dual-profile/transactions.md), [schema-v2](../dual-profile/database/schema-v2.sql). Scope и same-profile FK расширяют, но не заменяют CAS, replay-first и lock order. Новая схема для пустой тестовой БД, не migration.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Изоляция Read Committed; одна SQL-команда для detail projection. Не держать DB transaction во время ML HTTP. Все записи результата - после проверки текущей авторизации и epoch. Lock order: epoch gate (если нужен) → command → ticket → operation. Candidate recovery ID читается без lock, затем повторная проверка под lock.

## Create
В одной транзакции: reserve key (unique principal/epoch/key), сравнить HMAC и проверить terminal replay, вставить ticket и terminal receipt; commit до 201. Если rollback подтверждён, возможна одна повторная попытка в бюджете. Неизвестный commit - lookup.

## Predict
T1: reserve command, lock ticket, проверить running operation, создать running operation с монотонным attempt_no в рамках ticket; commit. ML вызов вне T1. T2: lock command→ticket→operation; повторно проверить running и clock_timestamp после lock. При принятии до deadline - insert prediction + succeeded operation + succeeded command; иначе timed_out + failed command без prediction. Commit атомарен. Terminal operation повторно не меняется. Recovery startup/periodic выполняет ту же terminalization. Success admission до deadline не гарантирует физический commit к deadline.

## SaveDecision
Reserve command; terminal same-key replay перед CAS (но после текущей авторизации). Lock ticket; compare expected_version; при conflict сохранить failed receipt, commit и 409. Проверить contextual FK. No-op только при совпадении actor, department, priority, basis и актуальной версии. Иначе append revision N+1, обновить pointer+version, settle command в одной транзакции. В ответе revision - строка. Нельзя автоматически rebase или retry после conflict.

## Projection
Один SELECT с lateral join для latest operation (attempt_no DESC), latest successful prediction через attempt_no, current decision по pointer и decision_basis_prediction по prediction_id. Никогда не использовать receipt старой команды как актуальную projection.

## Enforcement boundaries
DDL обеспечивает FK, unique, presence и enum. Atomic cross-table success/timeout, immutable terminal state, lock order и права runtime требуют implementation и интеграционных тестов. SQL не запускался в PostgreSQL. Identity/session storage, exact migration role grants, epoch initialization - открытые задачи №10.

## Уточнения 8.10
Revision BIGINT имеет конечную границу; при N=9223372036854775807 нельзя увеличивать версию или обходить CAS. До реализации требуется согласовать terminal code для исчерпания revision. При failed command сохраняется HTTP 4xx/5xx и терминальный Problem; transport failure сам по себе не является failed. Временные метки используют wall clock, проверка дедлайна после блокировки; ограничение ожидания в процессе использует monotonic clock. Не заявлять физический commit до deadline. CHECK не заменяет атомарный use case и проверку DB privileges.
