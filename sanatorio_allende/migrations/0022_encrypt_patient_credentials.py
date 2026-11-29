from typing import Any

from django.db import migrations, models

import sanatorio_allende.fields
from sanatorio_allende.credentials import decrypt, dni_index, encrypt, is_encrypted

TABLE = "sanatorio_allende_pacienteallende"


def encrypt_stored(apps: Any, schema_editor: Any) -> None:
    """Encrypt the values stored in plain text; ones already encrypted are left alone"""
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"SELECT id, docid, password, token FROM {TABLE}")
        for patient_id, docid, password, token in cursor.fetchall():
            if is_encrypted(password):
                continue
            cursor.execute(
                f"UPDATE {TABLE} SET docid = %s, docid_index = %s, password = %s,"
                " token = %s WHERE id = %s",
                [
                    encrypt(docid),
                    dni_index(docid),
                    encrypt(password),
                    None if token is None else encrypt(token),
                    patient_id,
                ],
            )


def decrypt_stored(apps: Any, schema_editor: Any) -> None:
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"SELECT id, docid, password, token FROM {TABLE}")
        for patient_id, docid, password, token in cursor.fetchall():
            if not is_encrypted(password):
                continue
            cursor.execute(
                f"UPDATE {TABLE} SET docid = %s, password = %s, token = %s WHERE id = %s",
                [
                    decrypt(docid),
                    decrypt(password),
                    None if token is None else decrypt(token),
                    patient_id,
                ],
            )


class Migration(migrations.Migration):

    dependencies = [
        ("sanatorio_allende", "0021_remove_pacienteallende_ntfy_topic"),
    ]

    operations = [
        migrations.AlterField(
            model_name="pacienteallende",
            name="docid",
            field=sanatorio_allende.fields.EncryptedTextField(),
        ),
        migrations.AlterField(
            model_name="pacienteallende",
            name="password",
            field=sanatorio_allende.fields.EncryptedTextField(),
        ),
        migrations.AlterField(
            model_name="pacienteallende",
            name="token",
            field=sanatorio_allende.fields.EncryptedTextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="pacienteallende",
            name="docid_index",
            field=models.CharField(
                db_index=True, default="", editable=False, max_length=64
            ),
            preserve_default=False,
        ),
        migrations.RunPython(encrypt_stored, decrypt_stored),
    ]
