import re
from django.core.exceptions import ValidationError

def validar_rut_chileno(valor):
    """
    Valida formato y dígito verificador mediante algoritmo Módulo 11 chileno.
    """
    rut_limpio = valor.replace(".", "").replace("-", "").strip().upper()
    
    if not re.match(r'^\d{7,8}[0-9K]$', rut_limpio):
        raise ValidationError('El formato del RUT no es válido. Ejemplo: 12345678-5.')
        
    cuerpo = rut_limpio[:-1]
    dv = rut_limpio[-1]
    
    # Algoritmo Módulo 11
    suma = 0
    multiplicador = 2
    for c in reversed(cuerpo):
        suma += int(c) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
        
    resto = suma % 11
    dv_esperado = 11 - resto
    
    if dv_esperado == 11:
        dv_calculado = '0'
    elif dv_esperado == 10:
        dv_calculado = 'K'
    else:
        dv_calculado = str(dv_esperado)
        
    if dv != dv_calculado:
        raise ValidationError('El dígito verificador del RUT es incorrecto.')