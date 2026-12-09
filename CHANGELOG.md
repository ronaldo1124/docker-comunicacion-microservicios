# Historial de cambios

Todos los cambios relevantes del proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa
[Versionado Semántico](https://semver.org/lang/es/). Cada versión tiene un tag en GitHub (`vX.Y.Z`).

Criterio de versiones del proyecto:

- **MAYOR (X):** cada entrega que cambia la forma en que la plataforma se construye, se despliega o se integra
  (Entrega 1: contenedores, Entrega 2: Jenkins, Entrega 3: servicios de CI en la nube).
- **MENOR (Y):** funcionalidad nueva compatible dentro de una entrega.
- **PARCHE (Z):** correcciones de errores o de seguridad sin funcionalidad nueva.

## [Sin publicar]

## [3.1.0] - 2026-12-08 - Documentación por fase y versión en el health check

### Agregado
- `GET /api/health` devuelve el campo `version_app` con la versión de la aplicación (`3.1.0`).
- Diagrama del flujo del pipeline y variables de entorno de Jenkins en `docs/JENKINS.md`.
- Guía de la Fase 2 (`docs/JENKINS.md`): instalación de Jenkins, credencial, job, etapas del pipeline e
  historial de builds.
- Archivo de opiniones del equipo (`docs/OPINIONES.md`) con la opinión de los tres integrantes sobre las
  herramientas.

### Cambiado
- README: tabla de integrantes con la fase y la responsabilidad de cada uno, su usuario de GitHub y enlaces a la
  guía de Jenkins y a las opiniones.

## [3.0.0] - 2026-12-08 - Entrega final: servicios de CI en la nube

### Agregado
- CircleCI como primer servicio de CI en la nube (`.circleci/config.yml`): construye las dos imágenes, levanta
  los contenedores y ejecuta las pruebas en cada push y pull request.
- Publicación de las imágenes `microservicios-app` y `microservicios-db` en GitHub Container Registry desde
  GitHub Actions, en la rama `main` y en cada tag de versión.
- Script común `scripts/ci/pipeline.sh` con las etapas de preparación, build, despliegue, pytest, verificación
  del servicio `db` y prueba de ida y vuelta, usado por CircleCI y GitHub Actions.
- Este `CHANGELOG.md` y los tags de versión de las entregas anteriores.
- `.gitattributes` para que los scripts de shell conserven finales de línea LF.
- Guía de solución de problemas (`docs/SOLUCION_DE_PROBLEMAS.md`) con síntoma, causa, solución, prevención y
  evidencia de nueve problemas reales.
- Comparación de Jenkins, CircleCI y GitHub Actions con tiempos medidos (`docs/COMPARACION_HERRAMIENTAS.md`).

### Cambiado
- GitHub Actions ahora ejecuta pytest dentro del contenedor de la aplicación y usa el script común.
- README actualizado para la entrega final: insignias de CircleCI y GHCR, enlaces a los servicios de CI y nueva
  estructura del repositorio.
- Mensaje final del Jenkinsfile sin referencia a una entrega concreta.

### Verificado
- Demostración de detección de fallos: el commit `8fae47e` cambió a propósito un valor esperado en
  `test_get_items_success` y Jenkins (build #8), CircleCI y GitHub Actions (#17) quedaron en rojo; la
  publicación en GHCR se omitió. El commit `114b618` restauró el valor y los tres servicios volvieron a verde
  (Jenkins #9, GitHub Actions #18).

### Seguridad
- GitHub Actions ya no tiene una contraseña de respaldo escrita en el código: usa el secreto `DB_PASSWORD` o,
  si no existe, una contraseña aleatoria que solo vive durante la ejecución.

## [2.1.0] - 2026-12-05 - Correcciones de la Entrega 2

### Agregado
- Imagen propia para la base de datos (`db/Dockerfile` sobre `postgres:16-alpine`) con el esquema inicial
  `db/init.sql`.
- Imágenes `microservicios-app` y `microservicios-db` etiquetadas con el número de build (`IMAGE_TAG`).
- `HEALTHCHECK` y `curl` en la imagen de la aplicación.
- Historial de ejecuciones del pipeline en el README.
- Generador del informe con capturas reales, requisitos, diagrama del flujo CI y problemas y soluciones.

### Corregido
- El Jenkinsfile no compilaba: las comillas `'''` dentro de los bloques `sh` cerraban el string de Groovy.
  La etapa Test ahora valida las respuestas con `jq`.
- Los bucles de espera del pipeline fallan al agotar los intentos en lugar de continuar.
- Cierre garantizado de las conexiones a la base de datos y creación de la tabla `items` si no existe.
- Escape de HTML en la interfaz web para evitar XSS almacenado.

### Seguridad
- Eliminada la contraseña de respaldo del Jenkinsfile: el build falla si falta la credencial `DB_PASSWORD`.

## [2.0.0] - 2026-11-24 - Entrega 2: Jenkins

### Agregado
- Servidor Jenkins en contenedor (`jenkins/Dockerfile`, `docker-compose.jenkins.yml`) con Docker CLI y
  Docker Compose, en modelo Docker-out-of-Docker.
- `Jenkinsfile` declarativo con las etapas Checkout, Environment Setup & Lint, Build, Deploy Services y Test,
  disparador Poll SCM y bloque `post`.
- Suite de pruebas automatizadas con pytest (`app/tests/test_app.py`).
- Informe técnico de la Entrega 2 en Word y PDF.

### Eliminado
- Guía de capturas dentro del repositorio; las evidencias quedan en el informe.

## [1.0.1] - 2026-11-17

### Seguridad
- Eliminadas las contraseñas escritas en `docker-compose.yml` y `main.py`; se leen de variables de entorno y
  de GitHub Secrets.

## [1.0.0] - 2026-11-10 - Entrega 1: comunicación entre contenedores

### Agregado
- Aplicación web Flask con endpoints de salud, escritura y lectura (`app/src/main.py`).
- Dockerfile de la aplicación con imagen base fija `python:3.11-slim` y usuario sin privilegios.
- Orquestación con Docker Compose: servicio PostgreSQL 16, red bridge propia y volumen persistente.
- Plantilla `.env.example` y exclusión de secretos en `.gitignore`.
- Pipeline de GitHub Actions para construir y probar la comunicación entre contenedores.
- Documentación técnica y scripts de generación del informe en Word y PDF.

### Corregido
- Formato de los nombres de los pasos del workflow de GitHub Actions, que hacía fallar las dos primeras
  ejecuciones.
- Espera activa y reintentos para el arranque de la aplicación Flask en el pipeline.

[Sin publicar]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/compare/v3.1.0...HEAD
[3.1.0]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/compare/v3.0.0...v3.1.0
[3.0.0]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/compare/v2.1.0...v3.0.0
[2.1.0]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/compare/v1.0.1...v2.0.0
[1.0.1]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/ronaldo1124/docker-comunicacion-microservicios/releases/tag/v1.0.0
