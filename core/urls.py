from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.home, name="home"),
    path("dashboard/", v.dashboard, name="dashboard"),
    # auth
    path("signup/", v.signup, name="signup"),
    path("login/", v.CookieLoginView.as_view(), name="login"),
    path("doctor-login/", v.DoctorLoginView.as_view(), name="doctor_login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # patient + appointments
    path("patient-registration/", v.patient_register, name="patient_register"),
    path("appointments/", v.appointment_list, name="appointment_list"),
    path("appointments/new/", v.appointment_create, name="appointment_create"),
    path("appointments/<int:pk>/edit/", v.appointment_update, name="appointment_update"),
    path("appointments/<int:pk>/delete/", v.appointment_delete, name="appointment_delete"),
    # doctors, staff
    path("doctors/", v.doctor_list, name="doctor_list"),
    path("doctors/<int:pk>/edit/", v.doctor_update, name="doctor_update"),
    path("doctors/<int:pk>/delete/", v.doctor_delete, name="doctor_delete"),
    path("staff/", v.staff_list, name="staff_list"),
    path("staff/<int:pk>/delete/", v.staff_delete, name="staff_delete"),
    # ambulance
    path("ambulances/", v.ambulance_list, name="ambulance_list"),
    path("ambulances/new/", v.ambulance_create, name="ambulance_create"),
    path("ambulances/<int:pk>/edit/", v.ambulance_update, name="ambulance_update"),
    path("ambulances/<int:pk>/delete/", v.ambulance_delete, name="ambulance_delete"),
    # stories, feedback
    path("stories/", v.story_list, name="story_list"),
    path("stories/new/", v.story_create, name="story_create"),
    path("stories/<int:pk>/edit/", v.story_update, name="story_update"),
    path("stories/<int:pk>/delete/", v.story_delete, name="story_delete"),
    path("feedback/", v.feedback_list, name="feedback_list"),
    path("feedback/new/", v.feedback_create, name="feedback_create"),
    # files
    path("files/", v.file_list, name="file_list"),
    path("files/upload/", v.file_upload, name="file_upload"),
    path("files/<int:pk>/download/", v.file_download, name="file_download"),
    path("files/<int:pk>/delete/", v.file_delete, name="file_delete"),
    # password reset (the e-mail is printed in the terminal, no SMTP needed)
    path("password-reset/", auth_views.PasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
    # patients (staff view)
    path("patients/", v.patient_list, name="patient_list"),
    path("patients/<int:pk>/delete/", v.patient_delete, name="patient_delete"),
    # departments
    path("departments/", v.department_list, name="department_list"),
    path("departments/add/", v.department_add, name="department_add"),
    path("departments/<int:pk>/edit/", v.department_edit, name="department_edit"),
    path("departments/<int:pk>/delete/", v.department_delete, name="department_delete"),
    # medicines
    path("medicines/", v.medicine_list, name="medicine_list"),
    path("medicines/add/", v.medicine_add, name="medicine_add"),
    path("medicines/<int:pk>/edit/", v.medicine_edit, name="medicine_edit"),
    path("medicines/<int:pk>/delete/", v.medicine_delete, name="medicine_delete"),
    # prescriptions
    path("prescriptions/", v.prescription_list, name="prescription_list"),
    path("prescriptions/<int:pk>/", v.prescription_detail, name="prescription_detail"),
    path("prescriptions/write/<int:appointment_id>/", v.prescription_edit, name="prescription_edit"),
    # billing
    path("bills/", v.bill_list, name="bill_list"),
    path("bills/add/", v.bill_add, name="bill_add"),
    path("bills/<int:pk>/edit/", v.bill_edit, name="bill_edit"),
    path("bills/<int:pk>/delete/", v.bill_delete, name="bill_delete"),
    # profile image + external API
    path("profile/", v.profile, name="profile"),
    path("health-updates/", v.health_updates, name="health_updates"),
    # AJAX / fetch JSON endpoints
    path("api/patients/search/", v.api_patient_search, name="api_patient_search"),
    path("api/appointments/<int:pk>/status/", v.appointment_status, name="appointment_status"),
    path("api/slots/", v.api_doctor_slots, name="api_doctor_slots"),
]
