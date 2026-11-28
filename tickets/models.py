from django.db import models
from django.contrib.auth.models import User

class PerfilUsuario(models.Model):
    ROLES = (
        ('EJECUTIVO_MESA', 'Ejecutivo de Mesa de Ayuda'),
        ('EJECUTIVO_AREA', 'Ejecutivo de Área Específica'),
        ('JEFE_MESA', 'Jefe de Mesa'),
    )
    
    AREAS = (
        ('MESA_ENTRADA', 'Mesa de Entrada'),
        ('SOPORTE_REDES', 'Soporte de Redes y Sistemas'),
        ('FACTURACION', 'Facturación y Cobranzas'),
        ('DESARROLLO', 'Mantenimiento de Software'),
    )
    
    user = models.OneToOneField(User, on_delete=models.PROTECT, related_name='perfil')
    rol = models.CharField(max_length=20, choices=ROLES, default='EJECUTIVO_MESA')
    area = models.CharField(max_length=20, choices=AREAS, default='MESA_ENTRADA')
    is_deleted = models.BooleanField(default=False)  # Borrado lógico (Soft Delete)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.get_rol_display()} - {self.get_area_display()})"


class Ticket(models.Model):
    ESTADOS = (
        ('ABIERTO', 'Abierto'),
        ('A_RESOLUCION', 'A resolución'),
        ('RESUELTO', 'Resuelto'),
        ('NO_APLICABLE', 'No aplicable'),
    )
    
    CRITICIDADES = (
        ('BAJA', 'Baja'),
        ('MEDIA', 'Media'),
        ('ALTA', 'Alta'),
        ('CRITICA', 'Crítica'),
    )

    # Datos del cliente
    rut_cliente = models.CharField(max_length=12)
    nombre_cliente = models.CharField(max_length=150)
    email_cliente = models.EmailField(max_length=100)
    telefono_cliente = models.CharField(max_length=15)
    
    # Parámetros del tique
    asunto = models.CharField(max_length=150)
    descripcion = models.TextField(max_length=1000)
    criticidad = models.CharField(max_length=10, choices=CRITICIDADES, default='MEDIA')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='A_RESOLUCION')
    
    # Control de área y cadena de custodia
    area_destino = models.CharField(max_length=20, choices=PerfilUsuario.AREAS)
    creado_por = models.ForeignKey(User, on_delete=models.PROTECT, related_name='tickets_creados')
    cerrado_por = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='tickets_cerrados')
    
    observacion_cierre = models.TextField(max_length=1000, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Ticket #{self.id} - {self.asunto} [{self.get_estado_display()}]"