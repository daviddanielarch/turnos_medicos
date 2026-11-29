"""
A patient's Allende DNI, password and token are kept encrypted in the
database, and read back in plain text by the app.
"""

import importlib
import json
from types import SimpleNamespace
from typing import Any, Iterator
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth.models import User
from django.core.exceptions import FieldError, ImproperlyConfigured
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import override_settings
from django.urls import reverse

from liftoff.credentials_keys import (
    DEVELOPMENT_CREDENTIALS_KEY,
    credentials_keys_from,
)
from sanatorio_allende.models import PacienteAllende

DNI = "30123456"
PASSWORD = "clave-de-allende"
TOKEN = "Bearer allende-session"


def raw_columns(patient_id: int) -> tuple:
    """What is actually stored, without going through the model"""
    table = PacienteAllende._meta.db_table
    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT docid, password, token FROM {table} WHERE id = %s", [patient_id]
        )
        return tuple(cursor.fetchone())


def make_patient(user: User, dni: str = DNI) -> PacienteAllende:
    return PacienteAllende.objects.create(
        user=user, name="María", docid=dni, password=PASSWORD, token=TOKEN
    )


class TestStoredEncrypted:
    @pytest.mark.django_db
    def test_the_database_never_holds_the_plain_values(self, user: User) -> None:
        patient = make_patient(user)

        stored = raw_columns(patient.id)

        for plain, raw in zip((DNI, PASSWORD, TOKEN), stored):
            assert plain not in raw

    @pytest.mark.django_db
    def test_the_app_reads_them_back_in_plain_text(self, user: User) -> None:
        patient_id = make_patient(user).id

        patient = PacienteAllende.objects.get(id=patient_id)

        assert (patient.docid, patient.password, patient.token) == (
            DNI,
            PASSWORD,
            TOKEN,
        )

    @pytest.mark.django_db
    def test_a_missing_token_stays_missing(self, user: User) -> None:
        patient = make_patient(user)
        patient.token = None
        patient.save(update_fields=["token"])

        assert PacienteAllende.objects.get(id=patient.id).token is None
        assert raw_columns(patient.id)[2] is None

    @pytest.mark.django_db
    def test_saving_only_the_token_keeps_the_dni_findable(self, user: User) -> None:
        make_patient(user)
        patient = PacienteAllende.objects.only("id", "token").get()
        patient.token = "Bearer new"
        patient.save(update_fields=["token"])

        assert PacienteAllende.objects.with_docid(DNI).exists()

    @pytest.mark.django_db
    def test_filtering_on_an_encrypted_column_is_refused(self) -> None:
        # The ciphertext changes on every save, so such a filter would
        # silently match nothing
        with pytest.raises(FieldError):
            PacienteAllende.objects.filter(docid=DNI).exists()


class TestFindByDni:
    @pytest.mark.django_db
    def test_finds_the_patient_with_that_dni(self, user: User) -> None:
        patient = make_patient(user)

        assert list(PacienteAllende.objects.with_docid(DNI)) == [patient]
        assert list(PacienteAllende.objects.with_docid(f" {DNI} ")) == [patient]
        assert not PacienteAllende.objects.with_docid("99999999").exists()

    @pytest.mark.django_db
    def test_a_changed_dni_is_found_by_its_new_value(self, user: User) -> None:
        patient = make_patient(user)
        patient.docid = "28456789"
        patient.save(update_fields=["docid"])

        assert PacienteAllende.objects.with_docid("28456789").exists()
        assert not PacienteAllende.objects.with_docid(DNI).exists()


def valid_allende_credentials() -> Any:
    return patch(
        "sanatorio_allende.views.Allende.validate_credentials", return_value=True
    )


class TestDuplicateDni:
    @pytest.mark.django_db
    def test_adding_a_patient_with_a_dni_already_stored_is_refused(
        self, client: Any, user: User
    ) -> None:
        make_patient(user)
        url = reverse("sanatorio_allende:api_patients")

        with valid_allende_credentials():
            response = client.post(
                url,
                json.dumps({"name": "Otra", "docid": DNI, "password": "x"}),
                content_type="application/json",
            )

        assert response.status_code == 400
        assert "already exists" in json.loads(response.content)["error"]
        assert PacienteAllende.objects.count() == 1

    @pytest.mark.django_db
    def test_changing_a_dni_to_one_already_stored_is_refused(
        self, client: Any, user: User
    ) -> None:
        make_patient(user)
        other = make_patient(user, dni="28456789")
        url = reverse("sanatorio_allende:api_patients")

        with valid_allende_credentials():
            response = client.patch(
                url,
                json.dumps({"patient_id": other.id, "docid": DNI}),
                content_type="application/json",
            )

        assert response.status_code == 400
        other.refresh_from_db()
        assert other.docid == "28456789"


OLD_KEY = Fernet.generate_key().decode()
NEW_KEY = Fernet.generate_key().decode()


class TestKeyRotation:
    @pytest.mark.django_db
    def test_values_saved_with_the_old_key_still_work_after_adding_a_new_one(
        self, user: User
    ) -> None:
        with override_settings(PATIENT_CREDENTIALS_KEYS=[OLD_KEY]):
            patient_id = make_patient(user).id

        with override_settings(PATIENT_CREDENTIALS_KEYS=[NEW_KEY, OLD_KEY]):
            assert PacienteAllende.objects.get(id=patient_id).password == PASSWORD
            assert PacienteAllende.objects.with_docid(DNI).exists()

    @pytest.mark.django_db
    def test_the_rotate_command_moves_everything_to_the_new_key(
        self, user: User
    ) -> None:
        with override_settings(PATIENT_CREDENTIALS_KEYS=[OLD_KEY]):
            patient_id = make_patient(user).id

        with override_settings(PATIENT_CREDENTIALS_KEYS=[NEW_KEY, OLD_KEY]):
            call_command("rotate_patient_credentials")

        with override_settings(PATIENT_CREDENTIALS_KEYS=[NEW_KEY]):
            patient = PacienteAllende.objects.get(id=patient_id)
            assert (patient.docid, patient.password, patient.token) == (
                DNI,
                PASSWORD,
                TOKEN,
            )
            assert PacienteAllende.objects.with_docid(DNI).exists()


class TestKeysFromEnvironment:
    def test_uses_the_keys_from_the_environment_newest_first(self) -> None:
        environ = {
            "PATIENT_CREDENTIALS_KEYS": f"{NEW_KEY}, {OLD_KEY}",
            "RAILWAY_ENVIRONMENT_NAME": "production",
        }

        assert credentials_keys_from(environ) == [NEW_KEY, OLD_KEY]

    def test_refuses_to_start_on_railway_without_a_key(self) -> None:
        with pytest.raises(ImproperlyConfigured, match="PATIENT_CREDENTIALS_KEYS"):
            credentials_keys_from({"RAILWAY_ENVIRONMENT_NAME": "production"})

    def test_refuses_a_key_that_is_not_a_fernet_key(self) -> None:
        with pytest.raises(ImproperlyConfigured, match="PATIENT_CREDENTIALS_KEYS"):
            credentials_keys_from({"PATIENT_CREDENTIALS_KEYS": "not-a-key"})

    def test_local_runs_get_a_development_key(self) -> None:
        assert credentials_keys_from({}) == [DEVELOPMENT_CREDENTIALS_KEY]


BEFORE_ENCRYPTION = ("sanatorio_allende", "0021_remove_pacienteallende_ntfy_topic")
ENCRYPTION = ("sanatorio_allende", "0022_encrypt_patient_credentials")


def migrate_to(target: tuple) -> None:
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate([target])


def migrate_to_latest() -> None:
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


class TestMigration:
    @pytest.fixture(autouse=True)
    def back_to_the_latest_schema(self) -> Iterator[None]:
        # These tests move the schema back; later migrations must be there again
        yield
        migrate_to_latest()

    @pytest.mark.django_db(transaction=True)
    def test_encrypts_the_patients_already_stored(self, user: User) -> None:
        migrate_to(BEFORE_ENCRYPTION)
        table = PacienteAllende._meta.db_table
        with connection.cursor() as cursor:
            cursor.execute(
                f"INSERT INTO {table} (user_id, name, docid, password, token, updated_at)"
                " VALUES (%s, 'María', %s, %s, %s, now()) RETURNING id",
                [user.id, DNI, PASSWORD, TOKEN],
            )
            patient_id = cursor.fetchone()[0]

        migrate_to(ENCRYPTION)
        # Running the data step again must not encrypt twice
        migration = importlib.import_module(
            "sanatorio_allende.migrations.0022_encrypt_patient_credentials"
        )
        migration.encrypt_stored(None, SimpleNamespace(connection=connection))

        # Only the columns 0022 knows: later migrations aren't applied here
        patient = PacienteAllende.objects.only("docid", "password", "token").get(
            id=patient_id
        )
        assert (patient.docid, patient.password, patient.token) == (
            DNI,
            PASSWORD,
            TOKEN,
        )
        assert PASSWORD not in raw_columns(patient_id)[1]
        assert PacienteAllende.objects.with_docid(DNI).exists()

    @pytest.mark.django_db(transaction=True)
    def test_going_back_restores_the_plain_values(self, user: User) -> None:
        patient_id = make_patient(user).id

        migrate_to(BEFORE_ENCRYPTION)

        assert raw_columns(patient_id) == (DNI, PASSWORD, TOKEN)
        migrate_to(ENCRYPTION)
