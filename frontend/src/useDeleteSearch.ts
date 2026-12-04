import { useState } from "react";
import { showAlert } from "./alert";
import apiService, { FindAppointment } from "./api";
import { withId, withoutId } from "./idSet";

function alertDeleteFailure(error: string | undefined) {
    if (error === "Has a booked appointment") {
        showAlert(
            "No se puede borrar",
            "Esta búsqueda tiene un turno reservado. Primero cancelá el turno reservado desde Turnos.",
        );
    } else {
        showAlert("Error", error || "No se pudo borrar la búsqueda");
    }
}

/** Asks to confirm and deletes a search; onDeleted gets its id once the backend has deleted it */
export function useDeleteSearch(onDeleted: (id: number) => void) {
    const [deletingIds, setDeletingIds] = useState<Set<number>>(new Set());

    const deleteSearch = async (search: FindAppointment) => {
        setDeletingIds((prev) => withId(prev, search.id));
        try {
            const response = await apiService.deleteFindAppointment(search.id);
            if (response.success) {
                onDeleted(search.id);
            } else {
                alertDeleteFailure(response.error);
            }
        } catch (error) {
            console.error("Error deleting find appointment:", error);
            showAlert("Error", "Error de red al borrar la búsqueda");
        } finally {
            setDeletingIds((prev) => withoutId(prev, search.id));
        }
    };

    const confirmDelete = (search: FindAppointment) => {
        showAlert("Borrar búsqueda", "¿Querés borrar esta búsqueda? También se descartan los turnos que encontró.", [
            { text: "Cancelar", style: "cancel" },
            { text: "Borrar", style: "destructive", onPress: () => deleteSearch(search) },
        ]);
    };

    return { confirmDelete, isDeleting: (id: number) => deletingIds.has(id) };
}
