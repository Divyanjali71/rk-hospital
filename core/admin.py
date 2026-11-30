from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (Ambulance, Appointment, Bill, Department, DoctorProfile, Feedback, MedicalFile, Medicine,
                     PatientProfile, Prescription, PrescriptionItem, StaffProfile, SuccessStory, User)

admin.site.site_header = "RK Hospital - Admin"
admin.site.site_title = "RK Hospital Admin"


@admin.register(User)
class HospitalUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Hospital", {"fields": ("role", "phone", "profile_image")}),)
    list_display = ("username", "email", "role", "is_active")
    list_filter = ("role",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "floor")


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "specialization", "department", "consultation_fee", "is_available")
    list_filter = ("department", "is_available")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "date", "time", "status")
    list_filter = ("status", "doctor")


class PrescriptionItemInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 1


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ("id", "appointment", "diagnosis", "created_at")
    inlines = [PrescriptionItemInline]


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ("name", "manufacturer", "unit_price", "stock_quantity")
    search_fields = ("name",)


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ("id", "appointment", "amount", "payment_status", "payment_mode")
    list_filter = ("payment_status",)


for m in (StaffProfile, PatientProfile, MedicalFile, Ambulance, SuccessStory, Feedback):
    admin.site.register(m)
