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

## API de terceros: QuickChart

QuickChart está integrado mediante una llamada HTTPS POST del servidor a
`https://quickchart.io/chart`, utilizando `urllib` de la biblioteca estándar.
En Reportes, seleccionar los filtros y pulsar **Generar con QuickChart**.
El dashboard y el gráfico local de Reportes conservan Chart.js, sin solicitudes externas.
La integración sigue la documentación oficial: https://quickchart.io/documentation/usage/post-endpoint/.

Se reutilizan los datos calculados por `report_data` después de aplicar `scoped`:
solo se envían porcentajes y etiquetas genéricas («Proyecto 1», etc.). Los nombres,
usuarios, áreas, contraseñas y cookies no se transmiten. La correspondencia de
etiquetas se muestra localmente. La consulta queda en la bitácora como
`consultar_quickchart`, incluso si el proveedor falla. No se llama a la API con
filtros inválidos, sin proyectos o al exportar CSV.

El timeout de urllib es de 5 segundos por operación de red, sin reintentos. Se
controlan errores de conexión/HTTP, tipo de respuesta, tamaño máximo de 2 MiB y
estructura básica PNG. Si falla, se muestra un aviso y se conserva Chart.js.
Los proyectos sin actividades se identifican en la tabla y se representan con cero.

No se requieren dependencias nuevas ni clave de API para esta llamada al servicio
público. Se necesita salida HTTPS del servidor al proveedor. La imagen se incluye
como `data:image/png;base64`; el navegador no contacta QuickChart. No existe una
CSP configurada actualmente; si se agrega, debe permitir `img-src 'self' data:`
y los scripts locales. No es necesario abrir `connect-src` al proveedor.
Se mantienen autenticación, 2FA, permisos y `Cache-Control: no-store`.

Hay **8 pruebas nuevas** con `unittest.mock` (50 en total): éxito, timeout,
respuesta inválida, alcance del colaborador, filtros inválidos/sin datos,
exigencia de 2FA, consulta explícita y error de red/desactivación. Las pruebas no
requieren internet. Los subcasos no se cuentan como métodos adicionales.
Los registros históricos de 42 pruebas conservan sus resultados y fechas.

Desde la carpeta del proyecto:
```powershell
.\.venv\Scripts\python.exe manage.py test --verbosity 2
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

Para demostrar el respaldo de forma controlada, abrir una terminal de PowerShell:
```powershell
$env:NOVASERVICIOS_QUICKCHART_ENABLED = '0'
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8769 --noreload
```
Abrir http://127.0.0.1:8769/reportes/, autenticar con 2FA y pulsar el botón de
QuickChart. Capturar el aviso y el gráfico local; identificarlo como simulación
controlada, no como una caída real. Detener con Ctrl+C y restaurar:
```powershell
Remove-Item Env:NOVASERVICIOS_QUICKCHART_ENABLED
```
Dockerfile copia `gestion`, `templates` y `config`; no necesita cambios.
Compose conserva sus volúmenes y puertos. Jenkinsfile ejecuta `validar.py`, que
descubre el total de pruebas dinámicamente. Las imágenes existentes deben
reconstruirse para contener el nuevo código; Jenkins necesita actualizar su copia
`ci-source` desde el código confirmado. Esta revisión no modifica datos privados.
