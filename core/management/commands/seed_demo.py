"""python manage.py seed_demo

Loads SYNTHETIC demo data for RK Hospital (no real people): admin, doctors, nurse, compounder,
patients, departments, medicines, appointments, prescriptions, bills, ambulances, stories, feedback.
Safe to run more than once (uses get_or_create). Every demo password is RK@1234.
"""
import datetime as dt
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import (Ambulance, Appointment, Bill, Department, DoctorProfile, Feedback, Medicine,
                         PatientProfile, Prescription, PrescriptionItem, StaffProfile, SuccessStory, User)

PW = "RK@1234"


class Command(BaseCommand):
    help = "Create demo admin, doctors, staff, patients, departments, medicines, appointments, prescriptions, bills."

    @transaction.atomic
    def handle(self, *args, **opts):
        today = dt.date.today()

        def make_user(username, first, last, role, email=None, phone="9845678901"):
            user, new = User.objects.get_or_create(username=username, defaults=dict(
                first_name=first, last_name=last, role=role, phone=phone,
                email=email or f"{username}@rkhospital.com"))
            if new:
                user.set_password(PW)
                user.save()
            return user

        # ---- admin ----------------------------------------------------------
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "veda@gmail.com", PW, first_name="Hospital", last_name="Admin")

        # ---- departments ----------------------------------------------------
        dept = {}
        for name, floor, desc in [
            ("Cardiology", 2, "Heart and blood vessels"), ("Neurology", 3, "Brain and nervous system"),
            ("Orthopaedics", 1, "Bones and joints"), ("Paediatrics", 1, "Child health"),
            ("Gynaecology", 2, "Women's health"), ("General Medicine", 0, "Primary consultation"),
            ("Dermatology", 3, "Skin care (no doctor yet)")]:
            dept[name], _ = Department.objects.get_or_create(name=name, defaults=dict(floor=floor, description=desc))

        # ---- 10 doctors -----------------------------------------------------
        doctors = {}
        for i, (u, f, l, dname, spec, qual, days, fee) in enumerate([
            ("drrao", "Ramesh", "Rao", "Cardiology", "Cardiologist", "MD, DM", "Mon-Sat", 800),
            ("drlakshmi", "Lakshmi", "Devi", "Orthopaedics", "Orthopaedic Surgeon", "MS Ortho", "Mon-Fri", 700),
            ("drkiran", "Kiran", "Kumar", "General Medicine", "General Physician", "MD", "Mon-Sat", 400),
            ("drmeera", "Meera", "Nair", "Cardiology", "Cardiologist", "MD, DM Cardiology", "Mon-Fri", 850),
            ("drarjun", "Arjun", "Reddy", "Neurology", "Neurologist", "MD, DM Neurology", "Mon-Sat", 900),
            ("drsanjay", "Sanjay", "Kulkarni", "Paediatrics", "Paediatrician", "MD Paediatrics", "Mon-Sat", 500),
            ("drpriya", "Priya", "Sharma", "Gynaecology", "Gynaecologist", "MS OBG", "Mon-Fri", 750),
            ("drvenkat", "Venkat", "Naidu", "Orthopaedics", "Orthopaedic Surgeon", "MS Ortho", "Tue-Sat", 700),
            ("drsunitha", "Sunitha", "Rao", "General Medicine", "General Physician", "MBBS, MD", "Mon-Sat", 450),
            ("drharsha", "Harsha", "Vardhan", "Neurology", "Neurologist", "MD, DM", "Mon-Fri", 950)], start=1):
            user = make_user(u, f, l, User.DOCTOR, phone=f"98480000{i:02d}")
            doctors[u], _ = DoctorProfile.objects.get_or_create(user=user, defaults=dict(
                specialization=spec, qualification=qual, available_days=days, department=dept[dname],
                consultation_fee=Decimal(fee), start_time=dt.time(9), end_time=dt.time(17)))

        # ---- nurse / compounder --------------------------------------------
        for u, role in (("nurse1", User.NURSE), ("compounder1", User.COMPOUNDER)):
            user = make_user(u, u.capitalize(), "", role)
            StaffProfile.objects.get_or_create(user=user, defaults=dict(shift="Morning"))

        # ---- 10 patients ----------------------------------------------------
        patients = {}
        for i, (f, l, age, gender, bg, addr) in enumerate([
            ("Ravi", "Kumar", 41, "Male", "B+", "MVP Colony, Visakhapatnam"),
            ("Sneha", "Patil", 34, "Female", "O+", "Madhurawada, Visakhapatnam"),
            ("Aarav", "Shah", 10, "Male", "A+", "Dwaraka Nagar, Visakhapatnam"),
            ("Fatima", "Khan", 48, "Female", "AB+", "Siripuram, Visakhapatnam"),
            ("Manoj", "Gowda", 62, "Male", "O-", "Gajuwaka, Visakhapatnam"),
            ("Priya", "Das", 25, "Female", "A-", "Seethammadhara, Visakhapatnam"),
            ("Suresh", "Babu", 36, "Male", "B-", "Maddilapalem, Visakhapatnam"),
            ("Anjali", "Verma", 30, "Female", "O+", "Rushikonda, Visakhapatnam"),
            ("Kiran", "Joseph", 54, "Male", "A+", "Akkayyapalem, Visakhapatnam"),
            ("Deepa", "Hegde", 68, "Female", "B+", "Pendurthi, Visakhapatnam")], start=1):
            user = make_user(f"patient{i}", f, l, User.PATIENT, phone=f"99000000{i:02d}")
            patients[f"{f} {l}"], _ = PatientProfile.objects.get_or_create(user=user, defaults=dict(
                age=age, gender=gender, blood_group=bg, address=addr, emergency_contact="9845678901"))

        # ---- medicines ------------------------------------------------------
        meds = {}
        for name, mf, price, stock in [
            ("Paracetamol 500mg", "Medico Labs", "2.50", 500), ("Amoxicillin 250mg", "HealWell Pharma", "8.00", 300),
            ("Atorvastatin 10mg", "CardioCare", "12.00", 200), ("Aspirin 75mg", "CardioCare", "3.00", 400),
            ("Cetirizine 10mg", "Medico Labs", "2.00", 350), ("Ibuprofen 400mg", "OrthoMed", "4.50", 250),
            ("Pantoprazole 40mg", "GastroPlus", "7.00", 280), ("Vitamin D3 60K", "NutriLife", "25.00", 120)]:
            meds[name], _ = Medicine.objects.get_or_create(name=name, defaults=dict(
                manufacturer=mf, unit_price=Decimal(price), stock_quantity=stock))

        # ---- appointments (patient, doctor user, day offset, time, reason, status) ----
        plan = [
            ("Ravi Kumar", "drrao", -10, dt.time(10, 0), "Chest pain", "Completed"),
            ("Manoj Gowda", "drrao", -8, dt.time(11, 0), "Blood pressure check", "Completed"),
            ("Deepa Hegde", "drmeera", -7, dt.time(9, 30), "Palpitations", "Completed"),
            ("Sneha Patil", "drarjun", -6, dt.time(14, 0), "Migraine", "Completed"),
            ("Aarav Shah", "drsanjay", -5, dt.time(10, 30), "Fever and cough", "Completed"),
            ("Kiran Joseph", "drlakshmi", -4, dt.time(16, 0), "Knee pain", "Completed"),
            ("Priya Das", "drkiran", -3, dt.time(12, 0), "Seasonal allergy", "Completed"),
            ("Fatima Khan", "drpriya", -2, dt.time(15, 0), "Routine check-up", "Cancelled"),
            ("Suresh Babu", "drsunitha", -1, dt.time(10, 0), "Fever", "Completed"),
            ("Anjali Verma", "drpriya", -9, dt.time(11, 30), "Antenatal visit", "Completed"),
            ("Ravi Kumar", "drrao", 0, dt.time(15, 0), "Follow-up", "Confirmed"),
            ("Aarav Shah", "drsanjay", 1, dt.time(9, 0), "Vaccination", "Pending"),
            ("Manoj Gowda", "drarjun", 2, dt.time(10, 0), "Dizziness", "Pending"),
            ("Deepa Hegde", "drvenkat", 3, dt.time(11, 0), "Joint stiffness", "Confirmed"),
        ]
        appts = []
        for pname, dname, off, t, reason, status in plan:
            a, _ = Appointment.objects.get_or_create(
                patient=patients[pname], doctor=doctors[dname], date=today + dt.timedelta(days=off), time=t,
                defaults=dict(reason=reason, status=status))
            appts.append(a)

        # ---- 10 prescriptions + items (junction rows) -----------------------
        presc_plan = {
            0: ("Angina - mild", [("Aspirin 75mg", "0-1-0 after food", 30), ("Atorvastatin 10mg", "0-0-1 night", 30)]),
            1: ("Hypertension", [("Atorvastatin 10mg", "0-0-1 night", 30)]),
            2: ("Palpitations - under observation", [("Aspirin 75mg", "0-1-0 after food", 15)]),
            3: ("Migraine", [("Paracetamol 500mg", "1-0-1 after food", 5), ("Pantoprazole 40mg", "1-0-0 before food", 5)]),
            4: ("Viral fever", [("Paracetamol 500mg", "1-1-1 after food", 3), ("Cetirizine 10mg", "0-0-1 night", 5)]),
            5: ("Knee osteoarthritis", [("Ibuprofen 400mg", "1-0-1 after food", 7), ("Vitamin D3 60K", "once a week", 8)]),
            6: ("Allergic rhinitis", [("Cetirizine 10mg", "0-0-1 night", 7)]),
            8: ("Viral fever", [("Paracetamol 500mg", "1-1-1 after food", 3)]),
            9: ("Antenatal supplements", [("Vitamin D3 60K", "once a week", 8), ("Pantoprazole 40mg", "1-0-0 before food", 7)]),
            10: ("Angina - follow-up", [("Aspirin 75mg", "0-1-0 after food", 30)]),
        }
        for idx, (diag, items) in presc_plan.items():
            presc, _ = Prescription.objects.get_or_create(appointment=appts[idx], defaults=dict(diagnosis=diag))
            for mname, dosage, days in items:
                PrescriptionItem.objects.get_or_create(prescription=presc, medicine=meds[mname],
                                                       defaults=dict(dosage=dosage, duration_days=days))

        # ---- bills (completed visits only; two still pending) ---------------
        modes = ["UPI", "CASH", "CARD"]
        for n, idx in enumerate([0, 1, 2, 3, 4, 5, 6, 8, 9]):
            a = appts[idx]
            Bill.objects.get_or_create(appointment=a, defaults=dict(
                amount=a.doctor.consultation_fee + Decimal(n * 25),
                payment_status="PENDING" if idx in (6, 8) else "PAID", payment_mode=modes[n % 3]))

        # ---- ambulances, stories, feedback ---------------------------------
        for no, kind, driver in (("AP-31-AB-1001", "Basic Life Support", "Suresh"),
                                 ("AP-31-AB-1002", "Advanced Life Support", "Naidu"),
                                 ("AP-31-AB-1003", "Basic Life Support", "Prasad")):
            Ambulance.objects.get_or_create(vehicle_no=no, defaults=dict(
                kind=kind, driver_name=driver, driver_phone="9845678901"))
        for title, surgery, pname, doc, story in (
            ("A new heart, a new life", "Bypass surgery", "K. Venkata Rao", "drrao",
             "After a successful bypass, Mr. Rao returned to his daily walks within six weeks."),
            ("Walking again", "Knee replacement", "S. Padma", "drlakshmi",
             "Mrs. Padma climbed stairs without pain three months after her knee replacement."),
            ("A safe delivery", "Caesarean section", "M. Anusha", "drpriya",
             "Anusha and her baby went home healthy on the third day after a smooth delivery.")):
            SuccessStory.objects.get_or_create(title=title, defaults=dict(
                surgery=surgery, patient_name=pname, doctor=doctors[doc], story=story))
        for username, rating, msg in (("patient1", 5, "Very caring doctors and a clean hospital."),
                                      ("patient2", 4, "Quick appointment booking and helpful staff."),
                                      ("patient5", 5, "The ambulance reached us within minutes.")):
            Feedback.objects.get_or_create(patient=User.objects.get(username=username), message=msg,
                                           defaults=dict(rating=rating))

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"Logins (password {PW}): admin | drrao (doctor) | nurse1 | compounder1 | patient1 (patient)")
