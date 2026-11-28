# Consúltenos | Desk — Plataforma Segura de Gestión de Incidentes

Sistema web de mesa de ayuda y derivación operacional desarrollado en **Django**, diseñado bajo principios **DevSecOps** y alineado con la normativa chilena de protección de datos personales (**Ley 19.628**) y delitos informáticos (**Ley 21.459**).

---

## Arquitectura de Roles y Control de Acceso (RBAC)

El sistema implementa segregación estricta de funciones y principio de menor privilegio:

| Rol | Usuario Demo | Permisos y Visibilidad |
| :--- | :--- | :--- |
| **Jefe de Mesa** | `Ricardo` | Visibilidad global de incidentes, acceso a **Métricas SLA**, **Bitácora de Auditoría**, exportación CSV y captura de tiques. |
| **Ejecutivo de Mesa** | `Mabel` | Captura de incidentes con validación de RUT Módulo 11, derivación a áreas técnicas y consulta exclusiva de sus propios casos creados. |
| **Ejecutivo de Área** | `Camilo` | Acceso exclusivo a la cola de su departamento técnico asignado y autorización única para emitir observaciones de cierre y resolver expedientes. |

---

## Controles de Seguridad Implementados

* **Prevención BOLA / IDOR:** Validación de propiedad y jurisdicción a nivel de vista (`detalle_ticket_view`) con respuesta controlada `403 Forbidden` personalizada (`templates/403.html`).
* **Validación de Integridad de Entrada:** Verificación algorítmica de RUT chileno (Módulo 11), sanitización anti-XSS en campos de texto libre y validación de formato telefónico y correo electrónico.
* **Protección de Sesión y Transporte:** Cabeceras `HttpOnly`, expiración al cerrar navegador, `@never_cache` en vistas autenticadas y soporte `CSRF_TRUSTED_ORIGINS` para entornos locales y GitHub Codespaces.
* **Auditoría y Trazabilidad:** Registro histórico de creación, derivación, cierre técnico y eventos administrativos mediante `LogEntry`, con exportación directa a CSV UTF-8.

---

## Instalación y Ejecución Local

1. Clonar el repositorio e ingresar al directorio:
   ```bash
   git clone [https://github.com/Rikunini/consultenos_project.git](https://github.com/Rikunini/consultenos_project.git)
   cd consultenos_project