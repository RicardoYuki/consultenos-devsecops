from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.admin.models import LogEntry
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.cache import never_cache
from django.contrib import messages
from .models import Ticket, PerfilUsuario
from .forms import TicketCreacionForm, TicketCierreForm


@never_cache
@sensitive_post_parameters('password')
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            # Bloqueo si el usuario tiene borrado lógico activo
            if hasattr(user, 'perfil') and user.perfil.is_deleted:
                messages.error(request, 'Su cuenta ha sido desactivada administrativamente.')
                return render(request, 'tickets/login.html', {'form': form})
                
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Credenciales inválidas.')
    else:
        form = AuthenticationForm()
        
    return render(request, 'tickets/login.html', {'form': form})


@never_cache
@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


@never_cache
@login_required
def dashboard_view(request):
    if request.user.is_superuser and not hasattr(request.user, 'perfil'):
        tickets = Ticket.objects.all().order_by('-fecha_creacion')
        return render(request, 'tickets/dashboard.html', {'tickets': tickets, 'perfil': None})

    perfil = request.user.perfil
    
    # Segregación de visibilidad de tiques según rol y área
    if perfil.rol == 'JEFE_MESA':
        tickets = Ticket.objects.all().order_by('-fecha_creacion')
    elif perfil.rol == 'EJECUTIVO_AREA':
        tickets = Ticket.objects.filter(area_destino=perfil.area).order_by('-fecha_creacion')
    else:  # EJECUTIVO_MESA
        tickets = Ticket.objects.filter(creado_por=request.user).order_by('-fecha_creacion')
        
    return render(request, 'tickets/dashboard.html', {'tickets': tickets, 'perfil': perfil})


@never_cache
@login_required
def crear_ticket_view(request):
    perfil = getattr(request.user, 'perfil', None)
    
    # Restricción: solo ejecutivos de mesa, jefe de mesa o superusuario pueden crear tiques
    if not request.user.is_superuser and (not perfil or perfil.rol not in ['EJECUTIVO_MESA', 'JEFE_MESA']):
        raise PermissionDenied("Su rol no posee autorización para capturar nuevos incidentes.")
        
    if request.method == 'POST':
        form = TicketCreacionForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.creado_por = request.user
            ticket.estado = 'A_RESOLUCION'
            ticket.save()
            messages.success(request, f'Tique #{ticket.id} creado y derivado con éxito.')
            return redirect('dashboard')
    else:
        form = TicketCreacionForm()
        
    return render(request, 'tickets/crear_ticket.html', {'form': form})


@never_cache
@login_required
def detalle_ticket_view(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    perfil = getattr(request.user, 'perfil', None)
    
    # Mitigación BOLA/IDOR: Verificar que el usuario tenga relación legítima con el tique
    es_jefe = request.user.is_superuser or (perfil and perfil.rol == 'JEFE_MESA')
    es_dueno = ticket.creado_por == request.user
    es_su_area = perfil and ticket.area_destino == perfil.area and perfil.rol == 'EJECUTIVO_AREA'
    
    if not (es_jefe or es_dueno or es_su_area):
        raise PermissionDenied("Control de acceso: No tiene autorización para consultar este incidente.")
        
    form_cierre = None
    puede_cerrar = es_su_area and ticket.estado in ['ABIERTO', 'A_RESOLUCION']

    if puede_cerrar:
        if request.method == 'POST':
            form_cierre = TicketCierreForm(request.POST)
            if form_cierre.is_valid():
                ticket.estado = form_cierre.cleaned_data['estado']
                ticket.observacion_cierre = form_cierre.cleaned_data['observacion_cierre']
                ticket.cerrado_por = request.user
                ticket.fecha_cierre = timezone.now()
                ticket.save()
                messages.success(request, f'Tique #{ticket.id} cerrado correctamente.')
                return redirect('dashboard')
        else:
            form_cierre = TicketCierreForm()
            
    return render(request, 'tickets/detalle_ticket.html', {
        'ticket': ticket, 
        'form_cierre': form_cierre,
        'puede_cerrar': puede_cerrar
    })


@never_cache
@login_required
def reportes_view(request):
    perfil = getattr(request.user, 'perfil', None)
    # Restricción exclusiva para Jefe de Mesa o Administrador
    if not request.user.is_superuser and (not perfil or perfil.rol != 'JEFE_MESA'):
        raise PermissionDenied("Acceso restringido: vista reservada para supervisión directiva.")
        
    total_tickets = Ticket.objects.count()
    resueltos = Ticket.objects.filter(estado='RESUELTO').count()
    pendientes = Ticket.objects.filter(estado='A_RESOLUCION').count()
    
    return render(request, 'tickets/reportes.html', {
        'total': total_tickets,
        'resueltos': resueltos,
        'pendientes': pendientes,
    })


@never_cache
@login_required
def auditoria_view(request):
    perfil = getattr(request.user, 'perfil', None)
    # Control estricto RBAC: Solo Administrador o Jefe de Mesa pueden ver la auditoría
    if not request.user.is_superuser and (not perfil or perfil.rol not in ['JEFE', 'JEFE_MESA']):
        raise PermissionDenied("Acceso restringido exclusivamente al rol Administrador / Jefe de Mesa.")

    logs_admin = LogEntry.objects.select_related('user', 'content_type').order_by('-action_time')[:50]
    tickets_traza = Ticket.objects.select_related('creado_por', 'cerrado_por').order_by('-fecha_creacion')[:50]

    return render(request, 'tickets/auditoria.html', {
        'logs_admin': logs_admin,
        'tickets_traza': tickets_traza,
    })