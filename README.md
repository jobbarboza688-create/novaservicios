# NovaServicios — Planificación estratégica

Proyecto académico individual en Python y Django para una empresa ficticia. Versión local de entrega: 25 de noviembre de 2026. Desarrollo con asistencia de IA.

## Repositorio y documento final

Repositorio privado: https://github.com/jobbarboza688-create/novaservicios

El informe unificado actualizado según las indicaciones del profesor y la guía APA 7 está en `entregables/NovaServicios_Informe_final_APA7.docx`. Incluye los tres módulos principales seleccionados, los 42 casos automatizados, diagramas, evidencias y manuales.

Para compartir el proyecto con el profesor, concede acceso a su cuenta de GitHub. La copia publicada no incluye contraseñas, bases de datos ni claves de la instalación local.

## Abrir la copia preparada del Escritorio

1. Ejecuta **INICIAR.cmd** y deja abierta su ventana.
2. Abre http://127.0.0.1:8765/ si el navegador no se abre automáticamente.
3. Consulta usuarios y contraseñas en `entregables/Accesos_privados_NovaServicios.docx`.
4. En el primer ingreso escanea el QR con tu autenticador TOTP, confirma el código y guarda los códigos de recuperación.
5. Para cerrar el servidor, presiona Ctrl+C en su ventana.

El Word de accesos es privado y está excluido de Git y del paquete académico. No contiene secretos TOTP. Las cuentas son admin, responsable, colaborador y comercial. Las contraseñas se generaron aleatoriamente.

## Instalación desde el repositorio limpio

Requiere Python compatible con Django 5.2; verificado con Python 3.14.6 en Windows. Ejecuta **INSTALAR.cmd**. Para una base nueva sin usuarios:

```powershell
.\.venv\Scripts\python.exe manage.py demo
```

Este comando crea datos ficticios y contraseñas nuevas en `privado/credenciales.json`. No sobrescribe usuarios existentes. Esas contraseñas son distintas de las del Word de la copia preparada. Para una instalación vacía sin ejemplos se puede usar `manage.py createsuperuser` en su lugar. Añade las cuentas ordinarias desde Usuarios y roles.

## Funciones implementadas

- Usuarios, tres roles y autorización por área/asignación en el servidor.
- Contraseña + TOTP, bloqueo temporal y recuperación de un solo uso.
- Áreas, planes, objetivos, indicadores, metas y mediciones.
- Proyectos, actividades, recursos y asignaciones.
- Bitácora, dashboard con Chart.js local y reportes CSV filtrados.
- Validaciones de fechas, porcentajes, cantidades, duplicados y relaciones protegidas.

Administrador: toda la empresa. Responsable: su área. Colaborador: consulta su contexto y actualiza únicamente el avance de sus actividades. El administrador técnico de Django está reservado a superusuarios y también exige 2FA.

## Verificación y mantenimiento

## Docker y Jenkins

Con Docker Desktop abierto, ejecuta **DOCKER_INICIAR.cmd** y abre http://127.0.0.1:8766/.
La primera preparación copia la base local a `docker-data`; desde entonces las dos bases son independientes.
Para probar dentro del contenedor: `docker compose exec web python manage.py test --verbosity 2`.

Ejecuta **JENKINS_INICIAR.cmd** y abre http://127.0.0.1:8081/.
Usa la cuenta `admin_ci` y la contraseña de `entregables/Accesos_Jenkins_privados.docx`.
Abre el trabajo **NovaServicios**, pulsa **Build Now** y revisa **Console Output** y los archivos archivados.
Jenkins ejecuta configuración, migraciones y 42 pruebas. Su primera ejecución terminó en SUCCESS.
La guía `entregables/Guia_pruebas_Docker_Jenkins.docx` explica los pasos y la arquitectura.

Jenkins utiliza una exportación del código confirmado en Git; vuelve a ejecutar su iniciador después de cada commit.
La definición del trabajo se inicializa una vez desde Jenkinsfile; si cambias el pipeline, actualízala también en Configure.
Las imágenes utilizan etiquetas oficiales y requieren Internet en la primera construcción.
Para detener sin borrar datos: `docker compose --profile ci stop`.

## Pruebas locales y mantenimiento

Ejecuta **PRUEBAS.cmd** para comprobar el sistema. Para regenerar los registros:

```powershell
.\.venv\Scripts\python.exe validar.py
```

La evidencia de entrega registra **42 pruebas aprobadas**, configuración válida y migraciones al día. Incluye pruebas unitarias, de integración y un flujo completo por formularios; las capturas documentan también un recorrido funcional manual en navegador. La suite utiliza una base temporal.

Ejecuta **RESPALDAR.cmd** para obtener una copia consistente en `backups/`. Para restaurar, detén el servidor, conserva el archivo actual y reemplaza `db.sqlite3` por la copia elegida. Conserva también `.local-secret`. No publiques bases, respaldos, contraseñas ni claves locales.

Para recuperar un autenticador perdido, después de verificar al titular:

```powershell
.\.venv\Scripts\python.exe manage.py restablecer_2fa NOMBRE --confirmar
```

En VS Code, selecciona `.venv` y **Verificar validación con depurador**. F5 detiene el programa antes de validar 125 %; otro F5 muestra el rechazo y confirma que el dato persistido no cambió.

## Entregables y organización

- `entregables/Informe_NovaServicios_sin_portada.docx`: estructura académica solicitada; el estudiante agrega portada.
- `entregables/Anexos_tecnicos_NovaServicios.docx`: trazabilidad, casos de prueba, diccionario y evidencias.
- `entregables/Manual_NovaServicios.docx`: instalación, uso, mantenimiento y defensa.
- `docs/uml/`: diagramas editables PlantUML e imágenes.
- `docs/evidencias/`: resultados reales y capturas.
- `docs/TAREAS.md`: organización y pendientes del estudiante.
- Presentación editable: entregada en el chat; se puede exportar a PowerPoint desde su visor.

El repositorio está publicado de forma privada en https://github.com/jobbarboza688-create/novaservicios. Para revisarlo, el profesor necesita acceso autorizado. El informe APA 7 incorpora 29 capturas actuales del 30/11 y 01/12/2026 en el Apéndice F.

## Límites

Demostración local con SQLite y servidor de desarrollo; no desplegada para producción. La fórmula del indicador es descriptiva y la medición se ingresa manualmente. El avance es el promedio simple actual de actividades, no una reconstrucción histórica. Los recursos se asignan sin inventario. La bitácora no es inmutable ante acceso directo a la base. No se realizaron pruebas de carga ni evaluación de accesibilidad con usuarios.

Auth0, Okta y Firebase son recomendaciones del enunciado; se justificó django-otp para una demostración sin cuentas externas. Chart.js está integrado y conserva su licencia MIT.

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
