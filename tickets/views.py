import csv
from django.http import HttpResponse
from django.db.models import Count, Q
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
from .forms import TicketCreacionForm, TicketCierreForm, TicketEstadoRapidoForm


@never_cache
@sensitive_post_parameters('password')
def login_view(request):
    if request.user.is_authenticated:
        return redirect('inicio')
        
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if hasattr(user, 'perfil') and user.perfil.is_deleted:
                messages.error(request, 'Su cuenta ha sido desactivada administrativamente.')
                return render(request, 'tickets/login.html', {'form': form})
                
            login(request, user)
            return redirect('inicio')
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
def inicio_view(request):
    perfil = getattr(request.user, 'perfil', None)

    if request.user.is_superuser or (perfil and perfil.rol in ['JEFE', 'JEFE_MESA']):
        tickets_qs = Ticket.objects.all()
    elif perfil and perfil.rol == 'EJECUTIVO_AREA':
        tickets_qs = Ticket.objects.filter(area_destino=perfil.area)
    else:
        tickets_qs = Ticket.objects.filter(creado_por=request.user)

    total = tickets_qs.count()
    pendientes = tickets_qs.filter(estado__in=['ABIERTO', 'A_RESOLUCION']).count()
    resueltos = tickets_qs.filter(estado='RESUELTO').count()

    return render(request, 'tickets/inicio.html', {
        'perfil': perfil,
        'total': total,
        'pendientes': pendientes,
        'resueltos': resueltos,
    })


@never_cache
@login_required
def dashboard_view(request):
    if request.user.is_superuser and not hasattr(request.user, 'perfil'):
        tickets = Ticket.objects.all().order_by('-fecha_creacion')
        return render(request, 'tickets/dashboard.html', {'tickets': tickets, 'perfil': None})

    perfil = request.user.perfil
    
    if perfil.rol in ['JEFE', 'JEFE_MESA']:
        tickets = Ticket.objects.all().order_by('-fecha_creacion')
    elif perfil.rol == 'EJECUTIVO_AREA':
        tickets = Ticket.objects.filter(area_destino=perfil.area).order_by('-fecha_creacion')
    else:
        tickets = Ticket.objects.filter(creado_por=request.user).order_by('-fecha_creacion')
        
    return render(request, 'tickets/dashboard.html', {'tickets': tickets, 'perfil': perfil})


@never_cache
@login_required
def crear_ticket_view(request):
    perfil = getattr(request.user, 'perfil', None)
    
    if not request.user.is_superuser and (not perfil or perfil.rol not in ['EJECUTIVO_MESA', 'JEFE', 'JEFE_MESA']):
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
    
    es_jefe = request.user.is_superuser or (perfil and perfil.rol in ['JEFE', 'JEFE_MESA'])
    es_dueno = ticket.creado_por == request.user
    es_su_area = perfil and ticket.area_destino == perfil.area and perfil.rol == 'EJECUTIVO_AREA'
    
    if not (es_jefe or es_dueno or es_su_area):
        raise PermissionDenied("Control de acceso: No tiene autorización para consultar este incidente.")
        
    puede_editar_estado = es_jefe or es_su_area
    puede_cerrar = es_su_area and ticket.estado in ['ABIERTO', 'A_RESOLUCION', 'EN_PROCESO']
    
    form_estado = TicketEstadoRapidoForm(instance=ticket) if puede_editar_estado else None
    form_cierre = TicketCierreForm() if puede_cerrar else None

    if request.method == 'POST':
        accion = request.POST.get('accion')

        # Cambio rápido de estado (Jefe de Mesa / Admin y Ejecutivo de Área asignada)
        if accion == 'cambiar_estado':
            if not puede_editar_estado:
                raise PermissionDenied("Su rol no tiene autorización para modificar el estado del incidente.")
            form_estado = TicketEstadoRapidoForm(request.POST, instance=ticket)
            if form_estado.is_valid():
                ticket_actualizado = form_estado.save(commit=False)
                if ticket_actualizado.estado == 'RESUELTO' and not ticket_actualizado.cerrado_por:
                    ticket_actualizado.cerrado_por = request.user
                    ticket_actualizado.fecha_cierre = timezone.now()
                ticket_actualizado.save()
                messages.success(request, f'Estado del tique #{ticket.id} actualizado a "{ticket.get_estado_display()}".')
                return redirect('detalle_ticket', ticket_id=ticket.id)

        # Cierre formal con observación técnica (Ejecutivo de Área)
        elif puede_cerrar:
            form_cierre = TicketCierreForm(request.POST)
            if form_cierre.is_valid():
                ticket.estado = form_cierre.cleaned_data['estado']
                ticket.observacion_cierre = form_cierre.cleaned_data['observacion_cierre']
                ticket.cerrado_por = request.user
                ticket.fecha_cierre = timezone.now()
                ticket.save()
                messages.success(request, f'Tique #{ticket.id} cerrado correctamente.')
                return redirect('dashboard')
            
    return render(request, 'tickets/detalle_ticket.html', {
        'ticket': ticket, 
        'form_cierre': form_cierre,
        'form_estado': form_estado,
        'puede_cerrar': puede_cerrar,
        'puede_editar_estado': puede_editar_estado,
    })


@never_cache
@login_required
def reportes_view(request):
    perfil = getattr(request.user, 'perfil', None)
    if not request.user.is_superuser and (not perfil or perfil.rol not in ['JEFE', 'JEFE_MESA']):
        raise PermissionDenied("Acceso restringido: vista reservada para supervisión directiva.")
        
    total_tickets = Ticket.objects.count()
    resueltos = Ticket.objects.filter(estado='RESUELTO').count()
    pendientes = Ticket.objects.filter(estado__in=['ABIERTO', 'A_RESOLUCION']).count()
    criticos = Ticket.objects.filter(criticidad__in=['CRITICA', 'ALTA']).count()

    area_labels = dict(Ticket._meta.get_field('area_destino').choices)
    raw_areas = Ticket.objects.values('area_destino').annotate(
        total=Count('id'),
        pendientes=Count('id', filter=Q(estado__in=['ABIERTO', 'A_RESOLUCION'])),
        resueltos=Count('id', filter=Q(estado='RESUELTO')),
        alta_crit=Count('id', filter=Q(criticidad__in=['ALTA', 'CRITICA'])),
    ).order_by('-total')

    por_area = [
        {
            'nombre': area_labels.get(item['area_destino'], item['area_destino']),
            'total': item['total'],
            'pendientes': item['pendientes'],
            'resueltos': item['resueltos'],
            'alta_crit': item['alta_crit'],
        }
        for item in raw_areas
    ]
    
    return render(request, 'tickets/reportes.html', {
        'total': total_tickets,
        'resueltos': resueltos,
        'pendientes': pendientes,
        'criticos': criticos,
        'por_area': por_area,
    })


@never_cache
@login_required
def auditoria_view(request):
    perfil = getattr(request.user, 'perfil', None)
    if not request.user.is_superuser and (not perfil or perfil.rol not in ['JEFE', 'JEFE_MESA']):
        raise PermissionDenied("Acceso restringido exclusivamente al rol Administrador / Jefe de Mesa.")

    logs_admin = LogEntry.objects.select_related('user', 'content_type').order_by('-action_time')[:50]
    tickets_traza = Ticket.objects.select_related('creado_por', 'cerrado_por').order_by('-fecha_creacion')[:50]

    return render(request, 'tickets/auditoria.html', {
        'logs_admin': logs_admin,
        'tickets_traza': tickets_traza,
    })


@never_cache
@login_required
def exportar_auditoria_csv(request):
    perfil = getattr(request.user, 'perfil', None)
    if not request.user.is_superuser and (not perfil or perfil.rol not in ['JEFE', 'JEFE_MESA']):
        raise PermissionDenied("Acceso restringido exclusivamente al rol Administrador / Jefe de Mesa.")

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="auditoria_consultenos_desk.csv"'
    response.write('\ufeff')

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Expediente', 'Fecha Creacion', 'Asunto', 'RUT Cliente', 'Area Destino', 'Criticidad', 'Estado', 'Creado Por', 'Cerrado Por', 'Fecha Cierre'])

    for t in Ticket.objects.select_related('creado_por', 'cerrado_por').order_by('-fecha_creacion'):
        writer.writerow([
            f'TCK-{t.id:04d}',
            t.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
            t.asunto,
            t.rut_cliente,
            t.get_area_destino_display(),
            t.get_criticidad_display(),
            t.get_estado_display(),
            t.creado_por.username if t.creado_por else 'Sistema',
            t.cerrado_por.username if t.cerrado_por else 'Pendiente',
            t.fecha_cierre.strftime('%d/%m/%Y %H:%M') if t.fecha_cierre else '-',
        ])

    return response