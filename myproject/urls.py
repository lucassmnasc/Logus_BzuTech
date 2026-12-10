"""URL configuration for myproject project."""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from meu_app import views


def tela(nome):
    return TemplateView.as_view(template_name=f"meu_app/{nome}.html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", tela("home"), name="home"),
    path("login/", views.login_page, name="login"),
    path(
        "esqueci-senha/",
        auth_views.PasswordResetView.as_view(
            template_name="meu_app/esqueci_senha.html",
            email_template_name="meu_app/emails/redefinir_senha_email.txt",
            subject_template_name="meu_app/emails/redefinir_senha_assunto.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "esqueci-senha/enviado/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="meu_app/esqueci_senha_enviado.html",
        ),
        name="password_reset_done",
    ),
    path(
        "redefinir-senha/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="meu_app/redefinir_senha.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "redefinir-senha/concluido/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="meu_app/redefinir_senha_concluido.html",
        ),
        name="password_reset_complete",
    ),
    path("conta/", views.criar_conta_page, name="conta"),
    path("perfil/", views.perfil_page, name="perfil"),
    path("sair/", views.logout_page, name="logout"),
    path("questionario/", views.questionario_page, name="questionario"),
    path("configurar/", views.configurar_page, name="configurar"),
    path("relatorio/pdf/", views.relatorio_pdf, name="relatorio_pdf"),
    path("resultado/<int:pk>/", views.resultado_page, name="resultado"),
    path("resultado/<int:pk>/pdf/", views.relatorio_simulacao_pdf, name="relatorio_simulacao_pdf"),
    # APIs da "Bizu" AI e do Simulador
    path("api/simular/", views.api_simular, name="api_simular"),
    path("api/chat/", views.api_chat, name="api_chat"),
    path("api/questionario/", views.api_questionario, name="api_questionario"),
    path("api/simulacao/<int:pk>/executar/", views.api_executar_simulacao, name="api_executar_simulacao"),
    path("api/dispositivos/", views.api_dispositivos, name="api_dispositivos"),
]
