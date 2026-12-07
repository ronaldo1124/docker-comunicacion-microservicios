# Guía de solución de problemas

Problemas reales que tuvo el equipo al montar el proyecto `docker-comunicacion-microservicios` y sus pipelines de integración continua (Jenkins, CircleCI y GitHub Actions). Cada problema incluye síntoma, causa, solución, prevención y evidencia.

## Tabla resumen

| # | Problema | Herramienta | Solución aplicada |
|---|---|---|---|
| 1 | Fallo al instalar los plugins sugeridos de Jenkins | Jenkins | Instalar con `jenkins-plugin-cli` usando el mirror de OSU OSL |
| 2 | El comando `docker` no se reconocía | Docker Desktop | Iniciar Docker Desktop y abrir una terminal nueva |
| 3 | Docker Desktop no arrancaba tras reiniciar el equipo | Docker Desktop | Cerrar procesos de Docker y renombrar `docker-secrets-engine` |
| 4 | El build #1 de Jenkins falló a los 3 segundos | Jenkins (Jenkinsfile) | Validar el JSON con `jq` (commit 6a74f91) |
| 5 | La etapa Test usaba `curl` y la imagen no lo traía | Docker (imagen de la app) | Instalar `curl` en `app/Dockerfile` y agregar `HEALTHCHECK` |
| 6 | Poll SCM no lanzó ningún build después del push | Jenkins | Lanzar el build #2 manualmente |
| 7 | Contraseña de respaldo escrita en el código | Jenkins y GitHub Actions | Exigir la credencial `DB_PASSWORD`; secreto o contraseña aleatoria en la nube |
| 8 | Commits no vinculados a la cuenta de GitHub | Git / GitHub | Configurar el correo de la cuenta y registrar el correo viejo |
| 9 | No se podían ver los logs de GitHub Actions | GitHub Actions | Iniciar sesión en GitHub |

---

## 1. Fallo al instalar los plugins sugeridos de Jenkins

- **Síntoma:** el asistente inicial de Jenkins mostró "Installation Failures" al instalar los plugins sugeridos. La descarga terminaba con `Connect timed out` y otros plugins fallaban en cadena.
- **Causa:** el centro de actualizaciones asignó el mirror `mirror.xmission.com`, que no respondía (`Connect timed out`). Los demás plugins fallaron en cadena por dependencias.
- **Solución:** instalar los mismos plugins con `jenkins-plugin-cli` usando el mirror de OSU OSL (`JENKINS_UC_DOWNLOAD=https://ftp-chi.osuosl.org/pub/jenkins`) y reiniciar el contenedor. Cargaron 92 plugins sin errores.
- **Prevención:** si un mirror no responde, cambiarlo con `JENKINS_UC_DOWNLOAD` en lugar de reintentar el asistente. Mantener la lista de plugins escrita para poder reinstalarla con `jenkins-plugin-cli`.
- **Evidencia:** captura de "Installation Failures" en el informe.

## 2. El comando `docker` no se reconocía después de instalar Docker Desktop

- **Síntoma:** después de instalar Docker Desktop, la terminal no reconocía el comando `docker`.
- **Causa:** la terminal se abrió antes de la instalación (tenía el PATH viejo) y Docker Desktop no estaba iniciado.
- **Solución:** iniciar Docker Desktop, esperar el estado "Engine running" y abrir una terminal nueva.
- **Prevención:** abrir una terminal nueva después de instalar herramientas que cambian el PATH. Antes de trabajar, confirmar que Docker Desktop muestra "Engine running".
- **Evidencia:** no indicada.

## 3. Docker Desktop no arrancaba tras reiniciar el equipo

- **Síntoma:** al reiniciar el equipo, Docker Desktop no arrancaba y mostraba "initializing Secrets Engine ... El sistema no tiene acceso al archivo".
- **Causa:** quedó bloqueado un socket viejo `engine.sock` en `%LOCALAPPDATA%\docker-secrets-engine`.
- **Solución:** cerrar los procesos de Docker y renombrar esa carpeta. No se usó "Reset to factory defaults" porque borra los volúmenes, incluido el de Jenkins.
- **Prevención:** ante un error de arranque, revisar primero archivos bloqueados como `engine.sock` antes de restablecer Docker Desktop. Respaldar el volumen de Jenkins para no perder su configuración.
- **Evidencia:** no indicada.

## 4. El build #1 de Jenkins falló a los 3 segundos sin ejecutar etapas

- **Síntoma:** el build #1 terminó en rojo a los 3 segundos y no ejecutó ninguna etapa.
- **Causa:** error de compilación de Groovy (`Expected a symbol @ line 140`). El comando `python -c "json.loads('''$HEALTH''')"` estaba dentro de un bloque `sh '''...'''` y sus comillas triples cerraban el string antes de tiempo.
- **Solución:** validar el JSON con `jq` (commit 6a74f91).
- **Prevención:** evitar comillas triples dentro de bloques `sh '''...'''` del Jenkinsfile. Usar herramientas de línea de comandos como `jq` o llevar la lógica a un script. Revisar el Jenkinsfile con el validador de pipelines declarativos de Jenkins antes del push.
- **Evidencia:** build #1 en rojo y build #2 en verde.

## 5. La etapa Test usaba `curl` y la imagen no lo traía

- **Síntoma:** la etapa Test ejecutaba `curl` dentro del contenedor de la app, pero la imagen no tenía ese comando.
- **Causa:** la imagen base `python:3.11-slim` no incluye `curl`.
- **Solución:** instalar `curl` en `app/Dockerfile` y agregar `HEALTHCHECK`.
- **Prevención:** revisar qué herramientas trae la imagen base antes de usarlas en el pipeline. Declarar en el Dockerfile todo lo que necesitan las pruebas.
- **Evidencia:** no indicada.

## 6. Poll SCM no lanzó ningún build después del push de la corrección

- **Síntoma:** después del push de la corrección no se lanzó ningún build. El log de Poll SCM decía "No changes" (0 ms).
- **Causa:** Jenkins solo consulta los repositorios que el último build descargó con `checkout scm`, y el build #1 falló antes de esa etapa.
- **Solución:** lanzar el build #2 manualmente. Desde ahí el disparo automático funcionó: el build #3 aparece como "Started by an SCM change".
- **Prevención:** después de crear el job, o si el último build falló antes del checkout, lanzar un build manual para que Jenkins registre el repositorio. Revisar el log de Poll SCM después del primer push.
- **Evidencia:** log de Poll SCM con "No changes" y build #3 con "Started by an SCM change".

## 7. Contraseña de respaldo escrita en el código

- **Síntoma:** el Jenkinsfile y el workflow de GitHub Actions tenían escrita la contraseña de respaldo `ci_testing_pass_2026`. El profesor lo observó.
- **Causa:** los pipelines usaban un valor fijo en el código cuando no había credencial configurada.
- **Solución:** Jenkins falla si falta la credencial `DB_PASSWORD`. En la nube se usa el secreto o una contraseña aleatoria por ejecución.
- **Prevención:** no escribir contraseñas en el repositorio, tampoco como valor por defecto. Guardarlas en Jenkins Credentials o GitHub Secrets y hacer que el pipeline falle si falta el secreto.
- **Evidencia:** observación del profesor.

## 8. Los commits no aparecían vinculados a la cuenta de GitHub de Ronaldo

- **Síntoma:** los commits anteriores no aparecían vinculados a la cuenta de GitHub de Ronaldo.
- **Causa:** se hicieron con un correo que no estaba registrado en su cuenta.
- **Solución:** configurar `git config user.email` con el correo de la cuenta y agregar el correo viejo en GitHub → Settings → Emails.
- **Prevención:** revisar `git config user.name` y `git config user.email` antes del primer commit en cada equipo.
- **Evidencia:** no indicada.

## 9. No se podían ver los logs de GitHub Actions

- **Síntoma:** al abrir una ejecución de GitHub Actions aparecía "Sign in to view logs".
- **Causa:** el navegador no tenía sesión iniciada en GitHub.
- **Solución:** iniciar sesión en GitHub.
- **Prevención:** iniciar sesión en GitHub antes de revisar las ejecuciones de Actions.
- **Evidencia:** no indicada.

---

## Buenas prácticas para prevenir estos problemas

1. **Identidad de git:** configurar nombre y correo de la cuenta de GitHub en cada equipo y verificarlos antes del primer commit (problema 8).
2. **Secretos fuera del código:** guardar contraseñas solo en Jenkins Credentials o GitHub Secrets y hacer que el pipeline falle si faltan (problema 7).
3. **Jenkinsfile simple:** evitar comillas anidadas en bloques `sh`, llevar la lógica compleja a scripts como `scripts/ci/pipeline.sh` y validar el Jenkinsfile antes del push (problema 4).
4. **Imágenes completas:** declarar en el Dockerfile las herramientas que usan las pruebas y el `HEALTHCHECK` (problema 5).
5. **Primer build manual:** tras crear un job con Poll SCM, lanzar un build manual y confirmar que la etapa de checkout se ejecuta (problema 6).
6. **Respaldo de Jenkins:** respaldar el volumen de Jenkins y dejar "Reset to factory defaults" como último recurso (problema 3).
7. **Entorno listo:** abrir una terminal nueva después de instalar herramientas y confirmar "Engine running" en Docker Desktop (problema 2).
8. **Mirror alterno:** tener a mano otro mirror de plugins de Jenkins por si el asignado no responde (problema 1).
9. **Sesión en GitHub:** revisar los logs de Actions con la sesión iniciada (problema 9).
