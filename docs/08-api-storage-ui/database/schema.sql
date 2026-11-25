-- Проектная схема PostgreSQL. Не выполнять поверх существующей БД.
BEGIN;
CREATE TABLE tickets (
 id uuid PRIMARY KEY, subject text NOT NULL CHECK (char_length(subject) BETWEEN 1 AND 128) CHECK (length(translate(subject, U&'\0009\000A\000B\000C\000D\001C\001D\001E\001F\0020\0085\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000\FEFF', ''))>0), text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 2048) CHECK (length(translate(text, U&'\0009\000A\000B\000C\000D\001C\001D\001E\001F\0020\0085\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000\FEFF', ''))>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), decision_version bigint NOT NULL DEFAULT 0,
 current_decision_id uuid,
 CHECK ((decision_version=0 AND current_decision_id IS NULL) OR (decision_version>0 AND current_decision_id IS NOT NULL))
);
CREATE TABLE prediction_operations (
 id uuid PRIMARY KEY, ticket_id uuid NOT NULL REFERENCES tickets(id),
 status text NOT NULL CHECK (status IN ('running','succeeded','failed','timed_out')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), deadline_at timestamptz NOT NULL, finished_at timestamptz,
 attempt_no bigint NOT NULL CHECK(attempt_no>0), UNIQUE(ticket_id,id), UNIQUE(ticket_id,attempt_no),
 CHECK(deadline_at>=created_at), CHECK((status='running')=(finished_at IS NULL))
);
CREATE UNIQUE INDEX uq_running_prediction_per_ticket ON prediction_operations(ticket_id) WHERE status='running';
CREATE TABLE predictions (
 id uuid PRIMARY KEY, ticket_id uuid NOT NULL REFERENCES tickets(id), operation_id uuid NOT NULL UNIQUE,
 department text NOT NULL CHECK(department IN ('kb_autoresolve', 'engineering', 'sales_success', 'retention', 'security_incident')), priority text NOT NULL CHECK(priority IN ('low', 'medium', 'high', 'critical')),
 department_confidence double precision CHECK(department_confidence BETWEEN 0 AND 1),
 priority_confidence double precision CHECK(priority_confidence BETWEEN 0 AND 1),
 score_type text NOT NULL CHECK(score_type='raw_class_probability'), model_version text NOT NULL, taxonomy_version text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(ticket_id,id), UNIQUE(ticket_id,operation_id,id),
 FOREIGN KEY(ticket_id,operation_id) REFERENCES prediction_operations(ticket_id,id)
);
CREATE TABLE decisions (
 id uuid PRIMARY KEY, ticket_id uuid NOT NULL REFERENCES tickets(id), prediction_id uuid,
 operator_id uuid NOT NULL, revision bigint NOT NULL CHECK(revision>0),
 department text NOT NULL CHECK(department IN ('kb_autoresolve', 'engineering', 'sales_success', 'retention', 'security_incident')), priority text NOT NULL CHECK(priority IN ('low', 'medium', 'high', 'critical')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(ticket_id,revision), UNIQUE(ticket_id,id,revision), UNIQUE(ticket_id,id),
 FOREIGN KEY(ticket_id,prediction_id) REFERENCES predictions(ticket_id,id)
);
ALTER TABLE tickets ADD CONSTRAINT fk_current_decision_context FOREIGN KEY(id,current_decision_id,decision_version)
 REFERENCES decisions(ticket_id,id,revision) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE commands (
 principal_id uuid NOT NULL, epoch uuid NOT NULL, key uuid NOT NULL, kind text NOT NULL CHECK(kind IN ('create','predict','save_decision')),
 fingerprint bytea NOT NULL CHECK(octet_length(fingerprint)=32), fingerprint_version integer NOT NULL, fingerprint_key_id text NOT NULL,
 ticket_id uuid REFERENCES tickets(id), status text NOT NULL CHECK(status IN ('running','succeeded','failed')),
 operation_id uuid, prediction_id uuid, decision_id uuid, http_status integer, error_code text, error_context jsonb,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), finished_at timestamptz,
 PRIMARY KEY(principal_id,epoch,key), UNIQUE(operation_id),
 FOREIGN KEY(ticket_id,operation_id) REFERENCES prediction_operations(ticket_id,id),
 FOREIGN KEY(ticket_id,operation_id,prediction_id) REFERENCES predictions(ticket_id,operation_id,id),
 FOREIGN KEY(ticket_id,decision_id) REFERENCES decisions(ticket_id,id),
 CHECK((status='running')=(finished_at IS NULL)), CHECK((status='running')=(http_status IS NULL)),
 CHECK((status='failed')=(error_code IS NOT NULL)),
 CHECK(status <> 'failed' OR http_status BETWEEN 400 AND 599),
 CHECK(error_context IS NULL OR status='failed'),
 CHECK(operation_id IS NULL OR (kind='predict' AND ticket_id IS NOT NULL)),
 CHECK(prediction_id IS NULL OR (operation_id IS NOT NULL AND status='succeeded')),
 CHECK(decision_id IS NULL OR (kind='save_decision' AND ticket_id IS NOT NULL AND status='succeeded')),
 CHECK(status <> 'succeeded' OR (ticket_id IS NOT NULL AND
  ((kind='create' AND http_status=201 AND operation_id IS NULL AND prediction_id IS NULL AND decision_id IS NULL) OR
   (kind='predict' AND http_status=200 AND operation_id IS NOT NULL AND prediction_id IS NOT NULL AND decision_id IS NULL) OR
   (kind='save_decision' AND http_status IN (200,201) AND decision_id IS NOT NULL AND operation_id IS NULL AND prediction_id IS NULL))))
);
CREATE INDEX ix_tickets_inbox ON tickets(created_at DESC,id DESC);
CREATE INDEX ix_running_operation_deadline ON prediction_operations(deadline_at,id) WHERE status='running';
CREATE INDEX ix_prediction_operations_latest ON prediction_operations(ticket_id,attempt_no DESC);
-- Дополнительная техническая таблица; session/identity adapter уточняется.
CREATE TABLE recovery_state (singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton), epoch uuid NOT NULL);
COMMIT;
-- Права runtime/migration и UUID initialization в migration №10. Prediction/decision: runtime INSERT/SELECT only.
-- Unicode whitespace и запрет NUL проверяются также в Core. Cross-table terminalization проверяется транзакцией и тестами.
