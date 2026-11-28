from django.contrib import admin
from .models import PerfilUsuario, Ticket

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('user', 'rol', 'area', 'is_deleted')
    list_filter = ('rol', 'area', 'is_deleted')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'asunto', 'rut_cliente', 'area_destino', 'criticidad', 'estado', 'creado_por', 'fecha_creacion')
    list_filter = ('estado', 'criticidad', 'area_destino')
    search_fields = ('rut_cliente', 'asunto', 'nombre_cliente')
    readonly_fields = ('fecha_creacion', 'fecha_cierre')