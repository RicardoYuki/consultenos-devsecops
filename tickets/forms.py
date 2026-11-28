import re
import bleach
from django import forms
from .models import Ticket, PerfilUsuario
from .validators import validar_rut_chileno

class TicketCreacionForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = [
            'rut_cliente', 'nombre_cliente', 'email_cliente', 
            'telefono_cliente', 'asunto', 'descripcion', 
            'criticidad', 'area_destino'
        ]
        widgets = {
            'rut_cliente': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12345678-5'}),
            'nombre_cliente': forms.TextInput(attrs={'class': 'form-control'}),
            'email_cliente': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefono_cliente': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '912345678'}),
            'asunto': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'criticidad': forms.Select(attrs={'class': 'form-select'}),
            'area_destino': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_rut_cliente(self):
        rut = self.cleaned_data.get('rut_cliente')
        validar_rut_chileno(rut)
        return rut.strip().upper()

    def clean_telefono_cliente(self):
        tel = self.cleaned_data.get('telefono_cliente', '').strip()
        if not re.match(r'^(?:\+56)?9\d{8}$', tel):
            raise forms.ValidationError('El teléfono debe tener formato chileno válido (ej. 912345678 o +56912345678).')
        return tel

    def clean_descripcion(self):
        desc = self.cleaned_data.get('descripcion')
        # Sanitización de salida contra scripts maliciosos (XSS)
        return bleach.clean(desc, tags=[], strip=True)


class TicketCierreForm(forms.Form):
    estado = forms.ChoiceField(
        choices=[('RESUELTO', 'Resuelto'), ('NO_APLICABLE', 'No aplicable')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    observacion_cierre = forms.CharField(
        min_length=15,
        max_length=1000,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Ingrese detalle técnico justificando el cierre (mínimo 15 caracteres)...'}),
        error_messages={'min_length': 'La justificación técnica debe contener al menos 15 caracteres explicativos.'}
    )

    def clean_observacion_cierre(self):
        obs = self.cleaned_data.get('observacion_cierre')
        return bleach.clean(obs, tags=[], strip=True)