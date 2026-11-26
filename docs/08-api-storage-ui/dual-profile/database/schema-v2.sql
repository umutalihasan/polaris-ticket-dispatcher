-- Целевая схема dual-profile для пустой БД. Не миграция существующей БД.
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
 department text CHECK(department IN ('kb_autoresolve', 'engineering', 'sales_success', 'retention', 'security_incident')), priority text CHECK(priority IN ('low', 'medium', 'high', 'critical')),
 department_confidence double precision CHECK(department_confidence BETWEEN 0 AND 1),
 priority_confidence double precision CHECK(priority_confidence BETWEEN 0 AND 1),
 score_type text NOT NULL CHECK(score_type='raw_class_probability'), model_version text, taxonomy_version text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(ticket_id,id), UNIQUE(ticket_id,operation_id,id),
 FOREIGN KEY(ticket_id,operation_id) REFERENCES prediction_operations(ticket_id,id)
);
CREATE TABLE decisions (
 id uuid PRIMARY KEY, ticket_id uuid NOT NULL REFERENCES tickets(id), prediction_id uuid,
 operator_id uuid NOT NULL, revision bigint NOT NULL CHECK(revision>0),
 department text CHECK(department IN ('kb_autoresolve', 'engineering', 'sales_success', 'retention', 'security_incident')), priority text CHECK(priority IN ('low', 'medium', 'high', 'critical')),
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

-- Права runtime/migration и UUID initialization в migration №10. Prediction/decision: runtime INSERT/SELECT only.
-- Unicode whitespace и запрет NUL проверяются также в Core. Cross-table terminalization проверяется транзакцией и тестами.

CREATE TABLE domain_profiles (profile_id text PRIMARY KEY CHECK(profile_id IN ('polaris-support-v1','endava-native-v1')));
INSERT INTO domain_profiles VALUES ('polaris-support-v1'),('endava-native-v1');
ALTER TABLE tickets ADD COLUMN profile_id text NOT NULL REFERENCES domain_profiles(profile_id);
ALTER TABLE prediction_operations ADD COLUMN profile_id text NOT NULL REFERENCES domain_profiles(profile_id);
ALTER TABLE predictions ADD COLUMN profile_id text NOT NULL REFERENCES domain_profiles(profile_id);
ALTER TABLE decisions ADD COLUMN profile_id text NOT NULL REFERENCES domain_profiles(profile_id);
ALTER TABLE commands ADD COLUMN profile_id text NOT NULL REFERENCES domain_profiles(profile_id);
ALTER TABLE tickets ADD UNIQUE(id,profile_id);
ALTER TABLE prediction_operations ADD FOREIGN KEY(ticket_id,profile_id) REFERENCES tickets(id,profile_id);
ALTER TABLE predictions ADD FOREIGN KEY(ticket_id,profile_id) REFERENCES tickets(id,profile_id);
ALTER TABLE decisions ADD FOREIGN KEY(ticket_id,profile_id) REFERENCES tickets(id,profile_id);
ALTER TABLE commands ADD FOREIGN KEY(ticket_id,profile_id) REFERENCES tickets(id,profile_id);
ALTER TABLE prediction_operations ADD UNIQUE(ticket_id,id,profile_id);
ALTER TABLE predictions ADD UNIQUE(ticket_id,id,profile_id), ADD UNIQUE(ticket_id,operation_id,id,profile_id), ADD FOREIGN KEY(ticket_id,operation_id,profile_id) REFERENCES prediction_operations(ticket_id,id,profile_id);
ALTER TABLE decisions ADD UNIQUE(ticket_id,id,revision,profile_id), ADD UNIQUE(ticket_id,id,profile_id), ADD FOREIGN KEY(ticket_id,prediction_id,profile_id) REFERENCES predictions(ticket_id,id,profile_id);
ALTER TABLE tickets ADD FOREIGN KEY(id,current_decision_id,decision_version,profile_id) REFERENCES decisions(ticket_id,id,revision,profile_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE commands ADD COLUMN contract_version integer NOT NULL CHECK(contract_version IN (1,2)), ADD CHECK(contract_version=2 OR profile_id='polaris-support-v1'), ADD FOREIGN KEY(ticket_id,operation_id,profile_id) REFERENCES prediction_operations(ticket_id,id,profile_id), ADD FOREIGN KEY(ticket_id,operation_id,prediction_id,profile_id) REFERENCES predictions(ticket_id,operation_id,id,profile_id), ADD FOREIGN KEY(ticket_id,decision_id,profile_id) REFERENCES decisions(ticket_id,id,profile_id);
ALTER TABLE predictions ADD COLUMN category text CHECK(category IN ('0','1','2','3','4','5','6','7','8','9','10','11','12')), ADD COLUMN ticket_type text CHECK(ticket_type IN ('0','1')), ADD COLUMN urgency text CHECK(urgency IN ('0','1','2'));
ALTER TABLE predictions ADD COLUMN bundle_id text NOT NULL CHECK(length(bundle_id)>0), ADD COLUMN task_model_versions jsonb NOT NULL CHECK(jsonb_typeof(task_model_versions)='object'), ADD COLUMN category_confidence double precision CHECK(category_confidence BETWEEN 0 AND 1), ADD COLUMN ticket_type_confidence double precision CHECK(ticket_type_confidence BETWEEN 0 AND 1), ADD COLUMN urgency_confidence double precision CHECK(urgency_confidence BETWEEN 0 AND 1), ADD COLUMN urgency_status text CHECK(urgency_status IN ('predicted','not_applicable'));
ALTER TABLE predictions ADD CONSTRAINT ck_predictions_profile_variant CHECK (((profile_id='polaris-support-v1' AND department IS NOT NULL AND priority IS NOT NULL AND category IS NULL AND ticket_type IS NULL AND urgency IS NULL AND model_version IS NOT NULL AND category_confidence IS NULL AND ticket_type_confidence IS NULL AND urgency_confidence IS NULL AND urgency_status IS NULL AND task_model_versions ?& ARRAY['department','priority'] AND (task_model_versions - ARRAY['department','priority']) = '{}'::jsonb AND jsonb_typeof(task_model_versions->'department')='string' AND jsonb_typeof(task_model_versions->'priority')='string' AND length(task_model_versions->>'department')>0 AND length(task_model_versions->>'priority')>0) OR (profile_id='endava-native-v1' AND department IS NULL AND priority IS NULL AND category IS NOT NULL AND ticket_type IS NOT NULL AND ((ticket_type='0' AND urgency IS NOT NULL) OR (ticket_type='1' AND urgency IS NULL)) AND model_version IS NULL AND department_confidence IS NULL AND priority_confidence IS NULL AND ((ticket_type='0' AND urgency_status='predicted') OR (ticket_type='1' AND urgency_status='not_applicable' AND urgency_confidence IS NULL)) AND task_model_versions ?& ARRAY['category','ticket_type','urgency'] AND (task_model_versions - ARRAY['category','ticket_type','urgency']) = '{}'::jsonb AND jsonb_typeof(task_model_versions->'category')='string' AND jsonb_typeof(task_model_versions->'ticket_type')='string' AND jsonb_typeof(task_model_versions->'urgency')='string' AND length(task_model_versions->>'category')>0 AND length(task_model_versions->>'ticket_type')>0 AND length(task_model_versions->>'urgency')>0)) IS TRUE);
ALTER TABLE decisions ADD COLUMN category text CHECK(category IN ('0','1','2','3','4','5','6','7','8','9','10','11','12')), ADD COLUMN ticket_type text CHECK(ticket_type IN ('0','1')), ADD COLUMN urgency text CHECK(urgency IN ('0','1','2'));
ALTER TABLE decisions ADD CONSTRAINT ck_decisions_profile_variant CHECK (((profile_id='polaris-support-v1' AND department IS NOT NULL AND priority IS NOT NULL AND category IS NULL AND ticket_type IS NULL AND urgency IS NULL) OR (profile_id='endava-native-v1' AND department IS NULL AND priority IS NULL AND category IS NOT NULL AND ticket_type IS NOT NULL AND ((ticket_type='0' AND urgency IS NOT NULL) OR (ticket_type='1' AND urgency IS NULL)))) IS TRUE);
CREATE FUNCTION reject_profile_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.profile_id IS DISTINCT FROM OLD.profile_id THEN RAISE EXCEPTION 'immutable profile' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER immutable_profile_tickets BEFORE UPDATE ON tickets FOR EACH ROW EXECUTE FUNCTION reject_profile_change();
CREATE TRIGGER immutable_profile_prediction_operations BEFORE UPDATE ON prediction_operations FOR EACH ROW EXECUTE FUNCTION reject_profile_change();
CREATE TRIGGER immutable_profile_predictions BEFORE UPDATE ON predictions FOR EACH ROW EXECUTE FUNCTION reject_profile_change();
CREATE TRIGGER immutable_profile_decisions BEFORE UPDATE ON decisions FOR EACH ROW EXECUTE FUNCTION reject_profile_change();
CREATE TRIGGER immutable_profile_commands BEFORE UPDATE ON commands FOR EACH ROW EXECUTE FUNCTION reject_profile_change();
CREATE INDEX ix_tickets_profile_inbox ON tickets(profile_id,created_at DESC,id DESC);
COMMIT;
