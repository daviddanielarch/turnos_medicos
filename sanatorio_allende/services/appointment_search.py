from typing import Optional

from sanatorio_allende.allende_api import Allende, AllendeDoctor
from sanatorio_allende.models import FindAppointment, PacienteAllende

# Allende requires this to identify the calling system. Without it the API still
# answers 200 with an empty result set and no validation messages, so the search
# silently finds nothing instead of failing.
ALLENDE_CLIENT_SYSTEM_ID = 2

# Allende's way of saying "any doctor" in search criteria
ANY_DOCTOR = 0


def find_best_appointment(
    allende: Allende, appointment_to_find: FindAppointment, patient: PacienteAllende
) -> Optional[dict]:
    """
    The earliest appointment for what the patient is looking for, with the
    doctor it is with under "doctor", or None when there is none.
    """
    criteria = _search_criteria(appointment_to_find, patient)

    doctor = _doctor_to_search(allende, appointment_to_find, criteria)
    if doctor is None:
        return None

    appointment = allende.search_best_date_appointment(
        {
            **criteria,
            "IdRecurso": doctor.id_recurso,
            "IdTipoRecurso": doctor.id_tipo_recurso,
        }
    )
    if appointment is None:
        return None

    return {**appointment, "doctor": doctor}


def _doctor_to_search(
    allende: Allende, appointment_to_find: FindAppointment, criteria: dict
) -> Optional[AllendeDoctor]:
    if appointment_to_find.id_recurso is None:
        return allende.find_doctor_with_earliest_appointment(
            {**criteria, "IdRecurso": ANY_DOCTOR, "IdTipoRecurso": ANY_DOCTOR}
        )

    assert appointment_to_find.id_tipo_recurso is not None
    return AllendeDoctor(
        id_recurso=appointment_to_find.id_recurso,
        id_tipo_recurso=appointment_to_find.id_tipo_recurso,
        name=appointment_to_find.doctor_name,
    )


def _search_criteria(
    appointment_to_find: FindAppointment, patient: PacienteAllende
) -> dict:
    assert patient.id_paciente is not None
    return {
        "IdPaciente": int(patient.id_paciente),
        "IdServicio": appointment_to_find.id_servicio,
        "IdSucursal": appointment_to_find.id_sucursal,
        "IdEspecialidad": appointment_to_find.id_especialidad,
        "ControlarEdad": False,
        "IdSistemaCliente": ALLENDE_CLIENT_SYSTEM_ID,
        "IdFinanciador": patient.id_financiador,
        "IdPlan": patient.id_plan,
        "Prestaciones": [
            {
                "IdPrestacion": appointment_to_find.id_prestacion,
                "IdItemSolicitudEstudios": 0,
            }
        ],
    }
