from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('inicio/', views.inicio_view, name='inicio'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('tickets/crear/', views.crear_ticket_view, name='crear_ticket'),
    path('tickets/<int:ticket_id>/', views.detalle_ticket_view, name='detalle_ticket'),
    path('reportes/', views.reportes_view, name='reportes'),
    path('auditoria/', views.auditoria_view, name='auditoria'),
    path('auditoria/exportar/', views.exportar_auditoria_csv, name='exportar_auditoria_csv'),
]