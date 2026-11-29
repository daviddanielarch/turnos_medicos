import functools
import json
from typing import Any, Callable, Optional

import requests
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.db import transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from sanatorio_allende.allende_api import Allende, UnauthorizedException
from sanatorio_allende.services import booking
from sanatorio_allende.services.credential_checks import take_credential_check
from sanatorio_allende.services.web_push import (
    PushMessage,
    is_push_service,
    send_web_push,
)
from sanatorio_allende.services.patient_allende import PatientAllende

from .models import (
    BestAppointmentFound,
    FindAppointment,
    PacienteAllende,
    PushSubscription,
    SelectedPatient,
)

# What a Django IntegerField holds, so a parsed id can be looked up and saved
INTEGER_FIELD_RANGE = range(-(2**31), 2**31)


class InvalidInput(ValueError):
    """A request value a view cannot use; answered with 400 and this message"""


def parse_id(value: object, name: str) -> int:
    """An id from a query string or JSON body, as the database and Allende take it"""
    try:
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            raise ValueError
        number = int(value)
        if number not in INTEGER_FIELD_RANGE:
            raise ValueError
        return number
    except ValueError:
        raise InvalidInput(f"{name} must be an integer") from None


def parse_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise InvalidInput(f"{name} must be true or false")
    return value


def parse_timeframe(value: object) -> str:
    if value not in FindAppointment.DESIRED_TIMEFRAMES:
        raise InvalidInput(
            f"desired_timeframe must be one of {', '.join(FindAppointment.DESIRED_TIMEFRAMES)}"
        )
    return str(value)


def invalid_input_is_400(
    view: Callable[..., HttpResponse],
) -> Callable[..., HttpResponse]:
    """Answers the InvalidInput a view raises with a 400 JSON error"""

    @functools.wraps(view)
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        try:
            return view(request, *args, **kwargs)
        except InvalidInput as e:
            return JsonResponse({"success": False, "error": str(e)}, status=400)

    return wrapper


class LoginView(View):
    """View to serve the Auth0 login template"""

    def get(self, request: HttpRequest) -> HttpResponse:
        """Render the login template with Auth0 configuration"""
        context = {
            "auth0_domain": settings.AUTH0_DOMAIN,
            "auth0_client_id": getattr(settings, "AUTH0_CLIENT_ID", ""),
            "auth0_audience": settings.AUTH0_AUDIENCE,
        }
        return render(request, "login.html", context)


@method_decorator(csrf_exempt, name="dispatch")
class AuthCallbackView(View):
    """Handle Auth0 callback (redirects back to login page)"""

    def get(self, request: HttpRequest) -> HttpResponse:
        """Redirect to login page after Auth0 callback"""
        return render(
            request,
            "login.html",
            {
                "auth0_domain": settings.AUTH0_DOMAIN,
                "auth0_client_id": getattr(settings, "AUTH0_CLIENT_ID", ""),
                "auth0_audience": settings.AUTH0_AUDIENCE,
            },
        )


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class DoctorListView(LoginRequiredMixin, View):
    """Class-based view for listing doctors"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all doctors with their specialties and locations"""
        pattern = request.GET.get("pattern", "")
        patient_id = parse_id(request.GET.get("patient_id"), "patient_id")
        # Optimized: Use select_related to fetch user in one query
        patient = get_object_or_404(
            PacienteAllende.objects.select_related("user").only(
                "id", "user__id", "token"
            ),
            id=patient_id,
        )
        if patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient does not belong to the current user",
                },
                status=401,
            )
        try:
            doctors = PatientAllende(patient).get_doctors(pattern=pattern)
            return JsonResponse({"success": True, "doctors": doctors})
        except UnauthorizedException:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Unauthorized - please re-authenticate",
                },
                status=401,
            )
        except requests.RequestException as e:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Network error - please try again later",
                },
                status=503,
            )


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class AppointmentTypeListView(LoginRequiredMixin, View):
    """Class-based view for listing appointment types for a specific doctor"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get appointment types for a specific doctor"""
        patient_id = parse_id(request.GET.get("patient_id"), "patient_id")
        # Optimized: Use select_related to fetch user in one query
        patient = get_object_or_404(
            PacienteAllende.objects.select_related("user").only(
                "id", "user__id", "token"
            ),
            id=patient_id,
        )
        if patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient does not belong to the current user",
                },
                status=401,
            )

        if (
            not request.GET.get("id_especialidad")
            or not request.GET.get("id_servicio")
            or not request.GET.get("id_sucursal")
        ):
            return JsonResponse(
                {
                    "success": False,
                    "error": "id_especialidad, id_servicio, and id_sucursal are required",
                },
                status=400,
            )
        id_especialidad = parse_id(request.GET["id_especialidad"], "id_especialidad")
        id_servicio = parse_id(request.GET["id_servicio"], "id_servicio")
        id_sucursal = parse_id(request.GET["id_sucursal"], "id_sucursal")

        try:
            appointment_types = PatientAllende(patient).get_available_appointment_types(
                id_especialidad=id_especialidad,
                id_servicio=id_servicio,
                id_sucursal=id_sucursal,
            )
            return JsonResponse(
                {"success": True, "appointment_types": appointment_types}
            )
        except UnauthorizedException:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Unauthorized - please re-authenticate",
                },
                status=401,
            )
        except requests.RequestException as e:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Network error - please try again later",
                },
                status=503,
            )


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class FindAppointmentView(LoginRequiredMixin, View):
    """Class-based view for FindAppointment CRUD operations"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all FindAppointment objects with optional time filtering"""
        # Get optional seconds parameter for filtering recent appointments
        patient_id = parse_id(request.GET.get("patient_id"), "patient_id")
        # Optimized: Use select_related to fetch user in one query
        patient = get_object_or_404(
            PacienteAllende.objects.select_related("user").only("id", "user__id"),
            id=patient_id,
        )
        if patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient does not belong to the current user",
                },
                status=401,
            )

        # Optimized: Fetch all required fields in one query
        find_appointments = FindAppointment.objects.filter(patient=patient).only(
            "id",
            "doctor_name",
            "especialidad",
            "sucursal",
            "active",
            "nombre_tipo_prestacion",
            "id_recurso",
            "id_tipo_prestacion",
            "id_prestacion",
            "id_especialidad",
            "id_servicio",
            "id_sucursal",
            "desired_timeframe",
        )

        appointments_data = []
        for appointment in find_appointments:
            appointments_data.append(
                {
                    "id": appointment.id,
                    "name": appointment.doctor_name,
                    "especialidad": appointment.especialidad,
                    "location": appointment.sucursal,
                    "enabled": appointment.active,
                    "tipo_de_turno": appointment.nombre_tipo_prestacion,
                    "doctor_id": appointment.id_recurso,
                    "tipo_de_turno_id": appointment.id_tipo_prestacion,
                    "desired_timeframe": appointment.desired_timeframe,
                    # What the edit form needs to offer the other appointment types
                    "id_prestacion": appointment.id_prestacion,
                    "id_especialidad": appointment.id_especialidad,
                    "id_servicio": appointment.id_servicio,
                    "id_sucursal": appointment.id_sucursal,
                }
            )

        return JsonResponse({"success": True, "appointments": appointments_data})

    def post(self, request: HttpRequest) -> JsonResponse:
        """Create a new FindAppointment"""
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )
        id_servicio = data.get("id_servicio")
        id_sucursal = data.get("id_sucursal")
        id_recurso = data.get("id_recurso")
        id_especialidad = data.get("id_especialidad")
        id_tipo_recurso = data.get("id_tipo_recurso")
        id_prestacion = data.get("id_prestacion")
        id_tipo_prestacion = data.get("id_tipo_prestacion")
        nombre_tipo_prestacion = data.get("nombre_tipo_prestacion")

        if (
            not id_servicio
            or not id_sucursal
            or not id_especialidad
            or not id_prestacion
            or not id_tipo_prestacion
            or not nombre_tipo_prestacion
        ):
            return JsonResponse(
                {
                    "success": False,
                    "error": "id_servicio, id_sucursal, id_especialidad, id_prestacion, id_tipo_prestacion, and nombre_tipo_prestacion are required",
                },
                status=400,
            )

        # Without a doctor the search is for any doctor of the specialty
        if bool(id_recurso) != bool(id_tipo_recurso):
            return JsonResponse(
                {
                    "success": False,
                    "error": "id_recurso and id_tipo_recurso go together",
                },
                status=400,
            )

        id_servicio = parse_id(id_servicio, "id_servicio")
        id_sucursal = parse_id(id_sucursal, "id_sucursal")
        id_especialidad = parse_id(id_especialidad, "id_especialidad")
        id_prestacion = parse_id(id_prestacion, "id_prestacion")
        id_tipo_prestacion = parse_id(id_tipo_prestacion, "id_tipo_prestacion")
        if id_recurso:
            id_recurso = parse_id(id_recurso, "id_recurso")
            id_tipo_recurso = parse_id(id_tipo_recurso, "id_tipo_recurso")

        patient_id = parse_id(data.get("patient_id"), "patient_id")
        # Optimized: Use select_related to fetch user in one query
        patient = get_object_or_404(
            PacienteAllende.objects.select_related("user").only("id", "user__id"),
            id=patient_id,
        )

        doctor_name = data.get("doctor_name")
        servicio = data.get("servicio")
        sucursal = data.get("sucursal")
        especialidad = data.get("especialidad")
        desired_timeframe = parse_timeframe(
            data.get("desired_timeframe", FindAppointment.DEFAULT_DESIRED_TIMEFRAME)
        )

        if patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient does not belong to the current user",
                },
                status=401,
            )

        # Optimized: Use get_or_create to avoid duplicate queries
        existing_appointment, created = FindAppointment.objects.get_or_create(
            patient=patient,
            id_servicio=id_servicio,
            id_sucursal=id_sucursal,
            id_recurso=id_recurso or None,
            id_especialidad=id_especialidad,
            defaults={
                "doctor_name": doctor_name or "",
                "servicio": servicio,
                "sucursal": sucursal,
                "especialidad": especialidad,
                "id_tipo_recurso": id_tipo_recurso or None,
                "id_prestacion": id_prestacion,
                "id_tipo_prestacion": id_tipo_prestacion,
                "nombre_tipo_prestacion": nombre_tipo_prestacion,
                "active": True,
                "desired_timeframe": desired_timeframe,
            },
        )

        if not created:
            # Update only the desired_timeframe field
            existing_appointment.desired_timeframe = desired_timeframe
            existing_appointment.save(update_fields=["desired_timeframe"])
            return JsonResponse(
                {"success": True, "message": "Appointment updated successfully"}
            )

        return JsonResponse(
            {
                "success": True,
                "message": "Appointment created successfully",
                "appointment_id": existing_appointment.id,
            }
        )

    def patch(self, request: HttpRequest) -> JsonResponse:
        """Turn a FindAppointment on or off, or change its appointment type or timeframe"""
        assert isinstance(request.user, User)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )
        appointment_id = data.get("appointment_id")
        changes = find_appointment_changes(data)

        if appointment_id is None or not changes:
            return JsonResponse(
                {
                    "success": False,
                    "error": "appointment_id and at least one of active, desired_timeframe or the appointment type are required",
                },
                status=400,
            )

        # Optimized: Use select_related to fetch patient and user in one query
        appointment = get_object_or_404(
            FindAppointment.objects.select_related("patient__user").only(
                "id", "id_prestacion", "patient__id", "patient__user__id"
            ),
            id=parse_id(appointment_id, "appointment_id"),
        )

        if appointment.patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Appointment does not belong to the current user",
                },
                status=401,
            )

        appointment_type_changed = (
            changes.get("id_prestacion", appointment.id_prestacion)
            != appointment.id_prestacion
        )
        for field, value in changes.items():
            setattr(appointment, field, value)
        with transaction.atomic():
            appointment.save(update_fields=list(changes))
            if appointment_type_changed:
                # Found for the old appointment type, so no longer what is wanted.
                # Booked ones stay: they are real at Allende and can be cancelled.
                BestAppointmentFound.objects.filter(
                    appointment_wanted=appointment, confirmed=False
                ).delete()

        if "active" in changes:
            message = f'Appointment status updated to {"active" if changes["active"] else "inactive"}'
        else:
            message = "Appointment updated successfully"
        return JsonResponse({"success": True, "message": message})

    def delete(self, request: HttpRequest) -> JsonResponse:
        """Delete a FindAppointment and the appointments it found"""
        assert isinstance(request.user, User)

        try:
            appointment_id = json.loads(request.body).get("appointment_id")
        except (json.JSONDecodeError, AttributeError):
            appointment_id = None
        if appointment_id is None:
            return JsonResponse(
                {"success": False, "error": "appointment_id is required"},
                status=400,
            )

        appointment = get_object_or_404(
            FindAppointment.objects.only("id"),
            id=parse_id(appointment_id, "appointment_id"),
            patient__user=request.user,
        )
        # A booked appointment is real at Allende, and the app shows it and
        # cancels it through its search, so the search stays until then
        if BestAppointmentFound.objects.filter(
            appointment_wanted=appointment, confirmed=True, datetime__gte=timezone.now()
        ).exists():
            return JsonResponse(
                {"success": False, "error": "Has a booked appointment"},
                status=409,
            )

        appointment.delete()
        return JsonResponse({"success": True, "message": "Appointment deleted"})


APPOINTMENT_TYPE_FIELDS = (
    "id_prestacion",
    "id_tipo_prestacion",
    "nombre_tipo_prestacion",
)


def find_appointment_changes(data: dict) -> dict:
    """
    The FindAppointment fields a PATCH body changes. The appointment type is
    three fields that only make sense together.
    """
    changes: dict = {}
    if data.get("active") is not None:
        changes["active"] = parse_bool(data["active"], "active")

    timeframe = data.get("desired_timeframe")
    if timeframe is not None:
        changes["desired_timeframe"] = parse_timeframe(timeframe)

    appointment_type = {
        field: data[field] for field in APPOINTMENT_TYPE_FIELDS if data.get(field)
    }
    if appointment_type and len(appointment_type) != len(APPOINTMENT_TYPE_FIELDS):
        raise InvalidInput(f"{', '.join(APPOINTMENT_TYPE_FIELDS)} go together")
    for field in ("id_prestacion", "id_tipo_prestacion"):
        if field in appointment_type:
            appointment_type[field] = parse_id(appointment_type[field], field)
    changes.update(appointment_type)

    return changes


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class BestAppointmentListView(LoginRequiredMixin, View):
    """Class-based view for listing BestAppointmentFound objects"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all BestAppointmentFound objects (excluding not_interested ones)"""
        patient_id = parse_id(request.GET.get("patient_id"), "patient_id")
        patient = get_object_or_404(
            PacienteAllende.objects.select_related("user").only("id", "user__id"),
            id=patient_id,
        )
        if patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient does not belong to the current user",
                },
                status=401,
            )

        # Optimized: Use select_related and only() to fetch specific fields efficiently
        best_appointments = (
            BestAppointmentFound.objects.select_related(
                "appointment_wanted",
            )
            .filter(
                patient=patient.id, not_interested=False, datetime__gte=timezone.now()
            )
            .only(
                "id",
                "datetime",
                "duracion_individual",
                "id_plantilla_turno",
                "id_item_plantilla",
                "confirmed",
                "confirmed_at",
                "doctor_name",
                "appointment_wanted__especialidad",
                "appointment_wanted__sucursal",
                "appointment_wanted__nombre_tipo_prestacion",
            )
        )

        appointments_data = []
        for best_appointment in best_appointments:
            appointment = best_appointment.appointment_wanted
            appointments_data.append(
                {
                    "id": best_appointment.id,
                    "doctor_name": best_appointment.doctor_name,
                    "especialidad": appointment.especialidad,
                    "location": appointment.sucursal,
                    "tipo_de_turno": appointment.nombre_tipo_prestacion,
                    "best_datetime": best_appointment.datetime.isoformat(),
                    "duracion_individual": best_appointment.duracion_individual,
                    "id_plantilla_turno": best_appointment.id_plantilla_turno,
                    "id_item_plantilla": best_appointment.id_item_plantilla,
                    "confirmed": best_appointment.confirmed,
                    "confirmed_at": (
                        best_appointment.confirmed_at.isoformat()
                        if best_appointment.confirmed_at
                        else None
                    ),
                }
            )

        return JsonResponse({"success": True, "best_appointments": appointments_data})

    def patch(self, request: HttpRequest) -> JsonResponse:
        """Mark an appointment as not interested"""
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )
        appointment_id = data.get("appointment_id")
        not_interested = parse_bool(data.get("not_interested", True), "not_interested")

        if appointment_id is None:
            return JsonResponse(
                {
                    "success": False,
                    "error": "appointment_id is required",
                },
                status=400,
            )

        try:
            best_appointment = (
                BestAppointmentFound.objects.select_related("patient__user")
                .only("id", "patient__user__id")
                .get(id=parse_id(appointment_id, "appointment_id"))
            )
            if best_appointment.patient.user != request.user:
                return JsonResponse(
                    {
                        "success": False,
                        "error": "Appointment does not belong to the current user",
                    },
                    status=401,
                )

            best_appointment.not_interested = not_interested
            best_appointment.save(update_fields=["not_interested"])

            return JsonResponse(
                {
                    "success": True,
                    "message": f"Appointment marked as {'not interested' if not_interested else 'interested'}",
                }
            )
        except BestAppointmentFound.DoesNotExist:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Appointment not found",
                },
                status=404,
            )


MAX_PATIENTS_PER_USER = 10


def too_many_credential_checks() -> JsonResponse:
    return JsonResponse(
        {"success": False, "error": "Too many credential checks"}, status=429
    )


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class PatientListView(LoginRequiredMixin, View):
    """Class-based view for listing patients"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all patients"""
        assert isinstance(request.user, User)
        # Optimized: Use only() to fetch specific fields
        patients = PacienteAllende.objects.filter(user=request.user).only(
            "id", "name", "id_paciente", "docid", "updated_at", "login_rejections"
        )

        patients_data = []
        for patient in patients:
            patients_data.append(
                {
                    "id": patient.id,
                    "name": patient.name,
                    "id_paciente": patient.id_paciente,
                    "docid": patient.docid,
                    "password_rejected": patient.password_rejected,
                    "updated_at": (
                        patient.updated_at.isoformat() if patient.updated_at else None
                    ),
                }
            )

        return JsonResponse(
            {
                "success": True,
                "patients": patients_data,
                "selected_patient_id": selected_patient_id(request.user),
            }
        )

    def post(self, request: HttpRequest) -> JsonResponse:
        """Create a new patient"""
        assert isinstance(request.user, User)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )
        name = data.get("name")
        docid = data.get("docid")
        password = data.get("password")

        if not name or not docid or not password:
            return JsonResponse(
                {
                    "success": False,
                    "error": "name, docid, and password are required",
                },
                status=400,
            )

        if (
            PacienteAllende.objects.filter(user=request.user).count()
            >= MAX_PATIENTS_PER_USER
        ):
            return JsonResponse(
                {"success": False, "error": "Patient limit reached"}, status=400
            )
        if not take_credential_check(request.user.id):
            return too_many_credential_checks()

        if not Allende.validate_credentials(dni=docid, password=password):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Invalid credentials",
                },
                status=400,
            )

        if PacienteAllende.objects.with_docid(docid).exists():
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient already exists with this document ID",
                },
                status=400,
            )
        new_patient = PacienteAllende.objects.create(
            user=request.user, name=name, docid=docid, password=password
        )

        # A new account's first patient is the one the app works on
        SelectedPatient.objects.get_or_create(
            user=request.user, defaults={"patient": new_patient}
        )

        return JsonResponse(
            {
                "success": True,
                "message": "Patient created successfully",
                "patient_id": new_patient.id,
            }
        )

    def patch(self, request: HttpRequest) -> JsonResponse:
        """
        Change a patient's Allende DNI or password. New credentials are
        checked with Allende first, and the stored token is dropped so the
        next search logs in with them.
        """
        assert isinstance(request.user, User)
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)

        patient = PacienteAllende.objects.filter(
            id=parse_id(data.get("patient_id"), "patient_id"), user=request.user
        ).first()
        if patient is None:
            return JsonResponse(
                {"success": False, "error": "Patient not found"}, status=404
            )

        update_fields = []

        # An empty DNI or password means "keep the current one"
        docid = (data.get("docid") or "").strip() or patient.docid
        password = data.get("password") or patient.password
        if (docid, password) != (patient.docid, patient.password):
            if (
                PacienteAllende.objects.with_docid(docid)
                .exclude(id=patient.id)
                .exists()
            ):
                return JsonResponse(
                    {
                        "success": False,
                        "error": "Patient already exists with this document ID",
                    },
                    status=400,
                )
            if not take_credential_check(request.user.id):
                return too_many_credential_checks()
            if not Allende.validate_credentials(dni=docid, password=password):
                return JsonResponse(
                    {"success": False, "error": "Invalid credentials"}, status=400
                )
            patient.docid = docid
            patient.password = password
            patient.token = None
            # Allende accepted them, so the search may log in again
            patient.login_rejections = 0
            update_fields += ["docid", "password", "token", "login_rejections"]

        if update_fields:
            patient.save(update_fields=update_fields)
        return JsonResponse({"success": True, "message": "Patient updated"})

    def delete(self, request: HttpRequest) -> JsonResponse:
        """Delete a patient"""
        assert isinstance(request.user, User)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )
        patient_id = data.get("patient_id")

        if not patient_id:
            return JsonResponse(
                {
                    "success": False,
                    "error": "patient_id is required",
                },
                status=400,
            )

        try:
            # Optimized: Use only() to fetch specific fields
            patient = (
                PacienteAllende.objects.filter(
                    id=parse_id(patient_id, "patient_id"), user=request.user
                )
                .only("id")
                .get()
            )
            patient.delete()
            return JsonResponse(
                {
                    "success": True,
                    "message": "Patient deleted successfully",
                }
            )
        except PacienteAllende.DoesNotExist:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient not found",
                },
                status=404,
            )


def selected_patient_id(user: User) -> Optional[int]:
    selection = SelectedPatient.objects.filter(user=user).only("patient_id").first()
    return selection.patient_id if selection else None


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class SelectedPatientView(LoginRequiredMixin, View):
    """Remembers which of the user's patients the app works on"""

    def put(self, request: HttpRequest) -> JsonResponse:
        assert isinstance(request.user, User)
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)
        if not isinstance(data, dict) or "patient_id" not in data:
            return JsonResponse(
                {"success": False, "error": "patient_id is required"}, status=400
            )

        patient_id = data["patient_id"]
        if patient_id is None:
            SelectedPatient.objects.filter(user=request.user).delete()
            return JsonResponse({"success": True, "selected_patient_id": None})

        patient = PacienteAllende.objects.filter(
            id=parse_id(patient_id, "patient_id"), user=request.user
        ).first()
        if patient is None:
            return JsonResponse(
                {"success": False, "error": "Patient not found"}, status=404
            )

        SelectedPatient.objects.update_or_create(
            user=request.user, defaults={"patient": patient}
        )
        return JsonResponse({"success": True, "selected_patient_id": patient.id})


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(invalid_input_is_400, name="dispatch")
class AppointmentView(LoginRequiredMixin, View):
    """Class-based view for confirming appointments"""

    def post(self, request: HttpRequest) -> JsonResponse:
        """Confirm an appointment by calling the Allende reservar endpoint"""
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )

        appointment = get_object_or_404(
            BestAppointmentFound.objects.select_related(
                "patient__user", "appointment_wanted"
            ),
            id=parse_id(data.get("appointment_id"), "appointment_id"),
        )
        if appointment.patient.user != request.user:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Appointment does not belong to the current user",
                },
                status=401,
            )

        return booking_response(booking.book(appointment))

    def delete(self, request: HttpRequest) -> JsonResponse:
        """Cancel an appointment by calling the Allende cancel_appointment endpoint"""
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "error": "Invalid JSON"},
                status=400,
            )

        appointment_id = data.get("appointment_id")
        # Optimized: Use select_related to fetch patient in one query
        appointment = get_object_or_404(
            BestAppointmentFound.objects.select_related("patient").only(
                "id",
                "confirmed",
                "confirmed_id_turno",
                "confirmed_at",
                "patient__id_paciente",
                "patient__id_financiador",
                "patient__id_plan",
                "patient__token",
                "patient__user_id",
            ),
            id=parse_id(appointment_id, "appointment_id"),
        )
        # Cancelling uses the patient's own Allende session, so only their user may
        if appointment.patient.user_id != request.user.id:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Appointment does not belong to the current user",
                },
                status=401,
            )

        if not appointment.confirmed:
            return JsonResponse(
                {"success": False, "error": "Appointment is not confirmed"},
                status=400,
            )

        patient = appointment.patient
        assert isinstance(patient.id_paciente, str)
        assert isinstance(patient.id_financiador, int)
        assert isinstance(patient.id_plan, int)
        assert isinstance(appointment.confirmed_id_turno, int)

        try:
            response = PatientAllende(patient).cancel_appointment(
                appointment.confirmed_id_turno
            )
            if not response.IsOk:
                return JsonResponse(
                    {"success": False, "error": response.Message},
                    status=400,
                )

            # Optimized: Update only specific fields
            appointment.confirmed = False
            appointment.confirmed_id_turno = None
            appointment.confirmed_at = None
            appointment.save(
                update_fields=["confirmed", "confirmed_id_turno", "confirmed_at"]
            )

            return JsonResponse(
                {"success": True, "message": "Appointment cancelled successfully"}
            )
        except UnauthorizedException:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Unauthorized - please re-authenticate",
                },
                status=401,
            )
        except requests.RequestException as e:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Network error - please try again later",
                },
                status=503,
            )


# Shown by the service worker when a notification's link no longer books
BOOKING_LINK_GONE = (
    "Este link ya no sirve para reservar. Abrí la app para ver el turno."
)

# How each booking failure reaches the app
BOOKING_ERRORS = {
    booking.BookingFailure.ALREADY_CONFIRMED: (
        "Appointment is already confirmed",
        400,
    ),
    booking.BookingFailure.LINK_EXPIRED: (BOOKING_LINK_GONE, 410),
    booking.BookingFailure.REJECTED: ("No se pudo obtener el ID del turno", 400),
    booking.BookingFailure.UNAUTHORIZED: (
        "Unauthorized - please re-authenticate",
        401,
    ),
    booking.BookingFailure.NETWORK: ("Network error - please try again later", 503),
}


def booking_response(result: booking.BookingResult) -> JsonResponse:
    if result.failure is None:
        return JsonResponse(
            {"success": True, "message": "Appointment confirmed successfully"}
        )
    error, status = BOOKING_ERRORS[result.failure]
    return JsonResponse({"success": False, "error": error}, status=status)


@method_decorator(csrf_exempt, name="dispatch")
class BookFromNotificationView(View):
    """
    The Reservar button of a push notification. No login: the service worker
    calls the link on its own, so the unguessable token in it is the
    credential. The worker shows the outcome as another notification.
    """

    http_method_names = ["post"]

    def post(self, request: HttpRequest, token: str) -> JsonResponse:
        appointment = (
            BestAppointmentFound.objects.select_related("patient", "appointment_wanted")
            .filter(booking_token=token)
            .first()
        )
        if appointment is None:
            # Never made, or dropped once the appointment was booked
            return JsonResponse(
                {"success": False, "error": BOOKING_LINK_GONE}, status=404
            )

        return booking_response(booking.book_from_link(appointment))


class PushConfigView(LoginRequiredMixin, View):
    """The VAPID public key the browser subscribes with; null when push is off"""

    def get(self, request: HttpRequest) -> JsonResponse:
        return JsonResponse(
            {"success": True, "public_key": settings.VAPID_PUBLIC_KEY or None}
        )


# Each one is a call on every notifier run, so one user cannot add unlimited
MAX_PUSH_SUBSCRIPTIONS_PER_USER = 10


@method_decorator(csrf_exempt, name="dispatch")
class PushSubscriptionView(LoginRequiredMixin, View):
    """The browsers where the current user turned on notifications"""

    def post(self, request: HttpRequest) -> JsonResponse:
        """Save the browser's PushSubscription (its toJSON() form)"""
        assert isinstance(request.user, User)
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)

        endpoint = data.get("endpoint")
        keys = data.get("keys") or {}
        if not endpoint or not keys.get("p256dh") or not keys.get("auth"):
            return JsonResponse(
                {
                    "success": False,
                    "error": "endpoint, keys.p256dh and keys.auth are required",
                },
                status=400,
            )
        if not isinstance(endpoint, str) or not is_push_service(endpoint):
            return JsonResponse(
                {"success": False, "error": "endpoint is not a push service"},
                status=400,
            )

        # The same browser logged in as someone else now notifies them instead
        PushSubscription.objects.update_or_create(
            endpoint=endpoint,
            defaults={
                "user": request.user,
                "p256dh": keys["p256dh"],
                "auth": keys["auth"],
            },
        )
        # Browsers reinstalled or wiped never unsubscribe, so the oldest makes
        # room instead of locking the user out
        oldest = PushSubscription.objects.filter(user=request.user).order_by(
            "-created_at", "-id"
        )[MAX_PUSH_SUBSCRIPTIONS_PER_USER:]
        PushSubscription.objects.filter(
            id__in=list(oldest.values_list("id", flat=True))
        ).delete()
        return JsonResponse({"success": True, "message": "Notifications turned on"})

    def delete(self, request: HttpRequest) -> JsonResponse:
        assert isinstance(request.user, User)
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)

        PushSubscription.objects.filter(
            user=request.user, endpoint=data.get("endpoint")
        ).delete()
        return JsonResponse({"success": True, "message": "Notifications turned off"})


@method_decorator(csrf_exempt, name="dispatch")
class PushTestView(LoginRequiredMixin, View):
    """Send a test notification to every browser of the current user"""

    def post(self, request: HttpRequest) -> JsonResponse:
        assert isinstance(request.user, User)
        sent = send_web_push(
            request.user,
            PushMessage(
                title="Se Canceló",
                body="Notificación de prueba: las notificaciones están activadas.",
            ),
        )
        if sent == 0:
            return JsonResponse(
                {"success": False, "error": "No device got the notification"},
                status=502,
            )
        return JsonResponse({"success": True, "sent": sent})
