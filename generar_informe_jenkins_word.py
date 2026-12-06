"""
Generador del informe formal de la Entrega 2 (Jenkins) en formato Word.

Uso:
    python generar_informe_jenkins_word.py [salida.docx] [carpeta_evidencias]

Las capturas de pantalla se leen de la carpeta de evidencias (por defecto
./evidencias). Si una captura no existe, se inserta un aviso en su lugar.
"""
import os
import sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.image.image import Image as DocxImage
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

C_PRIMARY = RGBColor(26, 54, 93)      # #1A365D Azul marino institucional
C_SECONDARY = RGBColor(43, 108, 176)  # #2B6CB0 Azul medio
C_DARK = RGBColor(45, 55, 72)         # #2D3748 Gris carbón

MAX_IMG_WIDTH = 6.3   # pulgadas (ancho útil con márgenes de 1")
MAX_IMG_HEIGHT = 3.7  # pulgadas (permite dos figuras por página)


# =============================================================================
# Utilidades de formato
# =============================================================================
def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    ))


def set_table_borders(table, color="CBD5E0"):
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        + "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                  for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
        + '</w:tblBorders>'
    ))


def heading(doc, text, level):
    h = doc.add_heading(level=level)
    r = h.add_run(text)
    r.font.color.rgb = C_PRIMARY if level == 1 else C_SECONDARY
    return h


def para(doc, text, justify=True, bold_prefix=None):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    p.add_run(text)
    if justify:
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    p.add_run(text)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def numbered(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Number")
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    p.add_run(text)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def table(doc, headers, rows, widths, font_size=8.5, first_col_bold=True):
    t = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_table_borders(t)
    for i, h in enumerate(headers):
        cell = t.cell(0, i)
        cell.width = Inches(widths[i])
        set_cell_background(cell, "1A365D")
        set_cell_margins(cell, 80, 80, 100, 100)
        r = cell.paragraphs[0].add_run(h)
        r.font.name = "Arial"
        r.font.bold = True
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for ri, row in enumerate(rows, start=1):
        bg = "F8FAFC" if ri % 2 else "FFFFFF"
        for ci, text in enumerate(row):
            cell = t.cell(ri, ci)
            cell.width = Inches(widths[ci])
            set_cell_background(cell, bg)
            set_cell_margins(cell)
            r = cell.paragraphs[0].add_run(text)
            r.font.name = "Arial"
            r.font.size = Pt(font_size)
            if ci == 0 and first_col_bold:
                r.font.bold = True
    doc.add_paragraph()
    return t


class Figures:
    """Inserta capturas numeradas con su pie de figura."""

    def __init__(self, doc, folder):
        self.doc = doc
        self.folder = folder
        self.n = 0
        self.missing = []

    def add(self, filename, caption, max_width=MAX_IMG_WIDTH):
        self.n += 1
        path = os.path.join(self.folder, filename)
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.keep_with_next = True
        p_img.paragraph_format.space_before = Pt(6)
        if os.path.exists(path):
            info = DocxImage.from_file(path)
            ratio = info.px_height / info.px_width
            width = min(max_width, MAX_IMG_HEIGHT / ratio)
            p_img.add_run().add_picture(path, width=Inches(width))
        else:
            self.missing.append(filename)
            r = p_img.add_run(f"[Falta la captura: {filename}]")
            r.font.color.rgb = RGBColor(197, 48, 48)
            r.bold = True
        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(12)
        r1 = p_cap.add_run(f"Figura {self.n}. ")
        r1.bold = True
        r1.font.size = Pt(9)
        r2 = p_cap.add_run(caption)
        r2.italic = True
        r2.font.size = Pt(9)
        return self.n


# =============================================================================
# Documento
# =============================================================================
def create_word_report(output_filename, evidence_dir):
    doc = Document()
    for section in doc.sections:
        section.top_margin = section.bottom_margin = Inches(1)
        section.left_margin = section.right_margin = Inches(1)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    fig = Figures(doc, evidence_dir)

    # -------------------------------------------------------------------------
    # Portada
    # -------------------------------------------------------------------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(
        "INSTITUCIÓN UNIVERSITARIA POLITÉCNICO GRANCOLOMBIANO\n"
        "FACULTAD DE INGENIERÍA, DISEÑO E INNOVACIÓN\n"
        "INGENIERÍA DE SISTEMAS | INTEGRACIÓN CONTINUA Y DEVOPS"
    )
    r.font.name = "Arial"
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = C_PRIMARY

    doc.add_paragraph("\n\n")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(
        "INFORME TÉCNICO FORMAL:\n"
        "IMPLEMENTACIÓN DE PIPELINE CI/CD CON JENKINS,\n"
        "MICROSERVICIOS CONTENERIZADOS Y PRUEBAS AUTOMATIZADAS"
    )
    r.font.name = "Arial"
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = C_PRIMARY

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Entrega Proyecto 2 - Escenario 5: Automatización, Pruebas y Despliegue Continuo")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = C_SECONDARY

    doc.add_paragraph("\n\n")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(
        "Integrantes del Equipo de Trabajo:\n"
        "• Sebastián Salazar Urrego — ssalazaru@poligran.edu.co\n"
        "• Santiago Quintana Alvarado — squintana@poligran.edu.co\n"
        "• Ronaldo Andrés Bautista Ruiz — ranbautista@poligran.edu.co\n\n"
        "Repositorio Oficial del Proyecto en GitHub:\n"
        "https://github.com/ronaldo1124/docker-comunicacion-microservicios\n\n"
        "Módulo Académico: Integración Continua y DevOps\n"
        "Fecha de Entrega: 24 de noviembre de 2026 · Versión revisada: diciembre de 2026\n"
        "Medellín, Colombia"
    )
    r.font.name = "Arial"
    r.font.size = Pt(10)
    r.font.color.rgb = C_DARK
    doc.add_page_break()

    # -------------------------------------------------------------------------
    # 1. Introducción
    # -------------------------------------------------------------------------
    heading(doc, "1. Introducción y Contextualización del Proyecto", 1)
    para(doc,
         "En el marco de la cultura DevOps y las arquitecturas de microservicios, la Integración Continua (CI) es la práctica "
         "mediante la cual los cambios de código se integran de forma constante en un repositorio central y cada integración "
         "se verifica con construcciones y pruebas automatizadas. Tras la Entrega 1 (Escenario 3), en la que se consolidó la "
         "comunicación entre una aplicación web en Flask y una base de datos PostgreSQL 16 a través del nombre de servicio "
         "'db' en una red privada bridge, este Proyecto 2 (Escenario 5) incorpora un servidor Jenkins contenerizado que "
         "gobierna el ciclo de construcción, despliegue y prueba del sistema.")
    para(doc,
         "Siguiendo el paradigma Pipeline as Code, el archivo declarativo Jenkinsfile, versionado en la raíz del repositorio, "
         "define las etapas de Checkout, Environment Setup & Lint, Build, Deploy Services y Test. Jenkins detecta los cambios "
         "de la rama main mediante Poll SCM y ejecuta el pipeline sin intervención manual. Este documento presenta los "
         "requisitos, la instalación y configuración de Jenkins, el pipeline y las evidencias reales de su ejecución, "
         "incluido un build fallido, su corrección y un build disparado automáticamente por un commit.")

    heading(doc, "1.1. Objetivos del Proyecto", 2)
    bullet(doc, "contenerizar el servidor Jenkins con Docker Compose y una imagen propia basada en jenkins/jenkins:lts con Docker CLI y Docker Compose.", "Despliegue aislado de Jenkins: ")
    bullet(doc, "montar el socket del Docker del host (/var/run/docker.sock) para que Jenkins cree contenedores hermanos.", "Docker-out-of-Docker (DooD): ")
    bullet(doc, "detectar los commits de la rama main con un sondeo periódico (pollSCM), sin necesitar una dirección pública para webhooks.", "Automatización con Poll SCM: ")
    bullet(doc, "guardar DB_PASSWORD en el almacén de credenciales de Jenkins, inyectarla en tiempo de ejecución y no escribir contraseñas en el código.", "Gestión segura de credenciales: ")
    bullet(doc, "construir y etiquetar en cada build las imágenes de los dos contenedores de la Entrega 1 (aplicación y base de datos).", "Construcción de ambos contenedores: ")
    bullet(doc, "certificar con pruebas automáticas el uso del nombre 'db', la resolución DNS interna y la comunicación de ida y vuelta (POST y GET).", "Validación de red y servicios: ")
    bullet(doc, "registrar un build fallido, su corrección mediante un commit y un build lanzado automáticamente por un cambio en GitHub.", "Demostración de falla y corrección: ")

    # -------------------------------------------------------------------------
    # 2. Características requeridas
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "2. Características Requeridas para Implementar Jenkins", 1)
    para(doc,
         "La implementación se realizó en un único equipo con Windows 11, sobre el que se ejecutan Docker Desktop (con el "
         "backend WSL2), el servidor Jenkins en contenedor y los dos contenedores de la aplicación que el pipeline construye "
         "y despliega. Las tablas siguientes comparan los requisitos mínimos recomendados con el equipo utilizado.")

    heading(doc, "2.1. Requisitos de Hardware", 2)
    table(doc, ["Componente", "Mínimo recomendado", "Equipo utilizado"], [
        ("Procesador", "64 bits con virtualización (VT-x/AMD-V) habilitada, 2 núcleos",
         "Intel Core i5-14600K, 14 núcleos / 20 hilos, virtualización activa"),
        ("Memoria RAM", "4 GB para Docker Desktop; 8 GB recomendados con Jenkins y los contenedores del proyecto",
         "16 GB (15,7 GB utilizables); Docker asigna hasta 7,4 GB a los contenedores"),
        ("Almacenamiento", "20 GB libres para imágenes, volúmenes y plugins",
         "C: 116 GB libres · E: 866 GB libres (uso de Docker: ~2,3 GB)"),
        ("Red", "Acceso a Internet hacia GitHub, Docker Hub y el centro de actualizaciones de Jenkins",
         "Salida HTTPS a github.com, docker.io y updates.jenkins.io"),
        ("Puertos libres", "8080 y 50000 (Jenkins), 5000 (aplicación), 5432 (PostgreSQL)",
         "Verificados libres antes de la instalación"),
    ], [1.3, 2.5, 2.7])

    heading(doc, "2.2. Requisitos de Software", 2)
    table(doc, ["Software", "Versión utilizada", "Función"], [
        ("Windows 11 Pro", "Build 26300", "Sistema operativo del equipo host"),
        ("WSL", "3.0.5.0 · kernel 6.18.58.1 · versión predeterminada 2", "Backend de virtualización de Docker Desktop"),
        ("Docker Desktop", "4.101.0", "Entorno de contenedores en Windows"),
        ("Docker Engine / CLI", "29.10.1", "Motor de contenedores (host y CLI dentro de Jenkins)"),
        ("Docker Compose", "v5.8.1", "Orquestación de los servicios app y db"),
        ("Jenkins (jenkins/jenkins:lts)", "2.580.3 sobre Debian 13", "Servidor de integración continua"),
        ("Java (OpenJDK)", "21.0.13 LTS", "Entorno de ejecución de Jenkins"),
        ("Git (en Jenkins)", "2.47.3", "Checkout y consulta del repositorio (Poll SCM)"),
        ("jq (en Jenkins)", "1.7", "Validación de respuestas JSON en la etapa Test"),
        ("Python / Flask / pytest", "3.11.18 / 3.0.3 / 8.2.2", "Aplicación (contenedor 1) y su suite de pruebas"),
        ("PostgreSQL (postgres:16-alpine)", "16.16", "Base de datos (contenedor 2)"),
        ("Navegador web", "Cualquiera moderno", "Acceso a Jenkins en http://localhost:8080"),
    ], [2.0, 2.0, 2.5])

    heading(doc, "2.3. Componentes, Puertos, Plugins y Credenciales", 2)
    table(doc, ["Elemento", "Configuración", "Propósito"], [
        ("Contenedor jenkins_server", "Imagen propia (jenkins/Dockerfile) con Docker CLI, Docker Compose y jq",
         "Ejecuta el pipeline y controla el Docker del host"),
        ("Puertos", "8080 (interfaz web) y 50000 (agentes JNLP)", "Acceso a Jenkins desde el navegador y conexión de agentes"),
        ("Volumen jenkins_home_data", "/var/jenkins_home", "Persistencia de usuarios, plugins, credenciales y jobs"),
        ("Socket de Docker", "/var/run/docker.sock montado en el contenedor", "Modelo Docker-out-of-Docker"),
        ("Plugins principales", "Pipeline 608, Git 5.11.0, Credentials Binding 728, Pipeline Graph View 1053, GitHub Branch Source 1988 (92 en total)",
         "Pipeline como código, integración con Git/GitHub, credenciales y visualización de etapas"),
        ("Credencial DB_PASSWORD", "Tipo Secret text, alcance global", "Contraseña de PostgreSQL, enmascarada (****) en los logs"),
        ("Job pipeline-microservicios", "Pipeline script from SCM, rama */main, Poll SCM H/5 * * * *", "Ejecución del Jenkinsfile del repositorio"),
    ], [1.6, 2.6, 2.3])

    heading(doc, "2.4. Comparativa de Arquitecturas: DinD vs DooD", 2)
    para(doc,
         "Para que Jenkins construya y despliegue contenedores desde su propio contenedor se evaluaron Docker-in-Docker (DinD) "
         "y Docker-out-of-Docker (DooD). Se implementó DooD, montando el socket /var/run/docker.sock del sistema anfitrión.")
    table(doc, ["Característica", "Docker-in-Docker (DinD)", "Docker-out-of-Docker (DooD) - Implementado"], [
        ("Privilegios", "Requiere --privileged en el contenedor", "Modo estándar; usa el socket del host"),
        ("Almacenamiento", "Sistemas de archivos anidados (overlay sobre overlay)", "Usa directamente el almacenamiento del host"),
        ("Caché de capas", "Aislada por cada instancia de Jenkins", "Reutiliza la caché de Docker del host"),
        ("Mecanismo de control", "Demonio Docker independiente dentro de Jenkins", "/var/run/docker.sock:/var/run/docker.sock"),
        ("Red", "NAT múltiple y reenvío de puertos", "Los contenedores conviven en redes bridge del host"),
        ("Consideración de seguridad", "Aislamiento del demonio", "Jenkins controla el Docker del host: el acceso a Jenkins debe restringirse"),
    ], [1.5, 2.3, 2.7])

    # -------------------------------------------------------------------------
    # 3. Diagrama
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "3. Diagrama del Flujo de Integración Continua", 1)
    fig.add("00_diagrama_flujo_ci.png",
            "Flujo del pipeline CI/CD: del commit en GitHub a la ejecución de las etapas en Jenkins sobre el Docker del host.")
    para(doc,
         "El flujo inicia cuando se hace git push a la rama main de GitHub. Cada cinco minutos Jenkins consulta el repositorio "
         "(Poll SCM) con git ls-remote y compara la revisión remota con la del último build; si son distintas registra "
         "«Changes found» y lanza el pipeline del Jenkinsfile. Checkout descarga el código; Environment Setup & Lint genera el "
         "archivo .env, inyecta la credencial DB_PASSWORD y valida docker-compose.yml; Build construye sin caché las imágenes "
         "microservicios-app y microservicios-db, etiquetadas con el número de build; Deploy Services levanta ambos contenedores "
         "en la red bridge red_interna_proyecto y espera a que la base de datos esté saludable; Test ejecuta pytest, verifica la "
         "comunicación por el nombre de servicio db y realiza una escritura (POST) y una lectura (GET) reales. El bloque post "
         "elimina contenedores y volúmenes de prueba y, si algo falló, muestra los logs de diagnóstico. Como Jenkins usa el "
         "socket de Docker del host, los contenedores del proyecto se crean junto a jenkins_server y no dentro de él.")

    # -------------------------------------------------------------------------
    # 4. Instalación y configuración
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "4. Instalación y Configuración de Jenkins", 1)

    heading(doc, "4.1. Preparación del Equipo: WSL2 y Docker Desktop", 2)
    para(doc,
         "WSL2 se instaló con «wsl --install --no-distribution» desde una terminal de administrador y se verificó con "
         "«wsl --version» y «wsl --status», que confirman la versión 2 como predeterminada.")
    fig.add("01_wsl2_instalado.png", "WSL 3.0.5.0 instalado con la versión 2 como predeterminada.", 5.5)
    para(doc,
         "Docker Desktop se instaló con «winget install -e --id Docker.DockerDesktop» (versión 4.101.0, hash del instalador "
         "verificado). El motor se comprobó con «docker run --rm hello-world» y la interfaz mostró el estado Engine running.")
    fig.add("02_docker_desktop_instalacion.png", "Instalación de Docker Desktop 4.101.0 con winget.")
    fig.add("03_docker_engine_running_hello_world.png",
            "Docker Desktop con el motor en ejecución (Engine running) y prueba hello-world correcta.")

    heading(doc, "4.2. Despliegue del Servidor Jenkins en Contenedor", 2)
    para(doc,
         "Desde la raíz del repositorio se ejecutó «docker compose -f docker-compose.jenkins.yml up -d --build». El archivo "
         "jenkins/Dockerfile parte de jenkins/jenkins:lts y agrega Docker CLI, el plugin de Docker Compose y jq. El contenedor "
         "jenkins_server publica los puertos 8080 y 50000, guarda su configuración en el volumen jenkins_home_data y monta "
         "/var/run/docker.sock.")
    fig.add("04a_jenkins_build_inicio.png", "Construcción de la imagen personalizada de Jenkins con Docker Compose.", 5.0)
    fig.add("04b_jenkins_build_completado.png",
            "Imagen de Jenkins construida; volumen, red y contenedor jenkins_server creados e iniciados.", 5.0)
    fig.add("05_jenkins_docker_ps.png", "docker ps: jenkins_server en ejecución con los puertos 8080 y 50000.", 5.0)

    heading(doc, "4.3. Desbloqueo Inicial y Plugins", 2)
    para(doc,
         "La contraseña inicial de administrador se obtuvo con «docker exec jenkins_server cat "
         "/var/jenkins_home/secrets/initialAdminPassword» y se ingresó en la pantalla Unlock Jenkins. Luego se eligió "
         "Install suggested plugins.")
    fig.add("06_jenkins_unlock.png", "Pantalla de desbloqueo inicial de Jenkins.", 5.5)
    fig.add("07a_jenkins_plugins_sugeridos.png", "Selección de la instalación de plugins sugeridos (Jenkins 2.580.3).", 3.6)
    fig.add("07b_jenkins_plugins_instalando.png", "Instalación de plugins en progreso.", 5.5)
    para(doc,
         "La primera instalación falló porque el mirror asignado (mirror.xmission.com) no respondía desde la red; los demás "
         "plugins fallaron en cadena por sus dependencias. Se instalaron los mismos plugins con jenkins-plugin-cli usando el "
         "mirror de OSU OSL y, tras reiniciar el contenedor, Jenkins cargó los 92 plugins sin errores (ver sección 7).")
    fig.add("07c_problema_mirror_plugins.png", "Fallo inicial de la instalación de plugins por un mirror sin respuesta.", 3.6)

    heading(doc, "4.4. Usuario Administrador y URL de la Instancia", 2)
    para(doc, "Se creó el usuario administrador y se fijó la URL de la instancia en http://localhost:8080/.")
    fig.add("08a_jenkins_crear_admin.png", "Creación del primer usuario administrador.", 3.6)
    fig.add("08b_jenkins_instance_url.png", "Configuración de la URL de la instancia.", 3.6)
    fig.add("08c_jenkins_panel_principal.png", "Panel principal de Jenkins instalado y configurado.", 5.0)

    heading(doc, "4.5. Credencial DB_PASSWORD", 2)
    para(doc,
         "En Administrar Jenkins → Credentials → System → Global se creó una credencial de tipo Secret text con ID "
         "DB_PASSWORD. El Jenkinsfile la consume con credentials('DB_PASSWORD'): su valor se enmascara (****) en la consola y "
         "nunca se escribe en el repositorio. El pipeline ya no tiene una contraseña de respaldo: si la credencial falta o "
         "llega vacía, el build falla.")
    fig.add("09a_jenkins_credencial_formulario.png", "Creación de la credencial DB_PASSWORD (Secret text, alcance global).", 5.0)

    heading(doc, "4.6. Job del Pipeline y Disparador Poll SCM", 2)
    para(doc,
         "Se creó la tarea pipeline-microservicios de tipo Pipeline, con el disparador «Consultar repositorio (SCM)» y el "
         "programa H/5 * * * *, y la definición Pipeline script from SCM: Git, repositorio "
         "https://github.com/ronaldo1124/docker-comunicacion-microservicios.git, rama */main y Script Path Jenkinsfile.")
    fig.add("10_jenkins_nueva_tarea_pipeline.png", "Creación del job pipeline-microservicios de tipo Pipeline.", 5.0)
    fig.add("10a_jenkins_trigger_poll_scm.png", "Disparador Poll SCM configurado con H/5 * * * *.", 5.0)
    fig.add("10b_jenkins_pipeline_scm_git.png", "Pipeline script from SCM: repositorio de GitHub y rama */main.", 5.0)
    fig.add("11_jenkins_job_creado.png", "Job creado, antes de la primera ejecución.", 5.0)

    # -------------------------------------------------------------------------
    # 5. Pipeline como código
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "5. Pipeline como Código (Jenkinsfile)", 1)
    para(doc,
         "El Jenkinsfile declarativo está en la raíz del repositorio. Declara pipeline { agent any }, el disparador "
         "triggers { pollSCM('H/5 * * * *') }, el bloque environment (con DB_PASSWORD = credentials('DB_PASSWORD') e "
         "IMAGE_TAG = número de build) y las etapas siguientes. Cada bloque sh se ejecuta con detención ante el primer "
         "error, por lo que cualquier verificación que falle marca la etapa y el build en rojo.")
    table(doc, ["Etapa", "Comandos principales", "Criterio de éxito"], [
        ("Checkout", "checkout scm; git log -1", "Código del commit descargado"),
        ("Environment Setup & Lint", "Genera .env desde .env.example; inyecta DB_PASSWORD e IMAGE_TAG; docker compose config --quiet",
         "Credencial presente y docker-compose.yml válido"),
        ("Build", "docker compose build --no-cache app db; docker image inspect de ambas imágenes",
         "microservicios-app:N y microservicios-db:N construidas"),
        ("Deploy Services", "docker compose up -d; espera hasta 60 s el estado healthy de db_service; docker network inspect",
         "Base de datos saludable en red_interna_proyecto"),
        ("Test", "pytest dentro de app; /api/health validado con jq; POST y GET a /api/items",
         "9 pruebas aprobadas, servicio 'db' resuelto y registros escritos y leídos"),
        ("post", "always: docker compose down -v; success: mensaje; failure: docker compose logs",
         "Servidor limpio tras cada ejecución"),
    ], [1.4, 3.0, 2.1])

    heading(doc, "5.1. Construcción de los Dos Contenedores", 2)
    para(doc,
         "El pipeline construye las imágenes de los dos contenedores de la Entrega 1. La aplicación usa app/Dockerfile "
         "(python:3.11-slim, usuario sin privilegios, curl y HEALTHCHECK) y la base de datos usa db/Dockerfile, basado en "
         "postgres:16-alpine e incluyendo el esquema inicial db/init.sql. En docker-compose.yml ambas imágenes se nombran "
         "microservicios-app:${IMAGE_TAG} y microservicios-db:${IMAGE_TAG}; Jenkins asigna a IMAGE_TAG el número de build, de "
         "modo que cada ejecución deja imágenes trazables (por ejemplo, microservicios-app:2 y microservicios-db:2).")

    # -------------------------------------------------------------------------
    # 6. Evidencias de ejecución
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "6. Evidencias de Ejecución del Pipeline", 1)

    heading(doc, "6.1. Historial de Builds", 2)
    table(doc, ["Build", "Fecha y hora (UTC-5)", "Disparo", "Duración", "Resultado", "Commit"], [
        ("#1", "5 dic 2026, 18:41", "Manual (admin)", "3 s", "FAILURE", "2d9ee78"),
        ("#2", "5 dic 2026, 18:58", "Manual (admin)", "45 s", "SUCCESS", "6a74f91"),
        ("#3", "5 dic 2026, 19:29", "Automático: Started by an SCM change", "41 s", "SUCCESS", "b73e645"),
    ], [0.6, 1.4, 1.9, 0.8, 0.9, 0.9])

    heading(doc, "6.2. Build #1: Fallo Detectado por el Pipeline", 2)
    para(doc,
         "El primer build falló a los 3 segundos, antes de ejecutar cualquier etapa, con el error "
         "«MultipleCompilationErrorsException: Expected a symbol @ line 140» (y en la línea 176). La etapa Test validaba el JSON "
         "con python -c \"json.loads('''$HEALTH''')\" dentro de un bloque sh '''...'''; las tres comillas simples cerraban antes "
         "de tiempo el string multilínea de Groovy, por lo que el Jenkinsfile no compilaba.")
    fig.add("12a_build1_fallido.png", "Build #1 fallido: el Jenkinsfile no compilaba.", 5.0)

    heading(doc, "6.3. Build #2: Corrección", 2)
    para(doc, "Con el commit 6a74f91 se corrigió el pipeline y se atendieron las observaciones de la entrega:")
    bullet(doc, "la validación de respuestas se hace con jq en Jenkins y se agregó curl a la imagen de la aplicación.")
    bullet(doc, "se eliminó la contraseña de respaldo escrita en el código: el build falla si falta DB_PASSWORD.")
    bullet(doc, "se construyen y etiquetan las dos imágenes, microservicios-app y microservicios-db, con el número de build.")
    bullet(doc, "los bucles de espera fallan al agotar los intentos en lugar de continuar.")
    para(doc,
         "El build #2 terminó en verde en 45 segundos con todas las etapas aprobadas.")
    fig.add("13a_build2_en_ejecucion.png", "Build #2 en ejecución tras la corrección.", 5.0)
    fig.add("13c_job_estado_build2_correcto.png",
            "Estado del job: última ejecución correcta #2 y última ejecución fallida #1.", 5.0)
    fig.add("13d_stages_build1_vs_build2.png",
            "Comparación de etapas: build #1 sin etapas ejecutadas y build #2 con todas en verde.", 5.0)
    fig.add("13e_build2_pipeline_overview.png",
            "Pipeline Overview del build #2 con las etapas del Jenkinsfile y la duración de cada una.")
    fig.add("13h_build2_etapa_environment.png",
            "Etapa Environment Setup & Lint: validación de la credencial sin contraseña de respaldo.")

    heading(doc, "6.4. Construcción y Etiquetado de las Imágenes", 2)
    para(doc,
         "La etapa Build construyó sin caché las imágenes de la aplicación y de la base de datos y verificó que ambas "
         "existieran con la etiqueta del build.")
    fig.add("13f_build2_etapa_build.png", "Pasos de la etapa Build del build #2.")
    fig.add("14a_build2_imagenes_etiquetadas.png",
            "Imágenes microservicios-app:2 y microservicios-db:2 construidas en el build #2.")

    heading(doc, "6.5. Pruebas y Verificación Automática", 2)
    table(doc, ["Verificación", "Cómo se hace en la etapa Test", "Resultado (build #2)"], [
        ("Pruebas unitarias", "docker compose exec -T app pytest tests/test_app.py", "9 passed en 0,18 s"),
        ("Comunicación por nombre de servicio", "/api/health + jq: servicio_configurado debe ser db, sin localhost ni IP fija",
         "db → 172.19.0.2; requisitos en true"),
        ("Escritura (POST)", "POST /api/items; debe devolver el registro con su id", "Registro #2 guardado"),
        ("Lectura (GET)", "GET /api/items; total debe ser al menos 1", "2 registros leídos"),
    ], [1.6, 3.0, 1.9])
    fig.add("13g_build2_etapa_test.png", "Pasos de la etapa Test: pytest, comunicación con db y POST/GET.")
    fig.add("14b_build2_pytest_9_passed.png", "Suite de pytest: 9 pruebas aprobadas dentro del contenedor de la aplicación.")
    fig.add("14c_build2_health_dns_db.png",
            "Verificación de /api/health: servicio db resuelto por el DNS interno de Docker (172.19.0.2).")
    fig.add("14d_build2_post_get_ida_vuelta.png",
            "Comunicación de ida y vuelta: escritura (POST) y lectura (GET) en PostgreSQL.")

    heading(doc, "6.6. Build #3: Disparo Automático desde GitHub", 2)
    para(doc,
         "Para demostrar la integración con GitHub se subió el commit b73e645 a las 19:28:15 sin lanzar el build manualmente. "
         "En la consulta de las 19:29:00 el Polling Log registró la última revisión construida (6a74f91) y la nueva revisión "
         "remota (b73e645), terminó con «Changes found» y Jenkins lanzó el build #3 con la causa «Ejecutado porque se "
         "detectaron cambios en el repositorio» (Started by an SCM change). El build terminó en SUCCESS en 41 segundos.")
    fig.add("15a_build3_automatico_en_ejecucion.png",
            "Build #3 en ejecución, lanzado automáticamente por Poll SCM.", 5.0)
    fig.add("15b_build3_disparado_por_cambio_scm.png",
            "Build #3 ejecutado porque se detectaron cambios en el repositorio (commit b73e645).")
    fig.add("15c_build3_logs_polling_changes_found.png",
            "Log de polling: comparación de revisiones y resultado «Changes found».")
    fig.add("15e_job_historial_3_builds.png",
            "Historial del job: build #1 fallido y builds #2 y #3 correctos.", 5.0)

    # -------------------------------------------------------------------------
    # 7. Problemas y soluciones
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "7. Problemas Encontrados y Soluciones", 1)
    table(doc, ["#", "Problema", "Causa", "Solución"], [
        ("1", "Fallo en la instalación de los plugins sugeridos.",
         "El mirror asignado (mirror.xmission.com) no respondía (Connect timed out); los demás plugins fallaron en cadena.",
         "Instalación con jenkins-plugin-cli usando el mirror de OSU OSL y reinicio del contenedor: 92 plugins cargados sin errores."),
        ("2", "El comando docker no se reconocía recién instalado Docker Desktop.",
         "La terminal conservaba el PATH anterior y Docker Desktop aún no estaba iniciado.",
         "Iniciar Docker Desktop, esperar Engine running y usar una terminal nueva."),
        ("3", "Docker Desktop no arrancaba tras reiniciar el equipo.",
         "Quedó bloqueado un socket antiguo (engine.sock) del Secrets Engine.",
         "Cerrar los procesos de Docker y renombrar la carpeta docker-secrets-engine, sin usar Reset to factory defaults."),
        ("4", "El build #1 falló sin ejecutar ninguna etapa.",
         "Las comillas ''' dentro de los bloques sh cerraban el string de Groovy.",
         "Reescritura de la etapa Test con validación por jq."),
        ("5", "La etapa Test usaba curl en el contenedor de la aplicación.",
         "La imagen python:3.11-slim no incluye curl.",
         "Instalación de curl en app/Dockerfile y HEALTHCHECK."),
        ("6", "Tras el push de la corrección, Poll SCM no lanzó el build.",
         "Jenkins solo consulta los repositorios descargados por el último build con checkout scm; el build #1 falló antes.",
         "Lanzar manualmente el build #2; desde entonces el disparo automático funcionó (build #3)."),
        ("7", "Contraseña de respaldo escrita en el Jenkinsfile.",
         "Se usaba un valor fijo si faltaba la credencial.",
         "Eliminada: el build falla si falta DB_PASSWORD."),
    ], [0.3, 1.8, 2.2, 2.2], font_size=8)

    # -------------------------------------------------------------------------
    # 8. Matriz de cumplimiento
    # -------------------------------------------------------------------------
    heading(doc, "8. Matriz de Cumplimiento de los Criterios", 1)
    table(doc, ["Criterio", "Implementación", "Evidencia"], [
        ("Características requeridas", "Requisitos de hardware y software, componentes, puertos, plugins, credenciales y comparativa DinD/DooD",
         "Sección 2"),
        ("Instalación y configuración de Jenkins", "Jenkins 2.580.3 en contenedor con DooD, plugins, usuario, credencial y job",
         "Sección 4, figuras 2 a 19"),
        ("Pipeline como código", "Jenkinsfile declarativo en el repositorio con etapas, environment, triggers y post",
         "Sección 5 y figura 24"),
        ("Integración con GitHub", "Poll SCM H/5 * * * * sobre la rama main", "Sección 6.6, figuras 32 a 35"),
        ("Construcción de los contenedores", "Imágenes microservicios-app y microservicios-db etiquetadas por build",
         "Sección 6.4, figuras 26 y 27"),
        ("Pruebas y verificación automática", "pytest, verificación del nombre db y POST/GET; cualquier fallo detiene el build",
         "Sección 6.5, figuras 28 a 31"),
        ("Evidencias de ejecución", "Build #1 fallido, build #2 corregido y build #3 automático", "Sección 6, figuras 20 a 35"),
        ("Calidad del documento", "Diagrama del flujo CI, figuras numeradas, problemas y soluciones, conclusiones y referencias APA",
         "Documento completo"),
    ], [1.8, 3.0, 1.7])

    # -------------------------------------------------------------------------
    # 9. Conclusiones
    # -------------------------------------------------------------------------
    doc.add_page_break()
    heading(doc, "9. Conclusiones y Análisis de Resultados", 1)
    para(doc,
         "el pipeline como código detectó un error real en el primer build (un Jenkinsfile que no compilaba); la corrección se "
         "integró con un commit y se comprobó en el build siguiente, que es el ciclo que busca la integración continua.",
         bold_prefix="1. Detección y corrección de fallos: ")
    para(doc,
         "el build #3 fue lanzado por Jenkins un minuto después del push, sin intervención manual. El sondeo resuelve la "
         "detección de cambios en entornos donde no hay una dirección pública para recibir webhooks.",
         bold_prefix="2. Disparo automático con Poll SCM: ")
    para(doc,
         "etiquetar las imágenes de la aplicación y de la base de datos con el número de build deja trazabilidad entre cada "
         "ejecución del pipeline y los artefactos que produjo.",
         bold_prefix="3. Trazabilidad de los artefactos: ")
    para(doc,
         "el DNS embebido de Docker desacopla las direcciones IP efímeras de los contenedores; las pruebas confirmaron que la "
         "aplicación se comunica con la base de datos por el nombre db y que los datos se escriben y leen correctamente.",
         bold_prefix="4. Comunicación por nombre de servicio: ")
    para(doc,
         "la contraseña se gestiona solo con Jenkins Credentials, sin valores de respaldo en el código, y se enmascara en los "
         "logs. El modelo DooD simplificó la instalación, a cambio de que Jenkins controle el Docker del host, por lo que el "
         "acceso a Jenkins debe restringirse a usuarios autorizados.",
         bold_prefix="5. Seguridad: ")

    # -------------------------------------------------------------------------
    # 10. Referencias
    # -------------------------------------------------------------------------
    heading(doc, "10. Referencias Bibliográficas (Norma APA 7.ª Edición)", 1)
    refs = [
        "Docker Inc. (2026). Install Docker Desktop on Windows. Docker Documentation. https://docs.docker.com/desktop/setup/install/windows-install/",
        "Docker Inc. (2026). Networking in Compose. Docker Documentation. https://docs.docker.com/compose/how-tos/networking/",
        "Docker Inc. (2026). Docker Engine security. Docker Documentation. https://docs.docker.com/engine/security/",
        "Fowler, M. (2024). Continuous Integration. MartinFowler.com. https://martinfowler.com/articles/continuousIntegration.html",
        "Humble, J., & Farley, D. (2010). Continuous Delivery: Reliable Software Releases through Build, Test, and Deployment Automation. Addison-Wesley Professional.",
        "Jenkins Project. (2026). Installing Jenkins: Docker. Jenkins User Documentation. https://www.jenkins.io/doc/book/installing/docker/",
        "Jenkins Project. (2026). Pipeline Syntax. Jenkins User Documentation. https://www.jenkins.io/doc/book/pipeline/syntax/",
        "Jenkins Project. (2026). Using credentials. Jenkins User Documentation. https://www.jenkins.io/doc/book/using/using-credentials/",
        "Microsoft. (2026). Install WSL. Microsoft Learn. https://learn.microsoft.com/windows/wsl/install",
        "PostgreSQL Global Development Group. (2026). PostgreSQL 16 Documentation. https://www.postgresql.org/docs/16/",
        "Sommerville, I. (2019). Ingeniería del Software (10.ª ed.). Pearson Educación.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.5)
        p.paragraph_format.space_after = Pt(6)

    doc.save(output_filename)
    print(f"[OK] Informe generado: {output_filename} ({fig.n} figuras)")
    if fig.missing:
        print("[WARN] Capturas no encontradas: " + ", ".join(fig.missing))


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    out_docx = sys.argv[1] if len(sys.argv) > 1 else os.path.join(base, "Informe_Proyecto2_Jenkins_Escenario5.docx")
    evid = sys.argv[2] if len(sys.argv) > 2 else os.path.join(base, "evidencias")
    create_word_report(out_docx, evid)
