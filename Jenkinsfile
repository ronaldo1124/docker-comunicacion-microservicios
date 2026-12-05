// ==============================================================================
// Jenkinsfile Declarativo - Pipeline CI/CD para Microservicios Docker
// Entrega Proyecto 2 - Integración Continua y DevOps
// Institución Universitaria Politécnico Grancolombiano
// Estudiante: Ronaldo Andrés Bautista Ruiz
// ==============================================================================

pipeline {
    agent any

    // Disparadores automáticos: Polling SCM cada 5 minutos
    triggers {
        pollSCM('H/5 * * * *')
    }

    // Manejo de variables de entorno y credenciales seguras
    environment {
        // Credencial administrada de forma segura mediante Jenkins Credentials Plugin
        // Enmascarada automáticamente (****) en los logs de consola.
        // Si la credencial no existe, Jenkins detiene el build en este punto.
        DB_PASSWORD = credentials('DB_PASSWORD')
        DB_HOST = 'db'
        DB_PORT = '5432'
        DB_EXTERNAL_PORT = '5432'
        DB_NAME = 'proyectodb'
        DB_USER = 'postgres_user'
        APP_PORT = '5000'
        // Etiqueta de las imágenes: una por cada ejecución del pipeline
        IMAGE_TAG = "${env.BUILD_NUMBER}"
    }

    stages {
        // ----------------------------------------------------------------------
        // Etapa 1: Checkout de Código Fuente
        // ----------------------------------------------------------------------
        stage('Checkout') {
            steps {
                echo '=================================================='
                echo ' [ETAPA 1] Checkout de Código Fuente'
                echo '=================================================='
                checkout scm
                sh '''
                    echo "[INFO] Rama y commit actual:"
                    git log -1 --pretty=format:"Commit: %h - Autor: %an - Mensaje: %s (%cd)"
                    echo ""
                '''
            }
        }

        // ----------------------------------------------------------------------
        // Etapa 2: Configuración del Entorno y Validación Sintáctica
        // ----------------------------------------------------------------------
        stage('Environment Setup & Lint') {
            steps {
                echo '=================================================='
                echo ' [ETAPA 2] Configuración de Entorno y Validación'
                echo '=================================================='
                sh '''
                    # Sin contraseña de respaldo: si la credencial llega vacía, el build falla.
                    if [ -z "$DB_PASSWORD" ]; then
                        echo "[ERROR] La credencial DB_PASSWORD no está configurada en Jenkins."
                        exit 1
                    fi

                    echo "[INFO] Generando archivo .env a partir de .env.example..."
                    grep -v -e '^DB_PASSWORD=' -e '^IMAGE_TAG=' .env.example > .env
                    printf "DB_PASSWORD='%s'\\n" "$DB_PASSWORD" >> .env
                    printf "IMAGE_TAG=%s\\n" "$IMAGE_TAG" >> .env
                    echo "[INFO] Credencial DB_PASSWORD inyectada en .env (valor enmascarado)."
                    echo "[INFO] Etiqueta de imágenes para este build: $IMAGE_TAG"

                    echo "[INFO] Validando sintaxis y modelo de docker-compose.yml..."
                    docker compose config --quiet
                    echo "[OK] docker-compose.yml válido."
                '''
            }
        }

        // ----------------------------------------------------------------------
        // Etapa 3: Construcción de las dos imágenes Docker (Build)
        // ----------------------------------------------------------------------
        stage('Build') {
            steps {
                echo '=================================================='
                echo ' [ETAPA 3] Construcción de Imágenes Docker (Build)'
                echo '=================================================='
                sh '''
                    echo "[INFO] Construyendo imágenes de app y db sin caché (tag: $IMAGE_TAG)..."
                    docker compose build --no-cache app db

                    echo "[INFO] Imágenes generadas en este build:"
                    docker image ls --filter "reference=microservicios-app:$IMAGE_TAG" \
                                    --filter "reference=microservicios-db:$IMAGE_TAG"

                    docker image inspect "microservicios-app:$IMAGE_TAG" > /dev/null
                    docker image inspect "microservicios-db:$IMAGE_TAG" > /dev/null
                    echo "[OK] Imágenes microservicios-app:$IMAGE_TAG y microservicios-db:$IMAGE_TAG construidas."
                '''
            }
        }

        // ----------------------------------------------------------------------
        // Etapa 4: Despliegue de Servicios y Verificación de Red
        // ----------------------------------------------------------------------
        stage('Deploy Services') {
            steps {
                echo '=================================================='
                echo ' [ETAPA 4] Despliegue de Servicios en Red Bridge'
                echo '=================================================='
                sh '''
                    echo "[INFO] Levantando contenedores en segundo plano..."
                    docker compose up -d

                    echo "[INFO] Esperando estado saludable (healthy) de db_service (pg_isready)..."
                    for i in $(seq 1 30); do
                        STATUS=$(docker inspect --format='{{.State.Health.Status}}' db_service 2>/dev/null || echo "starting")
                        echo "Intento $i/30: Estado del contenedor 'db': $STATUS"
                        if [ "$STATUS" = "healthy" ]; then
                            echo "[OK] Contenedor PostgreSQL 16 listo y saludable."
                            break
                        fi
                        if [ "$i" -eq 30 ]; then
                            echo "[ERROR] El contenedor 'db' no alcanzó el estado healthy."
                            exit 1
                        fi
                        sleep 2
                    done

                    echo "[INFO] Listando estado actual de los contenedores:"
                    docker compose ps

                    echo "[INFO] Inspeccionando la red privada red_interna_proyecto:"
                    docker network inspect red_interna_proyecto
                '''
            }
        }

        // ----------------------------------------------------------------------
        // Etapa 5: Pruebas Unitarias y Verificación de Comunicación Inter-Contenedor
        // ----------------------------------------------------------------------
        stage('Test') {
            steps {
                echo '=================================================='
                echo ' [ETAPA 5] Pruebas Unitarias y de Comunicación'
                echo '=================================================='

                // 1. Pruebas Automatizadas con Pytest dentro del Contenedor de la Aplicación
                echo '>>> 1. Ejecución de Pruebas Unitarias Automatizadas (Pytest) <<<'
                sh '''
                    echo "[INFO] Ejecutando suite de pruebas en app_service..."
                    docker compose exec -T app pytest tests/test_app.py -v --tb=short
                '''

                // 2. Verificación de Comunicación por Nombre de Servicio 'db'
                echo '>>> 2. Verificación de Comunicación por Nombre de Servicio "db" <<<'
                sh '''
                    echo "[INFO] Esperando disponibilidad de la API Flask en http://localhost:5000..."
                    for i in $(seq 1 30); do
                        if docker compose exec -T app curl -s -f http://localhost:5000/api/health > /dev/null; then
                            echo "[OK] API Flask en línea y respondiendo."
                            break
                        fi
                        if [ "$i" -eq 30 ]; then
                            echo "[ERROR] La API Flask no respondió a tiempo."
                            exit 1
                        fi
                        sleep 2
                    done

                    echo "[INFO] Consultando endpoint de diagnóstico /api/health..."
                    HEALTH=$(docker compose exec -T app curl -s http://localhost:5000/api/health)
                    echo "$HEALTH" | jq .

                    # Validar resolución DNS y nombre de servicio 'db'
                    SERVICE_CFG=$(echo "$HEALTH" | jq -r '.comunicacion_contenedor_destino.servicio_configurado')
                    IP_RES=$(echo "$HEALTH" | jq -r '.comunicacion_contenedor_destino.ip_resuelta_por_dns')
                    REQ_NAME=$(echo "$HEALTH" | jq -r '.verificacion_requisitos.usa_nombre_servicio')
                    REQ_NO_LOCAL=$(echo "$HEALTH" | jq -r '.verificacion_requisitos.no_usa_localhost')

                    echo "[INFO] Servicio configurado: $SERVICE_CFG"
                    echo "[INFO] IP resuelta por DNS: $IP_RES"

                    if [ "$SERVICE_CFG" != "db" ]; then
                        echo "[ERROR] El servicio configurado no es 'db'"
                        exit 1
                    fi
                    if [ "$REQ_NAME" != "true" ] || [ "$REQ_NO_LOCAL" != "true" ]; then
                        echo "[ERROR] Falló la verificación de requisitos de comunicación inter-contenedor"
                        exit 1
                    fi
                    echo "[OK] Verificación de comunicación por nombre de servicio 'db' exitosa."
                '''

                // 3. Demostración de Comunicación de Ida y Vuelta (POST y GET)
                echo '>>> 3. Comunicación de Ida y Vuelta (Escritura POST y Lectura GET) <<<'
                sh '''
                    echo "[INFO] Realizando operación de Escritura (POST /api/items)..."
                    POST_RESP=$(docker compose exec -T app curl -s -X POST http://localhost:5000/api/items \
                        -H "Content-Type: application/json" \
                        -d '{"titulo": "Registro Jenkins CI/CD", "descripcion": "Validación de ida y vuelta en pipeline automatizado"}')
                    echo "$POST_RESP" | jq .

                    NEW_ID=$(echo "$POST_RESP" | jq -r '.registro_guardado.id // empty')
                    if [ -z "$NEW_ID" ]; then
                        echo "[ERROR] La escritura en la base de datos no devolvió un registro"
                        exit 1
                    fi

                    echo "[INFO] Realizando operación de Lectura (GET /api/items)..."
                    GET_RESP=$(docker compose exec -T app curl -s http://localhost:5000/api/items)
                    echo "$GET_RESP" | jq .

                    TOTAL=$(echo "$GET_RESP" | jq -r '.total // 0')
                    if [ "$TOTAL" -lt 1 ]; then
                        echo "[ERROR] No se encontraron registros persistidos en la base de datos"
                        exit 1
                    fi
                    echo "[OK] Flujo de ida y vuelta completado: registro #$NEW_ID escrito, $TOTAL registros leídos."
                '''
            }
        }
    }

    // --------------------------------------------------------------------------
    // Bloque Post: Limpieza y Reportes de Ejecución
    // --------------------------------------------------------------------------
    post {
        always {
            echo '=================================================='
            echo ' [POST - ALWAYS] Limpieza de Recursos y Volúmenes'
            echo '=================================================='
            sh '''
                echo "[INFO] Apagando y destruyendo contenedores y volúmenes de prueba..."
                docker compose down -v || true
                echo "[INFO] Imágenes etiquetadas que conserva el servidor:"
                docker image ls --filter "reference=microservicios-*" || true
            '''
        }
        success {
            echo '=================================================='
            echo ' [POST - SUCCESS] Pipeline Completado con Éxito'
            echo ' Todos los criterios técnicos de Entrega 2 aprobados.'
            echo '=================================================='
        }
        failure {
            echo '=================================================='
            echo ' [POST - FAILURE] Pipeline Fallido'
            echo ' Extrayendo logs de diagnóstico de los contenedores...'
            echo '=================================================='
            sh '''
                docker compose logs || true
            '''
        }
    }
}
