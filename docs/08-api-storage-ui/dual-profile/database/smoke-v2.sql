-- Execute after schema-v2.sql in a disposable empty database only.
BEGIN;
INSERT INTO tickets(id,subject,text,profile_id) VALUES
 ('00000000-0000-0000-0000-000000000001','Demo','Fixture','polaris-support-v1'),
 ('00000000-0000-0000-0000-000000000002','Demo','Fixture','endava-native-v1');
INSERT INTO decisions(id,ticket_id,operator_id,revision,profile_id,category,ticket_type,urgency) VALUES
 ('00000000-0000-0000-0000-000000000011','00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000099',1,'endava-native-v1','10','1',NULL);
UPDATE tickets SET current_decision_id='00000000-0000-0000-0000-000000000011',decision_version=1 WHERE id='00000000-0000-0000-0000-000000000002';
SET CONSTRAINTS ALL IMMEDIATE;
DO $$ BEGIN
 BEGIN
 INSERT INTO decisions(id,ticket_id,operator_id,revision,profile_id,category,ticket_type,urgency) VALUES
 ('00000000-0000-0000-0000-000000000012','00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000099',2,'endava-native-v1','4','0',NULL);
 RAISE EXCEPTION 'Expected CHECK failure'; EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
 INSERT INTO decisions(id,ticket_id,operator_id,revision,profile_id,category,ticket_type,urgency) VALUES
 ('00000000-0000-0000-0000-000000000013','00000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000099',1,'endava-native-v1','4','1',NULL);
 RAISE EXCEPTION 'Expected FK failure'; EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 BEGIN
 UPDATE tickets SET profile_id='endava-native-v1' WHERE id='00000000-0000-0000-0000-000000000001';
 RAISE EXCEPTION 'Expected immutability failure'; EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
ROLLBACK;
