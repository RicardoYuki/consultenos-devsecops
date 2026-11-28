from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.exceptions import ValidationError
from .models import PerfilUsuario, Ticket
from .validators import validar_rut_chileno

class SeguridadConsultenosTest(TestCase):
    def setUp(self):
        # Crear usuarios de prueba con distintos roles y áreas
        self.user_mesa = User.objects.create_user(username='mabel', password='PasswordSegura123!')
        PerfilUsuario.objects.create(user=self.user_mesa, rol='EJECUTIVO_MESA', area='MESA_ENTRADA')

        self.user_redes = User.objects.create_user(username='camilo', password='PasswordSegura123!')
        PerfilUsuario.objects.create(user=self.user_redes, rol='EJECUTIVO_AREA', area='SOPORTE_REDES')

        self.user_facturacion = User.objects.create_user(username='andrea', password='PasswordSegura123!')
        PerfilUsuario.objects.create(user=self.user_facturacion, rol='EJECUTIVO_AREA', area='FACTURACION')

        # Crear un tique asignado a SOPORTE_REDES
        self.ticket_redes = Ticket.objects.create(
            rut_cliente='12345678-5',
            nombre_cliente='Empresa Test SpA',
            email_cliente='contacto@test.cl',
            telefono_cliente='912345678',
            asunto='Falla de enlace VPN',
            descripcion='Sin conexión desde sucursal Temuco',
            criticidad='ALTA',
            area_destino='SOPORTE_REDES',
            creado_por=self.user_mesa
        )
        self.client = Client()

    def test_validacion_rut_modulo_11(self):
        """Prueba que el validador acepte RUT válido y rechace dígito verificador falso."""
        # Caso válido (no debe lanzar excepción)
        validar_rut_chileno('12345678-5')
        
        # Caso inválido (debe lanzar ValidationError)
        with self.assertRaises(ValidationError):
            validar_rut_chileno('12345678-9')

    def test_proteccion_idor_area_ajena(self):
        """Prueba que un ejecutivo de Facturación reciba HTTP 403 al intentar ver/cerrar un tique de Redes."""
        self.client.login(username='andrea', password='PasswordSegura123!')
        response = self.client.get(reverse('detalle_ticket', args=[self.ticket_redes.id]))
        self.assertEqual(response.status_code, 403)

    def test_acceso_autorizado_area_correspondiente(self):
        """Prueba que el ejecutivo de Redes sí pueda acceder al tique de su área."""
        self.client.login(username='camilo', password='PasswordSegura123!')
        response = self.client.get(reverse('detalle_ticket', args=[self.ticket_redes.id]))
        self.assertEqual(response.status_code, 200)

    def test_restriccion_reportes_jefe_mesa(self):
        """Prueba que un ejecutivo regular no pueda acceder a métricas de jefatura."""
        self.client.login(username='mabel', password='PasswordSegura123!')
        response = self.client.get(reverse('reportes'))
        self.assertEqual(response.status_code, 403)