from django.urls import path

from . import views

app_name = "sanatorio_allende"

urlpatterns = [
    path("api/push/config/", views.PushConfigView.as_view(), name="api_push_config"),
    path(
        "api/push/subscriptions/",
        views.PushSubscriptionView.as_view(),
        name="api_push_subscriptions",
    ),
    path("api/push/test/", views.PushTestView.as_view(), name="api_push_test"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("auth/callback/", views.AuthCallbackView.as_view(), name="auth_callback"),
    path("api/doctors/", views.DoctorListView.as_view(), name="api_doctors"),
    path(
        "api/appointment-types/",
        views.AppointmentTypeListView.as_view(),
        name="api_appointment_types",
    ),
    path(
        "api/patients/",
        views.PatientListView.as_view(),
        name="api_patients",
    ),
    path(
        "api/patients/selected/",
        views.SelectedPatientView.as_view(),
        name="api_selected_patient",
    ),
    path(
        "api/patients/ntfy-test/",
        views.PatientNtfyTestView.as_view(),
        name="api_patient_ntfy_test",
    ),
    path(
        "api/find-appointments/",
        views.FindAppointmentView.as_view(),
        name="api_find_appointments",
    ),
    path(
        "api/best-appointments/",
        views.BestAppointmentListView.as_view(),
        name="api_best_appointments",
    ),
    path(
        "api/appointment/",
        views.AppointmentView.as_view(),
        name="api_appointment",
    ),
    path(
        "api/appointment/book/<str:token>/",
        views.BookFromNotificationView.as_view(),
        name="api_book_from_notification",
    ),
]
