import re
from django import forms
from django.core.exceptions import ValidationError
from django.utils.html import strip_tags
from .models import Ticket


def validar_rut_chileno(rut_raw):
    """Valida formato y dígito verificador mediante algoritmo Módulo 11."""
    rut_limpio = re.sub(r'[^0-9kK]', '', str(rut_raw)).upper()
    if len(rut_limpio) < 8 or len(rut_limpio) > 9:
        raise ValidationError("El RUT ingresado no tiene una longitud válida.")

    cuerpo = rut_limpio[:-1]
    dv_ingresado = rut_limpio[-1]

    if not cuerpo.isdigit():
        raise ValidationError("El cuerpo del RUT debe contener solo dígitos.")

    suma = 0
    multiplo = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplo
        multiplo = 2 if multiplo == 7 else multiplo + 1

    resto = 11 - (suma % 11)
    if resto == 11:
        dv_calculado = '0'
    elif resto == 10:
        dv_calculado = 'K'
    else:
        dv_calculado = str(resto)

    if dv_ingresado != dv_calculado:
        raise ValidationError("El RUT ingresado es inválido (dígito verificador no coincide).")

    return f"{cuerpo}-{dv_calculado}"


class TicketCreacionForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = [
            'rut_cliente',
            'nombre_cliente',
            'email_cliente',
            'telefono_cliente',
            'asunto',
            'descripcion',
            'area_destino',
            'criticidad',
        ]
        widgets = {
            'rut_cliente': forms.TextInput(attrs={'placeholder': 'Ej: 12345678-9'}),
            'nombre_cliente': forms.TextInput(attrs={'placeholder': 'Nombre completo del solicitante'}),
            'email_cliente': forms.EmailInput(attrs={'placeholder': 'usuario@dominio.cl'}),
            'telefono_cliente': forms.TextInput(attrs={'placeholder': '+56912345678'}),
            'asunto': forms.TextInput(attrs={'placeholder': 'Resumen breve del incidente'}),
            'descripcion': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Detalle técnico del problema reportado...'}),
        }

    def clean_rut_cliente(self):
        rut = self.cleaned_data.get('rut_cliente', '')
        return validar_rut_chileno(rut)

    def clean_telefono_cliente(self):
        tel = self.cleaned_data.get('telefono_cliente', '').strip()
        if not re.match(r'^\+569\d{8}$', tel):
            raise ValidationError("El teléfono debe tener el formato móvil chileno +569XXXXXXXX.")
        return tel

    def clean_nombre_cliente(self):
        return strip_tags(self.cleaned_data.get('nombre_cliente', '')).strip()

    def clean_asunto(self):
        return strip_tags(self.cleaned_data.get('asunto', '')).strip()

    def clean_descripcion(self):
        return strip_tags(self.cleaned_data.get('descripcion', '')).strip()


class TicketCierreForm(forms.Form):
    estado = forms.ChoiceField(
        choices=[('RESUELTO', 'Resuelto')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    observacion_cierre = forms.CharField(
        min_length=10,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Describa la solución técnica aplicada, pruebas realizadas y confirmación de cierre...'
        }),
        label="Observación de Resolución Técnica"
    )

    def clean_observacion_cierre(self):
        obs = strip_tags(self.cleaned_data.get('observacion_cierre', '')).strip()
        if len(obs) < 10:
            raise ValidationError("La observación técnica debe tener al menos 10 caracteres válidos.")
        return obs


class TicketEstadoRapidoForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['estado']
        widgets = {
            'estado': forms.Select(attrs={'class': 'form-select'})
        }