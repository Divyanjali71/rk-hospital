from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class User(AbstractUser):
    ADMIN, DOCTOR, NURSE, COMPOUNDER, PATIENT = "admin", "doctor", "nurse", "compounder", "patient"
    ROLES = [(ADMIN, "Hospital Admin"), (DOCTOR, "Doctor"), (NURSE, "Nurse"),
             (COMPOUNDER, "Compounder"), (PATIENT, "Patient")]
    role = models.CharField(max_length=12, choices=ROLES, default=PATIENT)
    phone = models.CharField(max_length=15, blank=True)
    profile_image = models.ImageField(upload_to="profiles/%Y/%m/", blank=True, null=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.ADMIN
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    @property
    def initials(self):
        name = self.display_name.split()
        return (name[0][0] + (name[1][0] if len(name) > 1 else "")).upper()


class Department(models.Model):
    name = models.CharField(max_length=80, unique=True)
    floor = models.PositiveSmallIntegerField(default=0)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def doctor_count(self):
        return self.doctors.count()


class DoctorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="doctor_profile")
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="doctors")
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2, default=500)
    specialization = models.CharField(max_length=80)
    qualification = models.CharField(max_length=80, blank=True)
    available_days = models.CharField(max_length=80, default="Mon-Sat", help_text="e.g. Mon-Fri")
    start_time = models.TimeField(default="09:00")
    end_time = models.TimeField(default="17:00")
    is_available = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(consultation_fee__gte=0), name="chk_doctor_fee_nonneg"),
        ]

    def __str__(self):
        return f"Dr. {self.user.display_name} ({self.specialization})"

    @property
    def availability_text(self):
        status = "Available" if self.is_available else "Not available today"
        return f"{self.available_days}, {self.start_time:%I:%M %p} - {self.end_time:%I:%M %p} ({status})"


class StaffProfile(models.Model):
    """Nurses and compounders."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="staff_profile")
    shift = models.CharField(max_length=10, choices=[("Morning", "Morning"), ("Evening", "Evening"), ("Night", "Night")],
                             default="Morning")
    qualification = models.CharField(max_length=80, blank=True)

    def __str__(self):
        return f"{self.user.display_name} ({self.user.get_role_display()})"


class PatientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="patient_profile")
    age = models.PositiveIntegerField(validators=[MinValueValidator(0), MaxValueValidator(120)])
    gender = models.CharField(max_length=10, choices=[("Female", "Female"), ("Male", "Male"), ("Other", "Other")])
    blood_group = models.CharField(max_length=4, blank=True,
                                   choices=[(b, b) for b in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]])
    address = models.TextField()
    emergency_contact = models.CharField(max_length=15, blank=True)
    registered_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.display_name


class Appointment(models.Model):
    STATUS = [("Pending", "Pending"), ("Confirmed", "Confirmed"), ("Completed", "Completed"), ("Cancelled", "Cancelled")]
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name="appointments")
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name="appointments")
    date = models.DateField()
    time = models.TimeField()
    reason = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=STATUS, default="Pending")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-time"]
        constraints = [
            # A doctor cannot have two active appointments in the same slot.
            models.UniqueConstraint(fields=["doctor", "date", "time"], condition=~Q(status="Cancelled"),
                                    name="uniq_doctor_active_slot"),
        ]

    def __str__(self):
        return f"{self.patient} with {self.doctor} on {self.date}"

    @property
    def date_display(self):
        return self.date.strftime("%d %b %Y")

    @property
    def time_display(self):
        return self.time.strftime("%I:%M %p")


class MedicalFile(models.Model):
    CATEGORIES = [("report", "Previous Health Report"), ("ehs", "EHS Document"), ("health_card", "Health Card"),
                  ("arogya_sri", "Arogya Sri Card / Document"), ("finance", "Arogya Sri Hospital Finance File")]
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, null=True, blank=True, related_name="files")
    category = models.CharField(max_length=15, choices=CATEGORIES)
    title = models.CharField(max_length=120)
    file = models.FileField(upload_to="uploads/%Y/%m/")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title


class Ambulance(models.Model):
    vehicle_no = models.CharField(max_length=20, unique=True)
    kind = models.CharField(max_length=30, default="Basic Life Support")
    driver_name = models.CharField(max_length=60)
    driver_phone = models.CharField(max_length=15)
    status = models.CharField(max_length=10, default="Available",
                              choices=[("Available", "Available"), ("On Trip", "On Trip"), ("Maintenance", "Maintenance")])

    def __str__(self):
        return f"{self.vehicle_no} - {self.status}"


class SuccessStory(models.Model):
    title = models.CharField(max_length=120)
    surgery = models.CharField(max_length=120, help_text="Successful operation / treatment")
    story = models.TextField()
    patient_name = models.CharField(max_length=60)
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.SET_NULL, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        verbose_name_plural = "success stories"

    def __str__(self):
        return self.title


class Feedback(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedbacks")
    rating = models.PositiveSmallIntegerField(choices=[(i, f"{i} star{'s' if i > 1 else ''}") for i in range(5, 0, -1)])
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.patient} - {self.rating}"


class Medicine(models.Model):
    name = models.CharField(max_length=100, unique=True)
    manufacturer = models.CharField(max_length=100, blank=True)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(unit_price__gte=0), name="chk_medicine_price_nonneg"),
        ]

    def __str__(self):
        return self.name


class Prescription(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name="prescription")
    diagnosis = models.CharField(max_length=200)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Many-to-many (Prescription <-> Medicine) through the junction table below.
    medicines = models.ManyToManyField(Medicine, through="PrescriptionItem")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Prescription #{self.pk} - {self.diagnosis}"


class PrescriptionItem(models.Model):
    """Junction table: one medicine line inside a prescription."""
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="prescription_items")
    dosage = models.CharField(max_length=60, help_text="e.g. 1-0-1 after food")
    duration_days = models.PositiveSmallIntegerField(default=5)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["prescription", "medicine"], name="uniq_medicine_per_prescription"),
            models.CheckConstraint(condition=Q(duration_days__gte=1) & Q(duration_days__lte=90),
                                   name="chk_item_duration_1_90"),
        ]

    def __str__(self):
        return f"{self.medicine} - {self.dosage}"


class Bill(models.Model):
    PENDING, PAID = "PENDING", "PAID"
    PAYMENT_STATUS = [(PENDING, "Pending"), (PAID, "Paid")]
    MODE_CHOICES = [("CASH", "Cash"), ("UPI", "UPI"), ("CARD", "Card")]

    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name="bill")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS, default=PENDING)
    payment_mode = models.CharField(max_length=5, choices=MODE_CHOICES, default="CASH")
    billed_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-billed_on"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gte=0), name="chk_bill_amount_nonneg"),
        ]

    def __str__(self):
        return f"Bill #{self.pk} - Rs.{self.amount}"
