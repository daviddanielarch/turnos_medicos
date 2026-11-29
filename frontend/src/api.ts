import { API_HOST } from "./config";

export interface ApiResponse<T = any> {
    success: boolean;
    data?: T;
    error?: string;
    message?: string;
}

export interface FindAppointment {
    id: number;
    name: string;
    location: string;
    especialidad: string;
    enabled: boolean;
    tipo_de_turno: string;
    desired_timeframe: string;
    // null when the search is for any doctor of the specialty
    doctor_id: number | null;
    tipo_de_turno_id: number;
    id_prestacion: number;
    id_especialidad: number;
    id_servicio: number;
    id_sucursal: number;
}

interface FindAppointmentsResponse {
    appointments: FindAppointment[];
}

export interface FindAppointmentChanges {
    active?: boolean;
    desired_timeframe?: string;
    // The appointment type: all three or none
    id_prestacion?: number;
    id_tipo_prestacion?: number;
    nombre_tipo_prestacion?: string;
}

export interface Specialty {
    IdEspecialidad: number;
    Especialidad: string;
    IdServicio: number;
    Servicio: string;
    IdSucursal: number;
    Sucursal: string;
}

export interface Doctor extends Specialty {
    IdRecurso: number;
    IdTipoRecurso: number;
    NumeroMatricula: number;
    Nombre: string;
}

interface DoctorsResponse {
    Especialidades: Specialty[];
    Profesionales: Doctor[];
}

export interface AppointmentType {
    IdTipoPrestacion: number;
    Activo: boolean;
    HabilitadaTelemedicina: boolean;
    Prefacturables: string;
    Id: number;
    Nombre: string;
}

interface AppointmentTypesResponse {
    appointment_types: AppointmentType[];
}

interface CreateFindAppointmentResponse {
    success: boolean;
    message: string;
    appointment_id?: number;
}

interface ConfirmAppointmentResponse {
    success: boolean;
    message: string;
}

export interface Patient {
    id: number;
    name: string;
    id_paciente: string | null;
    docid: string;
    // Allende kept rejecting the stored password; searches wait for a new one
    password_rejected: boolean;
    updated_at: string | null;
}

export interface PatientChanges {
    docid?: string;
    // Leave out to keep the stored password
    password?: string;
}

interface PatientsResponse {
    patients: Patient[];
    // The patient the app works on, kept per user; null when none is
    selected_patient_id: number | null;
}

class ApiService {
    private baseUrl: string;
    private getCredentials: (() => Promise<any>) | null = null;

    constructor() {
        this.baseUrl = API_HOST;
    }

    /**
     * Set the credentials getter function from Auth0
     */
    setCredentialsGetter(getCredentials: () => Promise<any>) {
        this.getCredentials = getCredentials;
    }

    /**
     * Make an authenticated API request
     */
    private async makeRequest<T>(
        endpoint: string,
        options: RequestInit = {}
    ): Promise<ApiResponse<T>> {
        try {
            let authHeader = null;

            // Get Auth0 credentials if available
            if (this.getCredentials) {
                try {
                    const credentials = await this.getCredentials();
                    if (credentials?.accessToken) {
                        authHeader = `Bearer ${credentials.accessToken}`;
                    }
                } catch (error) {
                    console.log('No valid credentials available');
                }
            }

            const headers: Record<string, string> = {
                'Content-Type': 'application/json',
                ...(options.headers as Record<string, string> || {}),
            };

            if (authHeader) {
                headers['Authorization'] = authHeader;
            }

            const response = await fetch(`${this.baseUrl}${endpoint}`, {
                ...options,
                headers,
            });

            const data = await response.json();

            if (!response.ok) {
                return {
                    success: false,
                    error: data.error || `HTTP ${response.status}: ${response.statusText}`,
                };
            }

            return {
                success: true,
                data,
            };
        } catch (error) {
            console.error('API request error:', error);
            return {
                success: false,
                error: error instanceof Error ? error.message : 'Unknown error occurred',
            };
        }
    }

    /**
     * GET request
     */
    async get<T>(endpoint: string, params?: Record<string, string>): Promise<ApiResponse<T>> {
        let url = endpoint;
        if (params) {
            const searchParams = new URLSearchParams(params);
            url += `?${searchParams.toString()}`;
        }


        return this.makeRequest<T>(url, {
            method: 'GET',
        });
    }

    /**
     * POST request
     */
    async post<T>(endpoint: string, data?: any): Promise<ApiResponse<T>> {
        return this.makeRequest<T>(endpoint, {
            method: 'POST',
            body: data ? JSON.stringify(data) : undefined,
        });
    }

    /**
     * PATCH request
     */
    async patch<T>(endpoint: string, data?: any): Promise<ApiResponse<T>> {
        return this.makeRequest<T>(endpoint, {
            method: 'PATCH',
            body: data ? JSON.stringify(data) : undefined,
        });
    }

    /**
     * PUT request
     */
    async put<T>(endpoint: string, data?: any): Promise<ApiResponse<T>> {
        return this.makeRequest<T>(endpoint, {
            method: 'PUT',
            body: data ? JSON.stringify(data) : undefined,
        });
    }

    /**
     * DELETE request
     */
    async delete<T>(endpoint: string, data?: any): Promise<ApiResponse<T>> {
        return this.makeRequest<T>(endpoint, {
            method: 'DELETE',
            body: data ? JSON.stringify(data) : undefined,
        });
    }

    // API endpoints for the app

    /**
     * Get all doctors
     */
    async getDoctors(patient_id: number, pattern?: string) {
        const params: Record<string, string> = {
            patient_id: patient_id.toString()
        };
        if (pattern) {
            params.pattern = pattern;
        }
        return this.get<{ doctors: DoctorsResponse }>('/api/doctors/', params);
    }

    /**
     * Get appointment types for a doctor
     */
    async getAppointmentTypes(patient_id: number, id_especialidad: string, id_servicio: string, id_sucursal: string) {
        return this.get<AppointmentTypesResponse>('/api/appointment-types/', {
            patient_id: patient_id.toString(),
            id_especialidad,
            id_servicio,
            id_sucursal
        });
    }

    /**
     * Get find appointments
     */
    async getFindAppointments(patient_id?: number) {
        const params: Record<string, string> = {};
        if (patient_id) {
            params.patient_id = patient_id.toString();
        }
        return this.get<FindAppointmentsResponse>('/api/find-appointments/', Object.keys(params).length > 0 ? params : undefined);
    }

    /**
     * Create a new find appointment
     */
    async createFindAppointment(data: {
        id_servicio: number;
        id_sucursal: number;
        // Doctor fields are left out to search any doctor of the specialty
        id_recurso?: number;
        id_especialidad: number;
        id_tipo_recurso?: number;
        id_prestacion: number;
        id_tipo_prestacion: number;
        nombre_tipo_prestacion: string;
        patient_id: number;
        doctor_name?: string;
        servicio: string;
        sucursal: string;
        especialidad: string;
        desired_timeframe?: string;
    }) {
        return this.post<CreateFindAppointmentResponse>('/api/find-appointments/', data);
    }

    /**
     * Update find appointment status
     */
    async updateFindAppointmentStatus(appointmentId: number, active: boolean) {
        return this.updateFindAppointment(appointmentId, { active });
    }

    /**
     * Change a find appointment. Changing its appointment type drops the
     * appointments already found for the old one.
     */
    async updateFindAppointment(appointmentId: number, changes: FindAppointmentChanges) {
        return this.patch('/api/find-appointments/', {
            appointment_id: appointmentId,
            ...changes,
        });
    }

    /**
     * Delete a find appointment and the appointments it found. The backend
     * refuses it with "Has a booked appointment" while one is booked.
     */
    async deleteFindAppointment(appointmentId: number) {
        return this.delete('/api/find-appointments/', { appointment_id: appointmentId });
    }

    /**
     * Get best appointments
     */
    async getBestAppointments(patient_id?: number) {
        const params: Record<string, string> = {};
        if (patient_id) {
            params.patient_id = patient_id.toString();
        }
        return this.get('/api/best-appointments/', Object.keys(params).length > 0 ? params : undefined);
    }

    /**
     * Mark appointment as not interested
     */
    async markAppointmentNotInterested(appointmentId: number, notInterested: boolean = true) {
        return this.patch('/api/best-appointments/', {
            appointment_id: appointmentId,
            not_interested: notInterested,
        });
    }

    /**
     * Confirm an appointment
     */
    async confirmAppointment(appointmentId: number) {
        return this.post<ConfirmAppointmentResponse>('/api/appointment/', {
            appointment_id: appointmentId,
        });
    }

    /**
     * Cancel a confirmed appointment
     */
    async cancelAppointment(appointmentId: number) {
        return this.delete<ConfirmAppointmentResponse>('/api/appointment/', {
            appointment_id: appointmentId,
        });
    }

    /**
     * Get patients
     */
    async getPatients() {
        return this.get<PatientsResponse>('/api/patients/');
    }

    /**
     * Remember which patient the app works on, or none with null
     */
    async selectPatient(patientId: number | null) {
        return this.put<{ selected_patient_id: number | null }>('/api/patients/selected/', { patient_id: patientId });
    }

    /**
     * Create a new patient
     */
    async createPatient(data: {
        name: string;
        id_paciente?: string;
        docid: string;
        password: string;
    }) {
        return this.post('/api/patients/', data);
    }

    /**
     * Delete a patient
     */
    async deletePatient(patientId: number) {
        return this.delete('/api/patients/', { patient_id: patientId });
    }

    /**
     * Change a patient's Allende DNI or password (checked with Allende first)
     */
    async updatePatient(patientId: number, changes: PatientChanges) {
        return this.patch('/api/patients/', { patient_id: patientId, ...changes });
    }

    /**
     * The VAPID public key browsers subscribe with; null when web push is off
     */
    async getPushConfig() {
        return this.get<{ public_key: string | null }>('/api/push/config/');
    }

    /**
     * Save this browser's push subscription (PushSubscription.toJSON())
     */
    async savePushSubscription(subscription: PushSubscriptionJSON) {
        return this.post('/api/push/subscriptions/', subscription);
    }

    /**
     * Stop sending notifications to this browser
     */
    async deletePushSubscription(endpoint: string) {
        return this.delete('/api/push/subscriptions/', { endpoint });
    }

    /**
     * Send a test notification to every browser where notifications are on
     */
    async sendPushTest() {
        return this.post<{ sent: number }>('/api/push/test/');
    }
}

// Export a singleton instance
export const apiService = new ApiService();
export default apiService; 