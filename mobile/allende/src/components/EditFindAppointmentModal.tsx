import { COLORS, TIMEFRAME_OPTIONS } from "@/src/constants/constants";
import { showAlert } from "@/src/utils/alert";
import { Ionicons } from "@expo/vector-icons";
import React, { useEffect, useState } from "react";
import { ActivityIndicator, Modal, ScrollView, Text, TouchableOpacity, View } from "react-native";
import apiService, { AppointmentType, FindAppointment, FindAppointmentChanges } from "../../services/apiService";

interface Props {
    // The search being edited, or null when the modal is closed
    appointment: FindAppointment | null;
    patientId: number;
    onClose: () => void;
    onSaved: () => void;
}

/** Change the appointment type and timeframe of an existing search */
export default function EditFindAppointmentModal({ appointment, patientId, onClose, onSaved }: Props) {
    const [appointmentTypes, setAppointmentTypes] = useState<AppointmentType[]>([]);
    const [loadingTypes, setLoadingTypes] = useState(false);
    const [selectedTypeId, setSelectedTypeId] = useState<number | null>(null);
    const [selectedTimeframe, setSelectedTimeframe] = useState<string>("anytime");
    const [saving, setSaving] = useState(false);

    useEffect(() => {
        if (!appointment) {
            return;
        }
        setSelectedTypeId(appointment.id_prestacion);
        setSelectedTimeframe(appointment.desired_timeframe);
        setAppointmentTypes([]);
        setLoadingTypes(true);
        apiService
            .getAppointmentTypes(
                patientId,
                appointment.id_especialidad.toString(),
                appointment.id_servicio.toString(),
                appointment.id_sucursal.toString()
            )
            .then((response) => {
                if (response.success && response.data) {
                    setAppointmentTypes(response.data.appointment_types);
                } else {
                    console.error("Failed to fetch appointment types:", response.error);
                }
            })
            .catch((error) => console.error("Error fetching appointment types:", error))
            .finally(() => setLoadingTypes(false));
    }, [appointment, patientId]);

    if (!appointment) {
        return null;
    }

    const selectedType = appointmentTypes.find((type) => type.Id === selectedTypeId);
    const typeChanged = selectedTypeId !== appointment.id_prestacion;
    const timeframeChanged = selectedTimeframe !== appointment.desired_timeframe;
    const canSave = (typeChanged || timeframeChanged) && !saving;

    const save = async () => {
        const changes: FindAppointmentChanges = {};
        if (timeframeChanged) {
            changes.desired_timeframe = selectedTimeframe;
        }
        if (typeChanged && selectedType) {
            changes.id_prestacion = selectedType.Id;
            changes.id_tipo_prestacion = selectedType.IdTipoPrestacion;
            changes.nombre_tipo_prestacion = selectedType.Nombre;
        }

        setSaving(true);
        try {
            const response = await apiService.updateFindAppointment(appointment.id, changes);
            if (response.success) {
                onSaved();
            } else {
                showAlert("Error", response.error || "No se pudo guardar el cambio");
            }
        } catch (error) {
            console.error("Error updating find appointment:", error);
            showAlert("Error", "Error de red al guardar el cambio");
        } finally {
            setSaving(false);
        }
    };

    return (
        <Modal visible transparent animationType="slide" onRequestClose={onClose}>
            <View style={{ flex: 1, backgroundColor: "rgba(0,0,0,0.4)", justifyContent: "flex-end" }}>
                <View style={{
                    backgroundColor: "white",
                    borderTopLeftRadius: 20,
                    borderTopRightRadius: 20,
                    padding: 24,
                    maxHeight: "85%",
                }}>
                    <View style={{ flexDirection: "row", alignItems: "center", marginBottom: 4 }}>
                        <Text style={{ flex: 1, fontSize: 20, fontWeight: "700", color: "#111827" }}>
                            Editar búsqueda
                        </Text>
                        <TouchableOpacity onPress={onClose} style={{ padding: 4 }}>
                            <Ionicons name="close" size={24} color="#6b7280" />
                        </TouchableOpacity>
                    </View>
                    <Text style={{ fontSize: 14, color: "#6b7280", marginBottom: 16 }}>
                        {appointment.name || "Cualquier profesional"} · {appointment.especialidad} · {appointment.location}
                    </Text>

                    <ScrollView showsVerticalScrollIndicator={false}>
                        <Text style={{ fontSize: 16, fontWeight: "600", marginBottom: 8, color: "#111827" }}>
                            Tipo de turno
                        </Text>
                        {loadingTypes ? (
                            <View style={{ flexDirection: "row", alignItems: "center", paddingVertical: 12 }}>
                                <ActivityIndicator size="small" color={COLORS.PRIMARY} style={{ marginRight: 10 }} />
                                <Text style={{ fontSize: 15, color: "#6b7280" }}>Cargando tipos de turno...</Text>
                            </View>
                        ) : (
                            appointmentTypes.map((type) => (
                                <Option
                                    key={type.Id}
                                    label={type.Nombre}
                                    selected={type.Id === selectedTypeId}
                                    onPress={() => setSelectedTypeId(type.Id)}
                                />
                            ))
                        )}
                        {typeChanged && (
                            <Text style={{ fontSize: 13, color: "#b45309", marginTop: 4 }}>
                                Los turnos ya encontrados para el tipo anterior se van a descartar.
                            </Text>
                        )}

                        <Text style={{ fontSize: 16, fontWeight: "600", marginTop: 20, marginBottom: 8, color: "#111827" }}>
                            Buscar turnos dentro de
                        </Text>
                        {TIMEFRAME_OPTIONS.map((option) => (
                            <Option
                                key={option.value}
                                label={option.label}
                                selected={option.value === selectedTimeframe}
                                onPress={() => setSelectedTimeframe(option.value)}
                            />
                        ))}
                    </ScrollView>

                    <TouchableOpacity
                        style={{
                            backgroundColor: canSave ? COLORS.PRIMARY : "#d1d5db",
                            paddingVertical: 14,
                            borderRadius: 12,
                            alignItems: "center",
                            marginTop: 20,
                        }}
                        onPress={save}
                        disabled={!canSave}
                    >
                        {saving ? (
                            <ActivityIndicator size="small" color="white" />
                        ) : (
                            <Text style={{ color: "white", fontSize: 16, fontWeight: "600" }}>Guardar</Text>
                        )}
                    </TouchableOpacity>
                </View>
            </View>
        </Modal>
    );
}

function Option({ label, selected, onPress }: { label: string; selected: boolean; onPress: () => void }) {
    return (
        <TouchableOpacity
            onPress={onPress}
            style={{
                flexDirection: "row",
                alignItems: "center",
                paddingVertical: 12,
                paddingHorizontal: 14,
                marginBottom: 6,
                borderRadius: 10,
                borderWidth: 1,
                borderColor: selected ? COLORS.PRIMARY : "#e5e7eb",
                backgroundColor: selected ? "#eef0fb" : "white",
            }}
        >
            <Ionicons
                name={selected ? "radio-button-on" : "radio-button-off"}
                size={20}
                color={selected ? COLORS.PRIMARY : "#9ca3af"}
                style={{ marginRight: 10 }}
            />
            <Text style={{ fontSize: 15, color: "#111827" }}>{label}</Text>
        </TouchableOpacity>
    );
}
