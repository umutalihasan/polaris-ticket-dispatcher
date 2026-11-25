-- Run ONLY against a new disposable test database after schema.sql.
-- Inserts synthetic values in one transaction and rolls them back.
BEGIN;
INSERT INTO tickets(id,subject,text) VALUES
 ('00000000-0000-4000-8000-000000000001','Synthetic test','One'),
 ('00000000-0000-4000-8000-000000000002','Synthetic test','Two');
INSERT INTO prediction_operations(id,ticket_id,status,deadline_at,attempt_no,finished_at) VALUES
 ('00000000-0000-4000-8000-000000000010','00000000-0000-4000-8000-000000000001','succeeded',clock_timestamp()+interval '10 seconds',1,clock_timestamp());
INSERT INTO predictions(id,ticket_id,operation_id,department,priority,score_type,model_version,taxonomy_version) VALUES
 ('00000000-0000-4000-8000-000000000020','00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000010','engineering','high','raw_class_probability','demo-v1','1.0.0');
INSERT INTO decisions(id,ticket_id,prediction_id,operator_id,revision,department,priority) VALUES
 ('00000000-0000-4000-8000-000000000030','00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000020','00000000-0000-4000-8000-000000000040',1,'engineering','critical');
UPDATE tickets SET decision_version=1,current_decision_id='00000000-0000-4000-8000-000000000030' WHERE id='00000000-0000-4000-8000-000000000001';
SET CONSTRAINTS ALL IMMEDIATE;
DO $$ BEGIN
 BEGIN
   INSERT INTO tickets(id,subject,text) VALUES ('00000000-0000-4000-8000-000000000099',U&'\0009\00A0\FEFF','body');
   RAISE EXCEPTION 'Expected whitespace CHECK rejection';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
   INSERT INTO decisions(id,ticket_id,prediction_id,operator_id,revision,department,priority) VALUES
   ('00000000-0000-4000-8000-000000000031','00000000-0000-4000-8000-000000000002','00000000-0000-4000-8000-000000000020','00000000-0000-4000-8000-000000000040',1,'engineering','critical');
   RAISE EXCEPTION 'Expected contextual FK rejection';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 BEGIN
   UPDATE tickets SET decision_version=2 WHERE id='00000000-0000-4000-8000-000000000001';
   RAISE EXCEPTION 'Expected pointer revision FK rejection';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 BEGIN
   INSERT INTO commands(principal_id,epoch,key,kind,fingerprint,fingerprint_version,fingerprint_key_id,status,http_status,error_code,finished_at)
   VALUES ('00000000-0000-4000-8000-000000000040','00000000-0000-4000-8000-000000000050','00000000-0000-4000-8000-000000000060','create',decode(repeat('00',32),'hex'),1,'test','failed',200,'VALIDATION_ERROR',clock_timestamp());
   RAISE EXCEPTION 'Expected failed-command HTTP CHECK rejection';
 EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
INSERT INTO prediction_operations(id,ticket_id,status,deadline_at,attempt_no) VALUES
 ('00000000-0000-4000-8000-000000000011','00000000-0000-4000-8000-000000000001','running',clock_timestamp()+interval '10 seconds',2);
DO $$ BEGIN
 BEGIN
   INSERT INTO prediction_operations(id,ticket_id,status,deadline_at,attempt_no) VALUES
    ('00000000-0000-4000-8000-000000000012','00000000-0000-4000-8000-000000000001','running',clock_timestamp()+interval '10 seconds',3);
   RAISE EXCEPTION 'Expected one-running-operation unique index rejection';
 EXCEPTION WHEN unique_violation THEN NULL; END;
END $$;
-- Unicode code points, not UTF-16 units; UTF-8 database required.
INSERT INTO tickets(id,subject,text) VALUES ('00000000-0000-4000-8000-000000000090',repeat(U&'\+01F600',128),repeat(U&'\+01F600',2048));
DO $$ BEGIN
 BEGIN
  INSERT INTO tickets(id,subject,text) VALUES ('00000000-0000-4000-8000-000000000091',repeat('a',129),'body');
  RAISE EXCEPTION 'Expected subject length CHECK rejection';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  INSERT INTO tickets(id,subject,text) VALUES ('00000000-0000-4000-8000-000000000092','subject',repeat(U&'\+01F600',2049));
  RAISE EXCEPTION 'Expected text length CHECK rejection';
 EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
ROLLBACK;
-- Successful execution checks DDL constraints only; not CAS races or real use-case atomicity.
