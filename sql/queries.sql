-- =====================================================================
-- RK Hospital - SQL practice (DB Browser for SQLite)
-- Open db.sqlite3 in DB Browser -> "Execute SQL" tab. Run ONE query at a time
-- (select the text, press Ctrl+Return) and save a screenshot of each result.
-- BACK UP db.sqlite3 (copy it) before running Q11-Q13.
-- Tables (Django names):
--   core_user, core_doctorprofile, core_patientprofile, core_staffprofile,
--   core_department, core_appointment, core_medicine, core_prescription,
--   core_prescriptionitem, core_bill, core_medicalfile, core_ambulance,
--   core_successstory, core_feedback
-- A patient's / doctor's NAME lives in core_user (first_name, last_name) and is
-- reached through user_id - that is the join you see in most queries below.
-- =====================================================================

-- Q1  SELECT : all records of a table
SELECT * FROM core_patientprofile;

-- Q2  WHERE : female patients with blood group O+ or A+
SELECT id, age, gender, blood_group, address
FROM core_patientprofile
WHERE gender = 'Female' AND blood_group IN ('O+', 'A+');

-- Q3  ORDER BY : doctors sorted by fee (highest first)
SELECT u.first_name || ' ' || u.last_name AS doctor, d.specialization, d.consultation_fee
FROM core_doctorprofile AS d
JOIN core_user AS u ON u.id = d.user_id
ORDER BY d.consultation_fee DESC, doctor;

-- Q3b DISTINCT : unique doctor specializations
SELECT DISTINCT specialization FROM core_doctorprofile ORDER BY specialization;

-- Q4  Aggregate functions : fee statistics of all doctors
SELECT COUNT(*)                         AS total_doctors,
       MIN(consultation_fee)            AS cheapest,
       MAX(consultation_fee)            AS costliest,
       ROUND(AVG(consultation_fee), 2)  AS average_fee
FROM core_doctorprofile;

-- Q5  GROUP BY : number of appointments per status
SELECT status, COUNT(*) AS total
FROM core_appointment
GROUP BY status;

-- Q6  HAVING : doctors who have more than 1 appointment
SELECT doctor_id, COUNT(*) AS appointments
FROM core_appointment
GROUP BY doctor_id
HAVING COUNT(*) > 1;

-- Q7  INNER JOIN (2 tables) : appointment with the patient's profile
SELECT a.id, p.blood_group, a.date, a.time, a.status
FROM core_appointment AS a
INNER JOIN core_patientprofile AS p ON p.id = a.patient_id
ORDER BY a.date;

-- Q8  JOIN of 5 tables : patient name - appointment - doctor name (+ speciality, department)
SELECT pu.first_name || ' ' || pu.last_name AS patient,
       du.first_name || ' ' || du.last_name AS doctor,
       d.specialization, dep.name AS department, a.date, a.status
FROM core_appointment AS a
JOIN core_patientprofile AS p  ON p.id  = a.patient_id
JOIN core_user           AS pu ON pu.id = p.user_id
JOIN core_doctorprofile  AS d  ON d.id  = a.doctor_id
JOIN core_user           AS du ON du.id = d.user_id
LEFT JOIN core_department AS dep ON dep.id = d.department_id
ORDER BY a.date DESC;

-- Q8b JOIN of 6 tables : which medicines were prescribed to which patient (M:N via junction table)
SELECT pu.first_name || ' ' || pu.last_name AS patient, m.name AS medicine, i.dosage, i.duration_days
FROM core_prescriptionitem AS i
JOIN core_prescription  AS pr ON pr.id = i.prescription_id
JOIN core_appointment   AS a  ON a.id  = pr.appointment_id
JOIN core_patientprofile AS p ON p.id  = a.patient_id
JOIN core_user          AS pu ON pu.id = p.user_id
JOIN core_medicine      AS m  ON m.id  = i.medicine_id
ORDER BY patient;

-- Q9  LEFT JOIN : patients who have NEVER booked an appointment (unmatched records)
SELECT p.id, u.first_name || ' ' || u.last_name AS patient, u.phone
FROM core_patientprofile AS p
JOIN core_user AS u ON u.id = p.user_id
LEFT JOIN core_appointment AS a ON a.patient_id = p.id
WHERE a.id IS NULL;

-- Q9b LEFT JOIN : departments that have no doctor yet
SELECT dep.name
FROM core_department AS dep
LEFT JOIN core_doctorprofile AS d ON d.department_id = dep.id
WHERE d.id IS NULL;

-- Q10 Subquery : doctors charging more than the average fee
SELECT u.first_name || ' ' || u.last_name AS doctor, d.consultation_fee
FROM core_doctorprofile AS d
JOIN core_user AS u ON u.id = d.user_id
WHERE d.consultation_fee > (SELECT AVG(consultation_fee) FROM core_doctorprofile);

-- Q10b Subquery with NOT IN : medicines that were never prescribed
SELECT name FROM core_medicine
WHERE id NOT IN (SELECT medicine_id FROM core_prescriptionitem);

-- Q10c Aggregate + JOIN : total revenue collected per doctor (paid bills only)
SELECT du.first_name || ' ' || du.last_name AS doctor, SUM(b.amount) AS revenue
FROM core_bill AS b
JOIN core_appointment  AS a  ON a.id  = b.appointment_id
JOIN core_doctorprofile AS d ON d.id  = a.doctor_id
JOIN core_user         AS du ON du.id = d.user_id
WHERE b.payment_status = 'PAID'
GROUP BY d.id
ORDER BY revenue DESC;

-- Q10d Aggregate : appointments per department
SELECT dep.name AS department, COUNT(a.id) AS appointments
FROM core_department AS dep
LEFT JOIN core_doctorprofile AS d ON d.department_id = dep.id
LEFT JOIN core_appointment   AS a ON a.doctor_id = d.id
GROUP BY dep.id
ORDER BY appointments DESC, department;

-- Q10e Aggregate : pending vs paid amount
SELECT payment_status, COUNT(*) AS bills, SUM(amount) AS total
FROM core_bill
GROUP BY payment_status;

-- ---------------------------------------------------------------------
-- Q11 INSERT : add a TEST ambulance, then verify
-- ---------------------------------------------------------------------
INSERT INTO core_ambulance (vehicle_no, kind, driver_name, driver_phone, status)
VALUES ('AP-00-TEST-0000', 'Basic Life Support', 'Test Driver', '9999999999', 'Available');

SELECT * FROM core_ambulance WHERE vehicle_no = 'AP-00-TEST-0000';

-- Q12 UPDATE : change the test record, then verify
UPDATE core_ambulance
SET status = 'Maintenance', driver_name = 'Updated Driver'
WHERE vehicle_no = 'AP-00-TEST-0000';

SELECT id, vehicle_no, driver_name, status FROM core_ambulance WHERE vehicle_no = 'AP-00-TEST-0000';

-- Q13 DELETE : remove the test record, then verify (should return 0 rows)
DELETE FROM core_ambulance WHERE vehicle_no = 'AP-00-TEST-0000';

SELECT * FROM core_ambulance WHERE vehicle_no = 'AP-00-TEST-0000';

-- ---------------------------------------------------------------------
-- CONSTRAINT DEMOS (each statement is EXPECTED TO FAIL - screenshot the error)
-- Nothing is changed in the database when a constraint rejects the statement.
-- ---------------------------------------------------------------------
-- UNIQUE violation (vehicle number AP-31-AB-1001 already exists)
INSERT INTO core_ambulance (vehicle_no, kind, driver_name, driver_phone, status)
VALUES ('AP-31-AB-1001', 'Basic Life Support', 'Duplicate', '9999999999', 'Available');

-- NOT NULL violation (driver_name missing)
INSERT INTO core_ambulance (vehicle_no, kind, driver_name, driver_phone, status)
VALUES ('AP-00-NULL-0001', 'Basic Life Support', NULL, '9999999999', 'Available');

-- CHECK violation (negative consultation fee)
UPDATE core_doctorprofile SET consultation_fee = -100 WHERE id = 1;

-- CHECK violation (negative bill amount)
UPDATE core_bill SET amount = -1 WHERE id = 1;

-- CHECK violation (prescription duration must be 1..90 days)
UPDATE core_prescriptionitem SET duration_days = 0 WHERE id = 1;

-- FOREIGN KEY violation (department 999 does not exist; DB Browser enforces foreign keys by default)
UPDATE core_doctorprofile SET department_id = 999 WHERE id = 1;

-- Partial UNIQUE index violation (a doctor cannot have two active appointments in one slot):
-- first look up an existing slot, then try to insert the same doctor/date/time again.
SELECT id, patient_id, doctor_id, date, time FROM core_appointment WHERE status <> 'Cancelled' LIMIT 1;
-- (replace the values below with the row returned above)
INSERT INTO core_appointment (patient_id, doctor_id, date, time, reason, status, created)
VALUES (1, 1, '2026-01-01', '10:00:00', 'duplicate slot test', 'Pending', datetime('now'));

-- DEFAULT demo: stock_quantity has a DEFAULT of 0. Insert without it, check, then delete the test row:
INSERT INTO core_medicine (name, manufacturer, unit_price) VALUES ('Default Test Tablet', 'Demo', 1.5);
SELECT name, stock_quantity FROM core_medicine WHERE name = 'Default Test Tablet';
DELETE FROM core_medicine WHERE name = 'Default Test Tablet';
