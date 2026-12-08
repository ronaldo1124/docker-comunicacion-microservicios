# Fase 2: Jenkins

Guía de la Fase 2 del proyecto `docker-comunicacion-microservicios`: un servidor **Jenkins 2.580.3** en contenedor que construye y prueba la plataforma (app Flask + PostgreSQL 16) con cada commit, usando el `Jenkinsfile` del repositorio y el disparador **Poll SCM**.

## Resumen

| Elemento | Valor |
|---|---|
| Versión | Jenkins 2.580.3 (imagen base `jenkins/jenkins:lts`) |
| Contenedor | `jenkins_server` |
| Puertos | `8080` (interfaz web) y `50000` (agentes) |
| Volumen | `jenkins_home_data` (montado en `/var/jenkins_home`) |
| Red | `jenkins_network` |
| Modelo | Docker-out-of-Docker: se monta `/var/run/docker.sock` del equipo |
| Job | `pipeline-microservicios` (Pipeline script from SCM, rama `*/main`) |
| Disparador | Poll SCM `H/5 * * * *` (revisa GitHub cada 5 minutos) |
| Credencial | `DB_PASSWORD` (Secret text) |

## 1. Requisitos

- Docker con Docker Compose v2 (por ejemplo, Docker Desktop) en ejecución.
- Git, para clonar el repositorio.
- Los puertos `8080` y `50000` libres en el equipo.
- La contraseña de la base de datos para crear la credencial `DB_PASSWORD`. No se escribe en el repositorio.

## 2. Cómo levantar Jenkins

La imagen se define en `jenkins/Dockerfile` y el servicio en `docker-compose.jenkins.yml`.

```bash
# Clonar el repositorio y entrar a la carpeta
git clone https://github.com/ronaldo1124/docker-comunicacion-microservicios.git
cd docker-comunicacion-microservicios

# Construir la imagen personalizada e iniciar Jenkins en segundo plano
docker compose -f docker-compose.jenkins.yml up -d --build

# Verificar el estado del servicio
docker compose -f docker-compose.jenkins.yml ps

# Obtener la contraseña inicial de administrador
docker exec jenkins_server cat /var/jenkins_home/secrets/initialAdminPassword

# Ver los logs de Jenkins
docker compose -f docker-compose.jenkins.yml logs -f

# Detener Jenkins (el volumen jenkins_home_data conserva la configuración)
docker compose -f docker-compose.jenkins.yml down
```

### Qué agrega la imagen (`jenkins/Dockerfile`)

- Parte de `jenkins/jenkins:lts`.
- Instala `curl`, `ca-certificates`, `gnupg`, `lsb-release` y **`jq`** (el pipeline usa `jq` para validar las respuestas JSON).
- Agrega el repositorio oficial de Docker e instala **`docker-ce-cli`** y **`docker-compose-plugin`**.
- Crea el enlace `docker-compose` y agrega el usuario `jenkins` al grupo `docker`.

### Docker-out-of-Docker

Jenkins no tiene un Docker propio dentro del contenedor. `docker-compose.jenkins.yml` monta el socket del equipo (`/var/run/docker.sock:/var/run/docker.sock`) y define `DOCKER_HOST=unix:///var/run/docker.sock`. Así, cuando el pipeline ejecuta `docker compose build` o `docker compose up`, las órdenes las cumple el Docker del equipo. El servicio corre con `user: root` para tener acceso a ese socket.

## 3. Configuración inicial

1. Abrir http://localhost:8080 y pegar la contraseña inicial de administrador.
2. Elegir **Install suggested plugins**. Se instalaron los plugins sugeridos (Pipeline, Git, Credentials Binding, Pipeline Graph View, GitHub Branch Source, entre otros): **92 en total**.
3. Crear el usuario administrador.

Si la instalación de plugins falla, revisar el problema 1 de la sección 8.

## 4. Credencial `DB_PASSWORD`

1. Ir a *Administrar Jenkins* → *Credentials* → *System* → *Global credentials (unrestricted)* → *Add Credentials*.
2. **Kind:** `Secret text`.
3. **Secret:** la contraseña de la base de datos.
4. **ID:** exactamente `DB_PASSWORD`.
5. Guardar.

El `Jenkinsfile` la lee con `DB_PASSWORD = credentials('DB_PASSWORD')` y Jenkins la enmascara (`****`) en la consola. **No hay contraseña de respaldo en el código:** si la credencial no existe o llega vacía, el pipeline falla.

## 5. Creación del job

1. En el panel principal, **New Item** (Nueva tarea).
2. Nombre: `pipeline-microservicios`. Tipo: **Pipeline**.
3. En **Build Triggers**, marcar **Poll SCM** con el horario `H/5 * * * *`.
4. En **Pipeline**:
    - Definition: **Pipeline script from SCM**
    - SCM: **Git**
    - Repository URL: `https://github.com/ronaldo1124/docker-comunicacion-microservicios.git`
    - Branch Specifier: `*/main`
    - Script Path: `Jenkinsfile`
5. Guardar y lanzar el primer build con **Build Now**.

El `Jenkinsfile` también declara el disparador (`triggers { pollSCM('H/5 * * * *') }`).

## 6. Etapas del pipeline

```mermaid
flowchart TD
    T(["Commit nuevo (Poll SCM) o Build Now"]) --> A["Checkout"]
    A --> B["Environment Setup & Lint"]
    B --> C["Build: imágenes microservicios-app y microservicios-db"]
    C --> D["Deploy Services"]
    D --> E["Test: pytest, servicio db, POST y GET"]
    E --> P["post always: docker compose down -v"]
    P --> R{"¿Todas las etapas pasaron?"}
    R -- Sí --> S["post success: mensaje de pipeline completado"]
    R -- No --> F["post failure: docker compose logs"]
```

Si una etapa falla, Jenkins no ejecuta las siguientes y pasa directo al bloque `post`.

| Etapa | Qué hace |
|---|---|
| **Checkout** | Descarga el repositorio con `checkout scm` e imprime el último commit, su autor y su mensaje. |
| **Environment Setup & Lint** | Falla si `DB_PASSWORD` está vacía. Genera `.env` a partir de `.env.example`, agrega `DB_PASSWORD` e `IMAGE_TAG` (el número de build) y valida `docker-compose.yml` con `docker compose config --quiet`. |
| **Build** | Construye sin caché las dos imágenes (`docker compose build --no-cache app db`): `microservicios-app:<build>` y `microservicios-db:<build>`. Comprueba que ambas existan con `docker image inspect`. |
| **Deploy Services** | Levanta los contenedores (`docker compose up -d`), espera hasta 30 intentos a que `db_service` esté *healthy*, lista los contenedores e inspecciona la red `red_interna_proyecto`. |
| **Test** | 1) Ejecuta `pytest tests/test_app.py -v` dentro del contenedor de la app. 2) Consulta `/api/health` y valida con `jq` que el servicio configurado sea `db` y que no se use `localhost`. 3) Hace un **POST** a `/api/items` y un **GET** para comprobar que el registro quedó guardado. |
| **post** | `always`: `docker compose down -v` para limpiar contenedores y volúmenes. `success`: mensaje de pipeline completado. `failure`: `docker compose logs` para diagnosticar. |

### Variables de entorno del pipeline

El bloque `environment` del `Jenkinsfile` define estas variables. La etapa *Environment Setup & Lint* agrega `DB_PASSWORD` e `IMAGE_TAG` al archivo `.env`, y `docker-compose.yml` usa las variables para configurar los contenedores.

| Variable | Valor | Uso |
|---|---|---|
| `DB_PASSWORD` | `credentials('DB_PASSWORD')` | Contraseña de PostgreSQL. Jenkins la enmascara (`****`) en la consola. |
| `DB_HOST` | `db` | Nombre del servicio de base de datos en la red Docker. |
| `DB_PORT` | `5432` | Puerto de PostgreSQL. |
| `DB_EXTERNAL_PORT` | `5432` | Puerto de PostgreSQL publicado en el equipo. |
| `DB_NAME` | `proyectodb` | Nombre de la base de datos. |
| `DB_USER` | `postgres_user` | Usuario de PostgreSQL. |
| `APP_PORT` | `5000` | Puerto de la app Flask publicado en el equipo. |
| `IMAGE_TAG` | Número del build (`BUILD_NUMBER`) | Etiqueta de las imágenes `microservicios-app` y `microservicios-db`. |

## 7. Cómo saber si un build fue automático

- En la página de cada build, Jenkins muestra quién lo lanzó: **"Started by an SCM change"** si lo disparó Poll SCM al detectar un commit nuevo, o **"Started by user …"** si se lanzó a mano con *Build Now*.
- En el job, el registro de Poll SCM muestra cada consulta a GitHub y si encontró cambios.

### Historial del proyecto

| Build | Disparo | Resultado | Motivo |
|---|---|---|---|
| #1 | Manual | Fallido | El `Jenkinsfile` no compilaba: unas comillas `'''` dentro de un bloque `sh` cerraban el string de Groovy. |
| #2 | Manual | Exitoso | Corrección del `Jenkinsfile`. |
| #3 en adelante | Automático (Poll SCM) | — | Los builds se lanzan solos al detectar commits. |
| #8 | Automático | Fallido a propósito | Prueba con valor esperado incorrecto, para comprobar que el pipeline detecta fallos. |
| #9 | Automático | Exitoso | Corrección de la prueba. |

## 8. Problemas conocidos y solución

1. **Falló la instalación de los plugins sugeridos.**
   - *Causa:* el centro de actualizaciones asignó el mirror `mirror.xmission.com`, que no respondía. Los demás plugins fallaron en cadena por dependencias.
   - *Solución:* instalar los mismos plugins con `jenkins-plugin-cli` usando el mirror de OSU OSL (`JENKINS_UC_DOWNLOAD=https://ftp-chi.osuosl.org/pub/jenkins`) y reiniciar el contenedor.
2. **El build #1 falló sin ejecutar etapas.**
   - *Causa:* error de compilación de Groovy por las comillas `'''` dentro de un bloque `sh '''...'''`.
   - *Solución:* validar el JSON con `jq` en lugar de comandos con comillas triples.
3. **Poll SCM no lanzaba builds después del primer fallo.**
   - *Causa:* Poll SCM solo consulta los repositorios que el último build descargó con `checkout scm`, y el build #1 falló antes de esa etapa.
   - *Solución:* lanzar el siguiente build a mano. Desde ahí el disparo automático funciona con cada commit.
4. **El pipeline se detiene por la credencial `DB_PASSWORD`.**
   - *Causa:* si la credencial no existe (o su ID no es exactamente `DB_PASSWORD`), Jenkins detiene el build al cargar el bloque `environment`. Si existe pero está vacía, la etapa *Environment Setup & Lint* muestra "[ERROR] La credencial DB_PASSWORD no está configurada en Jenkins." y falla.
   - *Solución:* crearla como se indica en la sección 4. Es el comportamiento esperado: no hay contraseña de respaldo en el código.

Más problemas del proyecto en [`SOLUCION_DE_PROBLEMAS.md`](SOLUCION_DE_PROBLEMAS.md).
