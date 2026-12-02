# Análisis y planificación — versión de entrega

Actualización documental: 1 de diciembre de 2026. La planificación propuesta de cinco semanas se detalla en docs/TAREAS.md y en el Apéndice G del informe; las evidencias conservan sus fechas reales.

## Problema y objetivo

NovaServicios es una empresa ficticia cuyos departamentos Operaciones y Comercial mantienen archivos separados. El caso supone dificultades para consolidar avances y relacionar tareas con objetivos; no procede de entrevistas. El objetivo es centralizar planificación estratégica, responsabilidades, proyectos, recursos y mediciones.

## Alcance y requisitos

Una institución y tres roles implementados: administrador, responsable de área y colaborador. RF01 usuarios/roles; RF02 2FA; RF03 bitácora; RF04 áreas; RF05 planes/objetivos; RF06 indicadores/metas; RF07 proyectos; RF08 actividades; RF09 recursos; RF10 seguimiento; RF11 reportes/dashboard. La matriz completa y los criterios de aceptación están en el informe y los anexos.

Requisitos no funcionales: autorización en servidor, integridad de datos, instalación reproducible, respaldo, interfaz en español y mantenibilidad. No se fijó un compromiso de disponibilidad o carga para producción.

## Herramientas y decisiones

Python y Django integran modelos, formularios, sesiones y pruebas. SQLite simplifica la demostración. django-otp permite TOTP local sin cuentas externas; la selección se justifica frente a los proveedores recomendados en el enunciado. Chart.js está distribuido localmente. PlantUML genera casos de uso, clases y secuencias. VS Code se utilizó para una sesión interactiva de depuración documentada. Git conserva el historial local y el repositorio privado publicado en GitHub: jobbarboza688-create/novaservicios.

## Reglas del negocio

- El fin no puede ser anterior al inicio; proyectos dentro del plan y actividades dentro del proyecto.
- Los cambios de períodos deben respetar registros dependientes existentes.
- Avance entre 0 y 100, presupuesto no negativo y cantidad de recurso positiva.
- Una meta y una medición por indicador y fecha; una asignación por proyecto/recurso.
- Las referencias de negocio protegen eliminaciones.
- El colaborador solo cambia avance propio; los responsables operan dentro de su área.
- El avance de ejecución y el cumplimiento estratégico se calculan por separado.

## Fases y cierre

Análisis: caso y requisitos. Modelado: UML y esquema. Desarrollo: módulos e interfaz. Pruebas: 42 casos aprobados y recorrido en navegador. Depuración: regresiones y sesión VS Code. Documentación: informe, anexos, manual y presentación. El estudiante incorpora la portada y ensaya la defensa; no se atribuye trabajo a un grupo inexistente.
