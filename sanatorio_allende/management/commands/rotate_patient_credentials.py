from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from sanatorio_allende.models import PacienteAllende


class Command(BaseCommand):
    help = (
        "Re-encrypt every patient's Allende credentials with the newest key in "
        "PATIENT_CREDENTIALS_KEYS, so the older keys can then be removed"
    )

    def handle(self, *args: Any, **options: Any) -> None:
        count = 0
        with transaction.atomic():
            # Saving encrypts with the newest key and redoes the DNI's HMAC
            for patient in PacienteAllende.objects.select_for_update():
                patient.save(update_fields=["docid", "password", "token"])
                count += 1
        self.stdout.write(f"Re-encrypted {count} patients")
