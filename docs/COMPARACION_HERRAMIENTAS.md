# Comparación de Jenkins, CircleCI y GitHub Actions

Comparación de las tres herramientas de integración continua usadas en el proyecto `docker-comunicacion-microservicios`. Los tiempos los midió el equipo sobre el mismo commit (`83848d6`). CircleCI y GitHub Actions ejecutan el mismo script, `scripts/ci/pipeline.sh`.

## Tabla comparativa

| | Jenkins | CircleCI | GitHub Actions |
|---|---|---|---|
| Dónde corre | Local, contenedor en el equipo de Ronaldo (Windows 11, Docker Desktop) | Nube, máquina Ubuntu 24.04 (resource class medium) | Nube, runner ubuntu-latest |
| Duración medida del pipeline (commit 83848d6) | 39 s (build #5); builds previos 41 s y 45 s | 43 s (job build-and-test: 40 s) | 37 s pruebas + 36 s publicación en GHCR = 1 min 19 s |
| Disparo | Poll SCM cada 5 min (tardó ~1 min en detectar el push) | Inmediato en cada push/PR (integración con GitHub) | Inmediato en cada push/PR |
| Costo | Gratis (software libre), pero consume recursos del equipo propio y requiere mantenerlo encendido | Plan Free | Gratis para repositorios públicos |
| Configuración | Instalar Docker, construir la imagen, desbloquear, plugins, credenciales y job (la más laboriosa) | Iniciar sesión con GitHub y `.circleci/config.yml` | Solo `.github/workflows/ci.yml` en el repo |
| Secretos | Jenkins Credentials (`DB_PASSWORD`) | Variables del proyecto (no se usaron: contraseña aleatoria por ejecución) | GitHub Secrets / token automático para GHCR |
| Publicación de imágenes | No configurada | No configurada | Sí, en GHCR |

**Lectura de los tiempos:** las pruebas tardan parecido en las tres herramientas (entre 37 s y 45 s). GitHub Actions suma 36 s más porque, además de probar, publica las imágenes en GHCR. En Jenkins, a la duración del pipeline se suma la espera del sondeo (~1 min en la medición), porque no se entera del push al instante.

## Jenkins

**Ventajas**
- Software libre y gratuito.
- Control total del entorno: corre en el computador de un integrante.
- Las credenciales quedan en Jenkins Credentials, dentro de ese computador.

**Desventajas**
- Es la configuración más laboriosa: Docker, imagen, desbloqueo, plugins, credenciales y job.
- Depende de que el equipo de Ronaldo esté encendido y consume sus recursos.
- El disparo por Poll SCM no es inmediato (~1 min en la medición).
- Fue la herramienta con más problemas de mantenimiento: plugins, Poll SCM y Docker Desktop (ver `SOLUCION_DE_PROBLEMAS.md`).
- No tiene configurada la publicación de imágenes.

## CircleCI

**Ventajas**
- Corre en la nube: no depende de ningún equipo del grupo.
- Se dispara al instante en cada push y pull request.
- Configuración sencilla: inicio de sesión con GitHub y un archivo `.circleci/config.yml`.
- Duración similar a las otras herramientas (43 s).

**Desventajas**
- Requiere una cuenta en un servicio adicional y depende de las condiciones del plan Free.
- No tiene configurada la publicación de imágenes.

## GitHub Actions

**Ventajas**
- Vive en el mismo repositorio: solo hace falta `.github/workflows/ci.yml`, sin cuentas adicionales.
- Se dispara al instante en cada push y pull request.
- Gratis para repositorios públicos, como este.
- Publica las imágenes en GHCR con el token automático, sin configurar credenciales extra.
- Es la que tiene el tiempo de pruebas más corto (37 s).

**Desventajas**
- Su ejecución completa es la más larga (1 min 19 s), porque incluye la publicación de imágenes.
- Para ver los logs hay que tener sesión iniciada en GitHub (problema 9 de `SOLUCION_DE_PROBLEMAS.md`).

## Recomendación para este proyecto

Para un repositorio público y un equipo pequeño, recomendamos **GitHub Actions como pipeline principal**:

1. **Costo cero y sin infraestructura propia:** es gratis para repositorios públicos y no depende de que un integrante deje su equipo encendido.
2. **Menos configuración:** todo está en un archivo dentro del repositorio.
3. **Respuesta inmediata:** se dispara con cada push y pull request, sin esperar el sondeo.
4. **Hace más:** es la única de las tres que ya publica las imágenes en GHCR.

CircleCI es una buena alternativa en la nube, con tiempos parecidos, pero agrega otra cuenta y no publica imágenes. Jenkins tiene sentido cuando se necesita control total sobre la infraestructura o no se puede usar la nube. Para este proyecto exigió más configuración y mantenimiento que las otras dos.

Como CircleCI y GitHub Actions ejecutan el mismo script (`scripts/ci/pipeline.sh`), cambiar entre ellas tiene poco costo.
