from typing import Any, Optional

from django.core.exceptions import FieldError
from django.db import models

from sanatorio_allende.credentials import decrypt, encrypt


class EncryptedTextField(models.TextField):
    """
    Text kept encrypted in the database and plain in Python. It can't be
    filtered on, since its ciphertext changes on every save: such a filter
    would silently match nothing, so it raises instead.
    """

    def from_db_value(self, value: Optional[str], *args: Any) -> Optional[str]:
        return None if value is None else decrypt(value)

    def get_prep_value(self, value: Any) -> Optional[str]:
        value = super().get_prep_value(value)
        return None if value is None else encrypt(value)

    def get_lookup(self, lookup_name: str) -> Any:
        if lookup_name == "isnull":
            return super().get_lookup(lookup_name)
        raise FieldError(
            f"{self.name} is encrypted and can't be filtered with '{lookup_name}'"
        )
