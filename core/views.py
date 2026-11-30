import datetime

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q, Sum
from django.db.models.deletion import ProtectedError
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import (AmbulanceForm, AppointmentForm, BillForm, DepartmentForm, DoctorAvailabilityForm,
                    DoctorLoginForm, FeedbackForm, MedicalFileForm, MedicineForm, PatientRegistrationForm,
                    PrescriptionForm, PrescriptionItemFormSet, ProfileForm, SignupForm, StoryForm)
from .models import (Ambulance, Appointment, Bill, Department, DoctorProfile, Feedback, MedicalFile, Medicine,
                     PatientProfile, Prescription, StaffProfile, SuccessStory, User)
from .permissions import role_required

A, D, N, C, P = User.ADMIN, User.DOCTOR, User.NURSE, User.COMPOUNDER, User.PATIENT


# ---------- public pages ----------
def home(request):
    avg = Feedback.objects.aggregate(a=Avg("rating"))["a"]
    return render(request, "core/home.html", {
        "doctors": DoctorProfile.objects.select_related("user", "department"),
        "departments": Department.objects.all(),
        "stories": SuccessStory.objects.all()[:3],
        "feedbacks": Feedback.objects.select_related("patient")[:3],
        "avg_rating": round(avg, 1) if avg else None,
        "ambulances_free": Ambulance.objects.filter(status="Available").count(),
    })


def doctor_list(request):
    return render(request, "core/doctors.html",
                  {"doctors": DoctorProfile.objects.select_related("user", "department")})


def ambulance_list(request):
    return render(request, "core/ambulances.html", {"ambulances": Ambulance.objects.all()})


def story_list(request):
    return render(request, "core/stories.html", {"stories": SuccessStory.objects.select_related("doctor__user")})


def feedback_list(request):
    avg = Feedback.objects.aggregate(a=Avg("rating"))["a"]
    return render(request, "core/feedback_list.html", {
        "feedbacks": Feedback.objects.select_related("patient"), "avg_rating": round(avg, 1) if avg else None})


# ---------- authentication ----------
def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome {user.display_name}! Your {user.get_role_display()} account is ready.")
        return redirect("patient_register" if user.role == P else "dashboard")
    return render(request, "registration/signup.html", {"form": form})


class CookieLoginView(LoginView):
    template_name = "registration/login.html"
    extra_context = {"heading": "Login"}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.request.method == "GET":  # cookie remembers the last username
            form.fields["username"].initial = self.request.COOKIES.get("last_username", "")
        return form

    def form_valid(self, form):
        response = super().form_valid(form)
        response.set_cookie("last_username", form.get_user().username, max_age=60 * 60 * 24 * 30, httponly=True)
        self.request.session["role"] = form.get_user().role
        return response


class DoctorLoginView(CookieLoginView):
    authentication_form = DoctorLoginForm
    extra_context = {"heading": "Doctor Login"}


# ---------- dashboard ----------
@login_required
def dashboard(request):
    u = request.user
    today = timezone.localdate()
    appts = Appointment.objects.select_related("patient__user", "doctor__user")
    if u.role == P:
        appts = appts.filter(patient__user=u)
    elif u.role == D:
        appts = appts.filter(doctor__user=u)
    ctx = {"appointments": appts[:8], "total_appointments": appts.count(),
           "pending": appts.filter(status="Pending").count(),
           "today_count": appts.filter(date=today).count()}
    if u.role in (A, N, C):
        ctx.update(patients=PatientProfile.objects.count(), doctors=DoctorProfile.objects.count(),
                   ambulances_free=Ambulance.objects.filter(status="Available").count(),
                   dept_stats=Department.objects.annotate(n=Count("doctors__appointments")).order_by("-n", "name"))
    if u.role in (A, C):
        ctx["collected_amount"] = Bill.objects.filter(payment_status=Bill.PAID).aggregate(s=Sum("amount"))["s"] or 0
        ctx["pending_amount"] = Bill.objects.filter(payment_status=Bill.PENDING).aggregate(s=Sum("amount"))["s"] or 0
    return render(request, "core/dashboard.html", ctx)


# ---------- patient registration ----------
@role_required(P)
def patient_register(request):
    profile = getattr(request.user, "patient_profile", None)
    form = PatientRegistrationForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        patient = form.save(commit=False)
        patient.user = request.user
        patient.save()
        if form.cleaned_data.get("doctor"):
            Appointment.objects.create(patient=patient, doctor=form.cleaned_data["doctor"],
                                       date=form.cleaned_data["appointment_date"],
                                       time=form.cleaned_data["appointment_time"],
                                       reason=form.cleaned_data["problem"] or "General consultation")
            messages.success(request, "Registration saved and appointment requested.")
        else:
            messages.success(request, "Patient registration saved.")
        return redirect("appointment_list")
    return render(request, "core/patient_register.html",
                  {"form": form, "doctors": DoctorProfile.objects.select_related("user", "department")})


# ---------- appointments (CRUD) ----------
def _own_appointments(user):
    qs = Appointment.objects.select_related("patient__user", "doctor__user")
    if user.role == P:
        return qs.filter(patient__user=user)
    if user.role == D:
        return qs.filter(doctor__user=user)
    return qs


@role_required(A, D, N, C, P)
def appointment_list(request):
    return render(request, "core/appointments.html", {"appointments": _own_appointments(request.user)})


@role_required(A, N, C, P)
def appointment_create(request):
    user = request.user
    if user.role == P and not hasattr(user, "patient_profile"):
        messages.info(request, "Please complete patient registration first.")
        return redirect("patient_register")
    form = AppointmentForm(request.POST or None, user=user)
    if request.method == "POST" and form.is_valid():
        appt = form.save(commit=False)
        if user.role == P:
            appt.patient = user.patient_profile
        appt.save()
        messages.success(request, "Appointment booked.")
        return redirect("appointment_list")
    return render(request, "core/form.html", {"form": form, "title": "Book Appointment", "slots": True})


@role_required(A, D, N, C, P)
def appointment_update(request, pk):
    appt = get_object_or_404(_own_appointments(request.user), pk=pk)
    if request.user.role == P and appt.status != "Pending":
        messages.error(request, "Only pending appointments can be changed.")
        return redirect("appointment_list")
    form = AppointmentForm(request.POST or None, instance=appt, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Appointment updated.")
        return redirect("appointment_list")
    return render(request, "core/form.html", {"form": form, "title": "Edit Appointment", "slots": True})


@role_required(A, N, C, P)
def appointment_delete(request, pk):
    appt = get_object_or_404(_own_appointments(request.user), pk=pk)
    if request.method == "POST":
        appt.delete()
        messages.success(request, "Appointment deleted.")
        return redirect("appointment_list")
    return render(request, "core/confirm_delete.html", {"object": appt, "back": "appointment_list"})


# ---------- doctors / staff ----------
@role_required(A, D)
def doctor_update(request, pk):
    doc = get_object_or_404(DoctorProfile, pk=pk)
    if request.user.role == D and doc.user != request.user:
        messages.error(request, "You can only change your own availability.")
        return redirect("doctor_list")
    form = DoctorAvailabilityForm(request.POST or None, instance=doc)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Doctor availability updated.")
        return redirect("doctor_list")
    return render(request, "core/form.html", {"form": form, "title": f"Availability - {doc}"})


@role_required(A)
def doctor_delete(request, pk):
    doc = get_object_or_404(DoctorProfile, pk=pk)
    if request.method == "POST":
        doc.user.delete()
        messages.success(request, "Doctor removed.")
        return redirect("doctor_list")
    return render(request, "core/confirm_delete.html", {"object": doc, "back": "doctor_list"})


@role_required(A)
def staff_list(request):
    return render(request, "core/staff.html", {"staff": StaffProfile.objects.select_related("user")})


@role_required(A)
def staff_delete(request, pk):
    s = get_object_or_404(StaffProfile, pk=pk)
    if request.method == "POST":
        s.user.delete()
        messages.success(request, "Staff member removed.")
        return redirect("staff_list")
    return render(request, "core/confirm_delete.html", {"object": s, "back": "staff_list"})


# ---------- ambulances (CRUD) ----------
@role_required(A)
def ambulance_create(request):
    form = AmbulanceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ambulance added.")
        return redirect("ambulance_list")
    return render(request, "core/form.html", {"form": form, "title": "Add Ambulance"})


@role_required(A, N)
def ambulance_update(request, pk):
    obj = get_object_or_404(Ambulance, pk=pk)
    form = AmbulanceForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ambulance updated.")
        return redirect("ambulance_list")
    return render(request, "core/form.html", {"form": form, "title": f"Edit {obj.vehicle_no}"})


@role_required(A)
def ambulance_delete(request, pk):
    obj = get_object_or_404(Ambulance, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Ambulance deleted.")
        return redirect("ambulance_list")
    return render(request, "core/confirm_delete.html", {"object": obj, "back": "ambulance_list"})


# ---------- success stories (CRUD) ----------
@role_required(A)
def story_create(request):
    form = StoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Story published.")
        return redirect("story_list")
    return render(request, "core/form.html", {"form": form, "title": "Add Success Story"})


@role_required(A)
def story_update(request, pk):
    obj = get_object_or_404(SuccessStory, pk=pk)
    form = StoryForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("story_list")
    return render(request, "core/form.html", {"form": form, "title": "Edit Story"})


@role_required(A)
def story_delete(request, pk):
    obj = get_object_or_404(SuccessStory, pk=pk)
    if request.method == "POST":
        obj.delete()
        return redirect("story_list")
    return render(request, "core/confirm_delete.html", {"object": obj, "back": "story_list"})


# ---------- feedback ----------
@role_required(P)
def feedback_create(request):
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        fb = form.save(commit=False)
        fb.patient = request.user
        fb.save()
        messages.success(request, "Thank you for your feedback!")
        return redirect("feedback_list")
    return render(request, "core/form.html", {"form": form, "title": "Rate Your Experience"})


# ---------- file upload / download ----------
def _visible_files(user):
    qs = MedicalFile.objects.select_related("patient__user")
    if user.role == P:
        return qs.filter(patient__user=user)
    if user.role in (D, N):
        return qs.exclude(category="finance")
    return qs  # admin and compounder see everything incl. finance files


@role_required(A, D, N, C, P)
def file_list(request):
    return render(request, "core/files.html", {"files": _visible_files(request.user)})


@role_required(A, D, N, C, P)
def file_upload(request):
    user = request.user
    if user.role == P and not hasattr(user, "patient_profile"):
        messages.info(request, "Please complete patient registration first.")
        return redirect("patient_register")
    form = MedicalFileForm(request.POST or None, request.FILES or None, user=user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.uploaded_by = user
        if user.role == P:
            obj.patient = user.patient_profile
        obj.save()
        messages.success(request, "File uploaded.")
        return redirect("file_list")
    return render(request, "core/form.html", {"form": form, "title": "Upload File", "multipart": True})


@role_required(A, D, N, C, P)
def file_download(request, pk):
    obj = get_object_or_404(_visible_files(request.user), pk=pk)
    try:
        return FileResponse(obj.file.open("rb"), as_attachment=True, filename=obj.file.name.split("/")[-1])
    except FileNotFoundError:
        raise Http404("File missing on disk")


@role_required(A, C, P)
def file_delete(request, pk):
    obj = get_object_or_404(_visible_files(request.user), pk=pk)
    if request.method == "POST":
        obj.file.delete(save=False)
        obj.delete()
        messages.success(request, "File deleted.")
        return redirect("file_list")
    return render(request, "core/confirm_delete.html", {"object": obj, "back": "file_list"})


# ---------- generic CRUD (departments, medicines, bills) ----------
def _resolve(obj, path):
    for part in path.split("."):
        obj = getattr(obj, part, "")
        if callable(obj):
            obj = obj()
    return obj


def make_crud(*, model, form_class, prefix, singular, plural, columns, search=(), read, write, delete,
              select_related=(), scope=None, initial=None):
    """Build list / add / edit / delete views for one model.
    `read`, `write` and `delete` are tuples of roles allowed to do each action (RBAC)."""

    def queryset(user):
        qs = model.objects.all()
        if select_related:
            qs = qs.select_related(*select_related)
        return scope(qs, user) if scope else qs

    @role_required(*read)
    def list_view(request):
        qs = queryset(request.user)
        q = request.GET.get("q", "").strip()
        if q and search:
            cond = Q()
            for f in search:
                cond |= Q(**{f + "__icontains": q})
            qs = qs.filter(cond)
        role = request.user.role
        rows = [{"pk": o.pk, "cells": [str(_resolve(o, path)) for _, path in columns]} for o in qs]
        return render(request, "core/list.html", {
            "title": plural, "prefix": prefix, "singular": singular, "q": q, "searchable": bool(search),
            "headers": [label for label, _ in columns], "rows": rows,
            "can_add": role in write, "can_edit": role in write, "can_delete": role in delete})

    @role_required(*write)
    def add_view(request):
        init = initial(request) if initial else {}
        form = form_class(request.POST or None, initial=init)
        if request.method == "POST" and form.is_valid():
            form.save()
            messages.success(request, f"{singular} added.")
            return redirect(f"{prefix}_list")
        return render(request, "core/form.html", {"form": form, "title": f"Add {singular}"})

    @role_required(*write)
    def edit_view(request, pk):
        obj = get_object_or_404(queryset(request.user), pk=pk)
        form = form_class(request.POST or None, instance=obj)
        if request.method == "POST" and form.is_valid():
            form.save()
            messages.success(request, f"{singular} updated.")
            return redirect(f"{prefix}_list")
        return render(request, "core/form.html", {"form": form, "title": f"Edit {singular}"})

    @role_required(*delete)
    def delete_view(request, pk):
        obj = get_object_or_404(queryset(request.user), pk=pk)
        if request.method == "POST":
            try:
                obj.delete()
            except ProtectedError:
                messages.error(request, f"This {singular.lower()} cannot be deleted because other records use it.")
                return redirect(f"{prefix}_list")
            messages.success(request, f"{singular} deleted.")
            return redirect(f"{prefix}_list")
        return render(request, "core/confirm_delete.html", {"object": obj, "back": f"{prefix}_list"})

    # unique names so Django does not see four views called "list_view" etc.
    for fn, suffix in ((list_view, "list"), (add_view, "add"), (edit_view, "edit"), (delete_view, "delete")):
        fn.__name__ = f"{prefix}_{suffix}"
    return list_view, add_view, edit_view, delete_view


def _own_bills(qs, user):
    return qs.filter(appointment__patient__user=user) if user.role == P else qs


def _bill_initial(request):
    appt_id = request.GET.get("appointment")
    if appt_id and appt_id.isdigit():
        appt = Appointment.objects.filter(pk=appt_id).select_related("doctor").first()
        if appt:
            return {"appointment": appt.pk, "amount": appt.doctor.consultation_fee}
    return {}


department_list, department_add, department_edit, department_delete = make_crud(
    model=Department, form_class=DepartmentForm, prefix="department", singular="Department", plural="Departments",
    columns=[("Name", "name"), ("Floor", "floor"), ("Doctors", "doctor_count"), ("Description", "description")],
    search=("name",), read=(A, D, N, C, P), write=(A,), delete=(A,))

medicine_list, medicine_add, medicine_edit, medicine_delete = make_crud(
    model=Medicine, form_class=MedicineForm, prefix="medicine", singular="Medicine", plural="Medicines",
    columns=[("Name", "name"), ("Manufacturer", "manufacturer"), ("Unit price (Rs.)", "unit_price"),
             ("Stock", "stock_quantity")],
    search=("name", "manufacturer"), read=(A, D, N, C), write=(A, C), delete=(A,))

bill_list, bill_add, bill_edit, bill_delete = make_crud(
    model=Bill, form_class=BillForm, prefix="bill", singular="Bill", plural="Bills",
    columns=[("Patient", "appointment.patient"), ("Doctor", "appointment.doctor"), ("Amount (Rs.)", "amount"),
             ("Payment", "get_payment_status_display"), ("Mode", "get_payment_mode_display")],
    search=("appointment__patient__user__first_name", "appointment__patient__user__last_name"),
    select_related=("appointment__patient__user", "appointment__doctor__user"),
    scope=_own_bills, initial=_bill_initial, read=(A, C, P), write=(A, C), delete=(A,))


# ---------- patients (staff view) ----------
def _patient_rows(qs):
    return [{"pk": p.pk, "name": p.user.display_name, "age": p.age, "gender": p.gender,
             "blood_group": p.blood_group or "-", "phone": p.user.phone or "-", "address": p.address}
            for p in qs]


def _patient_search(q):
    qs = PatientProfile.objects.select_related("user")
    if q:
        qs = qs.filter(Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) |
                       Q(user__username__icontains=q) | Q(user__phone__icontains=q))
    return qs.order_by("user__first_name", "user__username")


@role_required(A, D, N, C)
def patient_list(request):
    q = request.GET.get("q", "").strip()
    return render(request, "core/patients.html", {"patients": _patient_rows(_patient_search(q)), "q": q})


@role_required(A)
def patient_delete(request, pk):
    obj = get_object_or_404(PatientProfile, pk=pk)
    if request.method == "POST":
        obj.user.delete()
        messages.success(request, "Patient removed.")
        return redirect("patient_list")
    return render(request, "core/confirm_delete.html", {"object": obj, "back": "patient_list"})


# ---------- prescriptions ----------
def _prescription_qs(user):
    qs = Prescription.objects.select_related("appointment__patient__user", "appointment__doctor__user")
    if user.role == D:
        qs = qs.filter(appointment__doctor__user=user)
    elif user.role == P:
        qs = qs.filter(appointment__patient__user=user)
    return qs


@role_required(A, D, N, C, P)
def prescription_list(request):
    return render(request, "core/prescription_list.html", {"prescriptions": _prescription_qs(request.user)})


@role_required(A, D, N, C, P)
def prescription_detail(request, pk):
    presc = get_object_or_404(_prescription_qs(request.user), pk=pk)
    return render(request, "core/prescription_detail.html",
                  {"presc": presc, "items": presc.items.select_related("medicine")})


@role_required(A, D)
def prescription_edit(request, appointment_id):
    appt = get_object_or_404(Appointment.objects.select_related("patient__user", "doctor__user"), pk=appointment_id)
    if request.user.role == D and appt.doctor.user_id != request.user.id:
        messages.error(request, "You can only prescribe for your own appointments.")
        return redirect("appointment_list")
    if appt.status == "Cancelled":
        messages.error(request, "Cannot prescribe for a cancelled appointment.")
        return redirect("appointment_list")
    presc = Prescription.objects.filter(appointment=appt).first() or Prescription(appointment=appt)
    form = PrescriptionForm(request.POST or None, instance=presc)
    formset = PrescriptionItemFormSet(request.POST or None, instance=presc)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            presc = form.save()
            formset.instance = presc
            formset.save()
            appt.status = "Completed"
            appt.save(update_fields=["status"])
        messages.success(request, "Prescription saved and appointment marked completed.")
        return redirect("prescription_detail", pk=presc.pk)
    return render(request, "core/prescription_form.html", {"form": form, "formset": formset, "appt": appt})


# ---------- AJAX / fetch endpoints (JSON) ----------
@require_GET
def api_patient_search(request):
    """Live patient search used by the Patients page (fetch + JSON)."""
    if not request.user.is_authenticated or request.user.role not in (A, D, N, C):
        return JsonResponse({"error": "Not allowed."}, status=403)
    qs = _patient_search(request.GET.get("q", "").strip())
    return JsonResponse({"count": qs.count(), "can_delete": request.user.role == A,
                         "delete_base": reverse("patient_list"),
                         "results": _patient_rows(qs[:25])})


@require_POST
def appointment_status(request, pk):
    """Change appointment status without reloading the page (fetch POST + CSRF header)."""
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False, "error": "Please log in."}, status=403)
    appt = get_object_or_404(Appointment, pk=pk)
    u = request.user
    if not (u.role in (A, N, C) or (u.role == D and appt.doctor.user_id == u.id)):
        return JsonResponse({"ok": False, "error": "You are not allowed to do this."}, status=403)
    new_status = request.POST.get("status")
    if new_status not in dict(Appointment.STATUS):
        return JsonResponse({"ok": False, "error": "Invalid status."}, status=400)
    appt.status = new_status
    try:
        with transaction.atomic():
            appt.save(update_fields=["status"])
    except IntegrityError:
        return JsonResponse({"ok": False, "error": "That slot is now taken by another appointment."}, status=409)
    return JsonResponse({"ok": True, "status": new_status, "label": new_status})


@require_GET
def api_doctor_slots(request):
    """Already booked times of a doctor on a date (used on the booking forms)."""
    if not request.user.is_authenticated:
        return JsonResponse({"booked": []}, status=403)
    try:
        day = datetime.date.fromisoformat(request.GET.get("date", ""))
        doctor_id = int(request.GET.get("doctor", ""))
    except (TypeError, ValueError):
        return JsonResponse({"booked": []})
    booked = (Appointment.objects.filter(doctor_id=doctor_id, date=day)
              .exclude(status="Cancelled").order_by("time"))
    return JsonResponse({"booked": [a.time_display for a in booked]})


# ---------- my profile (profile image upload / replace / remove) ----------
@login_required
def profile(request):
    user = request.user
    old_image = user.profile_image.name if user.profile_image else ""
    form = ProfileForm(request.POST or None, request.FILES or None, instance=user)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        new_image = updated.profile_image.name if updated.profile_image else ""
        if form.cleaned_data.get("remove_image") and "profile_image" not in request.FILES:
            updated.profile_image = None
            new_image = ""
        updated.save()
        if old_image and old_image != new_image:  # do not leave orphaned files in media/
            user.profile_image.storage.delete(old_image)
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "core/profile.html", {"form": form})


# ---------- external API (Open-Meteo weather + disease.sh COVID-19 statistics) ----------
@login_required
def health_updates(request):
    from . import external_api
    return render(request, "core/health_updates.html", {
        "weather": external_api.get_weather(),
        "covid": external_api.get_covid_india(),
    })
