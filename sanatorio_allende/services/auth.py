import time

from django.db.models import F
from django.utils import timezone

from sanatorio_allende.allende_api import Allende, PasswordRejectedException
from sanatorio_allende.models import MAX_LOGIN_REJECTIONS, PacienteAllende
from sanatorio_allende.services.notification_text import prettify
from sanatorio_allende.services.web_push import PushMessage, send_web_push

LOGIN_ATTEMPTS = 3


class AllendeAuthService:
    def __init__(self, patient: PacienteAllende):
        self.patient = patient

    def login(self) -> str:
        """Log in, waiting out transient failures. Too slow for a web request."""
        if self.patient.token:
            if not Allende.is_authorized(self.patient.token):
                token_issue_time = self.patient.updated_at
                token_issue_delta_minutes = (
                    timezone.now() - token_issue_time
                ).total_seconds() / 60
                print(f"Token duration: {token_issue_delta_minutes} minutes")

        # Retry login with a simple exponential backoff implementation
        sleep_time = 2
        for attempt in range(1, LOGIN_ATTEMPTS + 1):
            try:
                self.login_once()
                break
            except PasswordRejectedException:
                # The same password gets rejected again, and counts again
                raise
            except Exception as e:
                print(f"Error logging in for patient {self.patient.id}: {str(e)}")
                if attempt == LOGIN_ATTEMPTS:
                    raise Exception(
                        f"Error logging in for patient {self.patient.id}: {str(e)}"
                    )
                time.sleep(sleep_time)
                sleep_time *= 2

        return self.patient.token or ""

    def login_once(self) -> None:
        """Log in and store the resulting token and patient data"""
        if self.patient.password_rejected:
            raise PasswordRejectedException(
                "Allende rejected this password; waiting for a new one"
            )

        allende = Allende(self.patient.token)
        try:
            allende.login(self.patient.docid, self.patient.password)
        except PasswordRejectedException:
            self._count_rejection()
            raise

        self.patient.token = allende.get_auth_header()
        self.patient.login_rejections = 0

        user_id = allende.get_user_id()
        if user_id:
            self.patient.id_paciente = user_id
            user_data = allende.get_user_data()
            self.patient.id_financiador = user_data.id_financiador
            self.patient.id_plan = user_data.id_plan

        self.patient.save(
            update_fields=[
                "token",
                "login_rejections",
                "id_paciente",
                "id_financiador",
                "id_plan",
                "updated_at",
            ]
        )

    def _count_rejection(self) -> None:
        """
        Count it in the database, so concurrent logins each get their own
        count and only the one that crosses the limit tells the user.
        """
        PacienteAllende.objects.filter(id=self.patient.id).update(
            login_rejections=F("login_rejections") + 1
        )
        self.patient.refresh_from_db(fields=["login_rejections"])
        if (
            self.patient.login_rejections == MAX_LOGIN_REJECTIONS + 1
            and self.patient.user
        ):
            send_web_push(
                self.patient.user,
                PushMessage(
                    title="Contraseña incorrecta",
                    body=(
                        f"El Allende rechazó la contraseña de {prettify(self.patient.name)}. "
                        "Actualizala en Pacientes para seguir buscando turnos."
                    ),
                    url="/patients",
                ),
            )
