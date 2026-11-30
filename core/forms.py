import os
from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import (Ambulance, Appointment, Bill, Department, DoctorProfile, Feedback, MedicalFile, Medicine,
                     PatientProfile, Prescription, PrescriptionItem, StaffProfile, SuccessStory, User)

ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx", ".xls", ".xlsx"}


class DateInput(forms.DateInput):
    input_type = "date"


class TimeInput(forms.TimeInput):
    input_type = "time"


def slot_is_taken(doctor, day, time, exclude_pk=None):
    """True when the doctor already has an active (not cancelled) appointment at this date and time."""
    qs = Appointment.objects.filter(doctor=doctor, date=day, time=time).exclude(status="Cancelled")
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs.exists()


class SignupForm(UserCreationForm):
    ROLE_CHOICES = [(User.PATIENT, "Patient"), (User.DOCTOR, "Doctor"),
                    (User.NURSE, "Nurse"), (User.COMPOUNDER, "Compounder")]
    role = forms.ChoiceField(choices=ROLE_CHOICES, initial=User.PATIENT)
    first_name = forms.CharField(max_length=40)
    last_name = forms.CharField(max_length=40, required=False)
    email = forms.EmailField()
    phone = forms.RegexField(r"^\d{10}$", error_messages={"invalid": "Enter a 10 digit mobile number."})
    specialization = forms.CharField(max_length=80, required=False, help_text="Doctors only")
    qualification = forms.CharField(max_length=80, required=False, help_text="Doctors / nurses / compounders")
    shift = forms.ChoiceField(choices=[("Morning", "Morning"), ("Evening", "Evening"), ("Night", "Night")],
                              required=False, help_text="Nurses / compounders")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone", "role")

    def clean(self):
        data = super().clean()
        if data.get("role") == User.DOCTOR and not data.get("specialization"):
            self.add_error("specialization", "Doctors must enter a specialization.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        user.save()
        if user.role == User.DOCTOR:
            DoctorProfile.objects.create(user=user, specialization=self.cleaned_data["specialization"],
                                         qualification=self.cleaned_data["qualification"])
        elif user.role in (User.NURSE, User.COMPOUNDER):
            StaffProfile.objects.create(user=user, shift=self.cleaned_data["shift"] or "Morning",
                                        qualification=self.cleaned_data["qualification"])
        return user


class ProfileForm(forms.ModelForm):
    """Edit own details and upload / replace / remove the profile image."""
    remove_image = forms.BooleanField(required=False, label="Remove current photo")

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "profile_image"]
        widgets = {"profile_image": forms.FileInput(attrs={"accept": "image/png,image/jpeg,image/webp"})}

    def clean_phone(self):
        value = self.cleaned_data["phone"]
        if value and not (value.isdigit() and len(value) == 10):
            raise forms.ValidationError("Enter a 10 digit mobile number.")
        return value

    def clean_profile_image(self):
        img = self.cleaned_data.get("profile_image")
        # Only a freshly uploaded file has a content_type; an unchanged value is the stored FieldFile.
        if img and hasattr(img, "content_type"):
            if os.path.splitext(img.name)[1].lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                raise forms.ValidationError("Allowed image types: JPG, PNG, WEBP.")
            if img.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Image must be smaller than 2 MB.")
        return img


class DoctorLoginForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.role != User.DOCTOR:
            raise forms.ValidationError("This login is only for doctors.", code="not_doctor")


class PatientRegistrationForm(forms.ModelForm):
    """Patient registration + first appointment; shows doctor availability in the template."""
    doctor = forms.ModelChoiceField(queryset=DoctorProfile.objects.none(), required=False)
    appointment_date = forms.DateField(widget=DateInput, required=False)
    appointment_time = forms.TimeField(widget=TimeInput, required=False)
    problem = forms.CharField(max_length=200, required=False, label="Health problem")

    class Meta:
        model = PatientProfile
        fields = ["age", "gender", "blood_group", "address", "emergency_contact"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["doctor"].queryset = DoctorProfile.objects.filter(is_available=True)

    def clean_emergency_contact(self):
        value = self.cleaned_data["emergency_contact"]
        if value and not (value.isdigit() and len(value) == 10):
            raise forms.ValidationError("Enter a 10 digit mobile number.")
        return value

    def clean(self):
        data = super().clean()
        if data.get("doctor") and not (data.get("appointment_date") and data.get("appointment_time")):
            raise forms.ValidationError("Choose a date and time to book the doctor.")
        if data.get("doctor") and data.get("appointment_date") and data.get("appointment_time"):
            if data["appointment_date"] < date.today():
                raise forms.ValidationError("Appointment date cannot be in the past.")
            if slot_is_taken(data["doctor"], data["appointment_date"], data["appointment_time"]):
                raise forms.ValidationError(f"{data['doctor']} already has an appointment at that date and time.")
        return data


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["patient", "doctor", "date", "time", "reason", "status"]
        widgets = {"date": DateInput, "time": TimeInput}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["doctor"].queryset = DoctorProfile.objects.filter(is_available=True)
        if self.instance.pk:  # keep the current doctor selectable when editing
            self.fields["doctor"].queryset = DoctorProfile.objects.all()
        if user and user.role == User.PATIENT:
            del self.fields["patient"], self.fields["status"]

    def clean_date(self):
        d = self.cleaned_data["date"]
        if not self.instance.pk and d < date.today():
            raise forms.ValidationError("Appointment date cannot be in the past.")
        return d

    def clean(self):
        data = super().clean()
        doctor, d, t = data.get("doctor"), data.get("date"), data.get("time")
        if doctor and d and t and data.get("status") != "Cancelled":
            if slot_is_taken(doctor, d, t, self.instance.pk):
                raise forms.ValidationError(f"{doctor} already has an appointment at that date and time.")
        return data


class DoctorAvailabilityForm(forms.ModelForm):
    class Meta:
        model = DoctorProfile
        fields = ["specialization", "department", "qualification", "consultation_fee", "available_days",
                  "start_time", "end_time", "is_available"]
        widgets = {"start_time": TimeInput, "end_time": TimeInput}


class AmbulanceForm(forms.ModelForm):
    class Meta:
        model = Ambulance
        fields = "__all__"


class StoryForm(forms.ModelForm):
    class Meta:
        model = SuccessStory
        fields = ["title", "surgery", "patient_name", "doctor", "story"]
        widgets = {"story": forms.Textarea(attrs={"rows": 5})}


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["rating", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 4})}


class MedicalFileForm(forms.ModelForm):
    class Meta:
        model = MedicalFile
        fields = ["category", "patient", "title", "file"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        cats = MedicalFile.CATEGORIES
        if user.role not in (User.ADMIN, User.COMPOUNDER):
            cats = [c for c in cats if c[0] != "finance"]
        self.fields["category"].choices = cats
        if user.role == User.PATIENT:
            del self.fields["patient"]
        else:
            self.fields["patient"].required = False
            self.fields["patient"].help_text = "Leave empty for hospital finance files."

    def clean_file(self):
        f = self.cleaned_data["file"]
        if os.path.splitext(f.name)[1].lower() not in ALLOWED_EXT:
            raise forms.ValidationError("Allowed types: PDF, JPG, PNG, DOC, DOCX, XLS, XLSX.")
        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError("File must be smaller than 5 MB.")
        return f

    def clean(self):
        data = super().clean()
        if data.get("category") != "finance" and self.user.role != User.PATIENT and not data.get("patient"):
            self.add_error("patient", "Select the patient this file belongs to.")
        return data


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name", "floor", "description"]


class MedicineForm(forms.ModelForm):
    class Meta:
        model = Medicine
        fields = ["name", "manufacturer", "unit_price", "stock_quantity"]


class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ["appointment", "amount", "payment_status", "payment_mode"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Appointment.objects.select_related("patient__user", "doctor__user").exclude(status="Cancelled")
        if not self.instance.pk:
            qs = qs.filter(bill__isnull=True)  # only appointments that are not billed yet
        else:
            self.fields["appointment"].disabled = True
        self.fields["appointment"].queryset = qs

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount < 0:
            raise forms.ValidationError("Amount cannot be negative.")
        return amount


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ["diagnosis", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class BasePrescriptionItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        seen = set()
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                continue
            med = form.cleaned_data.get("medicine")
            if med in seen:
                raise forms.ValidationError("The same medicine is listed twice in this prescription.")
            seen.add(med)
        if not seen:
            raise forms.ValidationError("Add at least one medicine.")


PrescriptionItemFormSet = inlineformset_factory(
    Prescription, PrescriptionItem, formset=BasePrescriptionItemFormSet,
    fields=["medicine", "dosage", "duration_days"], extra=2, can_delete=True,
    widgets={
        "dosage": forms.TextInput(attrs={"placeholder": "1-0-1 after food"}),
        "duration_days": forms.NumberInput(attrs={"min": 1, "max": 90}),
    },
)
