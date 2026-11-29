import { COLORS } from "@/src/constants/constants";
import { showAlert } from "@/src/utils/alert";
import { Ionicons } from "@expo/vector-icons";
import React, { useEffect, useState } from "react";
import { ActivityIndicator, Modal, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import apiService, { Patient, PatientChanges } from "../../services/apiService";

interface Props {
    // The patient being edited, or null when the modal is closed
    patient: Patient | null;
    onClose: () => void;
    onSaved: () => void;
}

/** Change a patient's Allende DNI and password, and their ntfy topic */
export default function EditPatientModal({ patient, onClose, onSaved }: Props) {
    const [docid, setDocid] = useState("");
    const [password, setPassword] = useState("");
    const [ntfyTopic, setNtfyTopic] = useState("");
    const [busy, setBusy] = useState<"save" | "test" | null>(null);

    useEffect(() => {
        if (patient) {
            setDocid(patient.docid);
            setPassword("");
            setNtfyTopic(patient.ntfy_topic);
        }
    }, [patient]);

    if (!patient) {
        return null;
    }

    const changes: PatientChanges = {};
    if (docid.trim() && docid.trim() !== patient.docid) {
        changes.docid = docid.trim();
    }
    if (password) {
        changes.password = password;
    }
    if (ntfyTopic.trim() !== patient.ntfy_topic) {
        changes.ntfy_topic = ntfyTopic.trim();
    }
    const hasChanges = Object.keys(changes).length > 0;
    const checksWithAllende = changes.docid !== undefined || changes.password !== undefined;

    const save = async () => {
        setBusy("save");
        try {
            const response = await apiService.updatePatient(patient.id, changes);
            if (response.success) {
                onSaved();
            } else {
                showAlert(
                    "No se pudo guardar",
                    response.error === "Invalid credentials"
                        ? "Allende rechazó el DNI o la contraseña."
                        : response.error || "Error desconocido"
                );
            }
        } finally {
            setBusy(null);
        }
    };

    const sendTest = async () => {
        setBusy("test");
        try {
            const response = await apiService.sendPatientNtfyTest(patient.id);
            if (response.success) {
                showAlert("Enviada", `Revisá el canal "${patient.ntfy_topic}" en ntfy.`);
            } else {
                showAlert("No se pudo enviar", response.error || "Error desconocido");
            }
        } finally {
            setBusy(null);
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
                    maxHeight: "90%",
                }}>
                    <View style={{ flexDirection: "row", alignItems: "center", marginBottom: 16 }}>
                        <Text style={{ flex: 1, fontSize: 20, fontWeight: "700", color: "#111827" }}>
                            {patient.name}
                        </Text>
                        <TouchableOpacity onPress={onClose} style={{ padding: 4 }}>
                            <Ionicons name="close" size={24} color="#6b7280" />
                        </TouchableOpacity>
                    </View>

                    <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
                        <SectionTitle icon="key-outline" title="Acceso a Allende" />
                        <Field label="DNI" value={docid} onChangeText={setDocid} keyboardType="numeric" />
                        <Field
                            label="Contraseña"
                            value={password}
                            onChangeText={setPassword}
                            placeholder="Dejala vacía para no cambiarla"
                            secure
                        />
                        {checksWithAllende && (
                            <Text style={{ fontSize: 13, color: "#6b7280", marginTop: -6, marginBottom: 12 }}>
                                Al guardar se verifican con Allende.
                            </Text>
                        )}

                        <SectionTitle icon="notifications-outline" title="Notificaciones por ntfy" />
                        <Field
                            label="Canal de ntfy.sh"
                            value={ntfyTopic}
                            onChangeText={setNtfyTopic}
                            placeholder="Vacío para no usar ntfy"
                        />
                        <Text style={{ fontSize: 13, color: "#6b7280", marginTop: -6, marginBottom: 4 }}>
                            Los avisos de turnos de este paciente también llegan a este canal. Suscribite a él en la app de ntfy.
                        </Text>
                        {patient.ntfy_topic !== "" && (
                            <TouchableOpacity
                                onPress={sendTest}
                                disabled={busy !== null}
                                style={{ flexDirection: "row", alignItems: "center", paddingVertical: 10 }}
                            >
                                {busy === "test" ? (
                                    <ActivityIndicator size="small" color={COLORS.PRIMARY} style={{ marginRight: 6 }} />
                                ) : (
                                    <Ionicons name="send-outline" size={16} color={COLORS.PRIMARY} style={{ marginRight: 6 }} />
                                )}
                                <Text style={{ fontSize: 15, fontWeight: "600", color: COLORS.PRIMARY }}>
                                    Enviar notificación de prueba
                                </Text>
                            </TouchableOpacity>
                        )}
                    </ScrollView>

                    <TouchableOpacity
                        style={{
                            backgroundColor: hasChanges && busy === null ? COLORS.PRIMARY : "#d1d5db",
                            paddingVertical: 14,
                            borderRadius: 12,
                            alignItems: "center",
                            marginTop: 16,
                        }}
                        onPress={save}
                        disabled={!hasChanges || busy !== null}
                    >
                        {busy === "save" ? (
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

function SectionTitle({ icon, title }: { icon: keyof typeof Ionicons.glyphMap; title: string }) {
    return (
        <View style={{ flexDirection: "row", alignItems: "center", marginTop: 4, marginBottom: 10 }}>
            <Ionicons name={icon} size={18} color={COLORS.PRIMARY} style={{ marginRight: 6 }} />
            <Text style={{ fontSize: 16, fontWeight: "600", color: "#111827" }}>{title}</Text>
        </View>
    );
}

function Field({ label, value, onChangeText, placeholder, secure, keyboardType }: {
    label: string;
    value: string;
    onChangeText: (text: string) => void;
    placeholder?: string;
    secure?: boolean;
    keyboardType?: "numeric";
}) {
    return (
        <View style={{ marginBottom: 14 }}>
            <Text style={{ fontSize: 14, fontWeight: "600", color: "#374151", marginBottom: 6 }}>{label}</Text>
            <TextInput
                value={value}
                onChangeText={onChangeText}
                placeholder={placeholder}
                placeholderTextColor="#9ca3af"
                secureTextEntry={secure}
                keyboardType={keyboardType}
                autoCapitalize="none"
                autoCorrect={false}
                style={{
                    borderWidth: 1,
                    borderColor: "#e5e7eb",
                    borderRadius: 10,
                    paddingHorizontal: 12,
                    paddingVertical: 10,
                    fontSize: 15,
                    color: "#111827",
                }}
            />
        </View>
    );
}
