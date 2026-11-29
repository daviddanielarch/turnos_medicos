import json
import re
from typing import Optional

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
from sanatorio_allende.services.ntfy import send_ntfy
from sanatorio_allende.services.web_push import PushMessage, send_web_push
from sanatorio_allende.services.patient_allende import PatientAllende

from .models import (
    BestAppointmentFound,
    FindAppointment,
    PacienteAllende,
    PushSubscription,
    SelectedPatient,
)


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
class DoctorListView(LoginRequiredMixin, View):
    """Class-based view for listing doctors"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all doctors with their specialties and locations"""
        pattern = request.GET.get("pattern", "")
        patient_id = request.GET.get("patient_id")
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
class AppointmentTypeListView(LoginRequiredMixin, View):
    """Class-based view for listing appointment types for a specific doctor"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get appointment types for a specific doctor"""
        patient_id = request.GET.get("patient_id")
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
        id_especialidad = request.GET["id_especialidad"]
        id_servicio = request.GET["id_servicio"]
        id_sucursal = request.GET["id_sucursal"]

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
class FindAppointmentView(LoginRequiredMixin, View):
    """Class-based view for FindAppointment CRUD operations"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all FindAppointment objects with optional time filtering"""
        # Get optional seconds parameter for filtering recent appointments
        patient_id = request.GET.get("patient_id")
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

        patient_id = data.get("patient_id")
        # Optimized: Use select_related to fetch user in one query
        patient = get_object_or_404(
            PacienteAllende.objects.select_related("user").only("id", "user__id"),
            id=patient_id,
        )

        doctor_name = data.get("doctor_name")
        servicio = data.get("servicio")
        sucursal = data.get("sucursal")
        especialidad = data.get("especialidad")
        desired_timeframe = data.get(
            "desired_timeframe", FindAppointment.DEFAULT_DESIRED_TIMEFRAME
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
        try:
            changes = find_appointment_changes(data)
        except ValueError as e:
            return JsonResponse({"success": False, "error": str(e)}, status=400)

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
            id=appointment_id,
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
    changes = {}
    if data.get("active") is not None:
        changes["active"] = data["active"]

    timeframe = data.get("desired_timeframe")
    if timeframe is not None:
        if timeframe not in FindAppointment.DESIRED_TIMEFRAMES:
            raise ValueError(
                f"desired_timeframe must be one of {', '.join(FindAppointment.DESIRED_TIMEFRAMES)}"
            )
        changes["desired_timeframe"] = timeframe

    appointment_type = {
        field: data[field] for field in APPOINTMENT_TYPE_FIELDS if data.get(field)
    }
    if appointment_type and len(appointment_type) != len(APPOINTMENT_TYPE_FIELDS):
        raise ValueError(f"{', '.join(APPOINTMENT_TYPE_FIELDS)} go together")
    changes.update(appointment_type)

    return changes


@method_decorator(csrf_exempt, name="dispatch")
class BestAppointmentListView(LoginRequiredMixin, View):
    """Class-based view for listing BestAppointmentFound objects"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all BestAppointmentFound objects (excluding not_interested ones)"""
        patient_id = request.GET.get("patient_id")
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
        not_interested = data.get("not_interested", True)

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
                .get(id=appointment_id)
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


@method_decorator(csrf_exempt, name="dispatch")
class PatientListView(LoginRequiredMixin, View):
    """Class-based view for listing patients"""

    def get(self, request: HttpRequest) -> JsonResponse:
        """Get all patients"""
        assert isinstance(request.user, User)
        # Optimized: Use only() to fetch specific fields
        patients = PacienteAllende.objects.filter(user=request.user).only(
            "id", "name", "id_paciente", "docid", "ntfy_topic", "updated_at"
        )

        patients_data = []
        for patient in patients:
            patients_data.append(
                {
                    "id": patient.id,
                    "name": patient.name,
                    "id_paciente": patient.id_paciente,
                    "docid": patient.docid,
                    "ntfy_topic": patient.ntfy_topic,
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

        if not Allende.validate_credentials(dni=docid, password=password):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Invalid credentials",
                },
                status=400,
            )

        # Optimized: Use get_or_create to avoid duplicate queries
        existing_patient, created = PacienteAllende.objects.get_or_create(
            docid=docid,
            defaults={
                "user": request.user,
                "name": name,
                "password": password,
            },
        )

        if not created:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Patient already exists with this document ID",
                },
                status=400,
            )

        # A new account's first patient is the one the app works on
        SelectedPatient.objects.get_or_create(
            user=request.user, defaults={"patient": existing_patient}
        )

        return JsonResponse(
            {
                "success": True,
                "message": "Patient created successfully",
                "patient_id": existing_patient.id,
            }
        )

    def patch(self, request: HttpRequest) -> JsonResponse:
        """
        Change a patient's Allende DNI or password, or their ntfy topic. New
        credentials are checked with Allende first, and the stored token is
        dropped so the next search logs in with them.
        """
        assert isinstance(request.user, User)
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)

        patient = PacienteAllende.objects.filter(
            id=data.get("patient_id"), user=request.user
        ).first()
        if patient is None:
            return JsonResponse(
                {"success": False, "error": "Patient not found"}, status=404
            )

        update_fields = []

        if "ntfy_topic" in data:
            topic = (data["ntfy_topic"] or "").strip()
            if topic and not NTFY_TOPIC.match(topic):
                return JsonResponse(
                    {
                        "success": False,
                        "error": "ntfy_topic must be up to 64 letters, digits, - or _",
                    },
                    status=400,
                )
            patient.ntfy_topic = topic
            update_fields.append("ntfy_topic")

        # An empty DNI or password means "keep the current one"
        docid = (data.get("docid") or "").strip() or patient.docid
        password = data.get("password") or patient.password
        if (docid, password) != (patient.docid, patient.password):
            if (
                PacienteAllende.objects.filter(docid=docid)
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
            if not Allende.validate_credentials(dni=docid, password=password):
                return JsonResponse(
                    {"success": False, "error": "Invalid credentials"}, status=400
                )
            patient.docid = docid
            patient.password = password
            patient.token = None
            update_fields += ["docid", "password", "token"]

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
                PacienteAllende.objects.filter(id=patient_id, user=request.user)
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
            id=patient_id, user=request.user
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
            id=data.get("appointment_id"),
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
            ),
            id=appointment_id,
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


# The characters ntfy accepts in a topic name
NTFY_TOPIC = re.compile(r"^[-_A-Za-z0-9]{1,64}$")


@method_decorator(csrf_exempt, name="dispatch")
class PatientNtfyTestView(LoginRequiredMixin, View):
    """Publish a test notification to a patient's ntfy topic"""

    def post(self, request: HttpRequest) -> JsonResponse:
        assert isinstance(request.user, User)
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)

        patient = PacienteAllende.objects.filter(
            id=data.get("patient_id"), user=request.user
        ).first()
        if patient is None:
            return JsonResponse(
                {"success": False, "error": "Patient not found"}, status=404
            )
        if not patient.ntfy_topic:
            return JsonResponse(
                {"success": False, "error": "The patient has no ntfy topic"},
                status=400,
            )

        result = send_ntfy(
            patient.ntfy_topic,
            "Turnos Médicos",
            f"Notificación de prueba para {patient.name}: ntfy está bien configurado.",
        )
        if not result.success:
            return JsonResponse({"success": False, "error": result.error}, status=502)
        return JsonResponse({"success": True, "message": "Test notification sent"})


# How each booking failure reaches the app
BOOKING_ERRORS = {
    booking.BookingFailure.ALREADY_CONFIRMED: (
        "Appointment is already confirmed",
        400,
    ),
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
    The Reservar button of an ntfy notification. No login: the ntfy app calls
    the link on its own, so the unguessable token in it is the credential.
    The outcome is published back to the patient's topic, since the ntfy app
    does not show the response.
    """

    http_method_names = ["post"]

    def post(self, request: HttpRequest, token: str) -> JsonResponse:
        appointment = get_object_or_404(
            BestAppointmentFound.objects.select_related(
                "patient", "appointment_wanted"
            ),
            booking_token=token,
        )

        result = booking.book(appointment)

        when = timezone.localtime(appointment.datetime).strftime("%d/%m/%Y %H:%M")
        if result.success:
            title = "Turno reservado"
            message = f"{appointment.doctor_name} - {when}"
        else:
            assert result.failure is not None
            title = "No se pudo reservar el turno"
            message = f"{appointment.doctor_name} - {when}: " + (
                result.detail or BOOKING_ERRORS[result.failure][0]
            )
        if appointment.patient.ntfy_topic:
            send_ntfy(appointment.patient.ntfy_topic, title, message)

        return booking_response(result)


class PushConfigView(LoginRequiredMixin, View):
    """The VAPID public key the browser subscribes with; null when push is off"""

    def get(self, request: HttpRequest) -> JsonResponse:
        return JsonResponse(
            {"success": True, "public_key": settings.VAPID_PUBLIC_KEY or None}
        )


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

        # The same browser logged in as someone else now notifies them instead
        PushSubscription.objects.update_or_create(
            endpoint=endpoint,
            defaults={
                "user": request.user,
                "p256dh": keys["p256dh"],
                "auth": keys["auth"],
            },
        )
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
                title="Turnos Médicos",
                body="Notificación de prueba: las notificaciones están activadas.",
            ),
        )
        if sent == 0:
            return JsonResponse(
                {"success": False, "error": "No device got the notification"},
                status=502,
            )
        return JsonResponse({"success": True, "sent": sent})
