pipeline {
    agent any

    // Started automatically by the GitHub webhook on every push
    triggers {
        githubPush()
    }

    options {
        timeout(time: 30, unit: 'MINUTES')
    }

    environment {
        REPO_URL         = 'https://github.com/Maham38/task-tracker-cicd.git'
        BRANCH           = 'main'
        EMAIL_TO         = 'mahamjabbar22@gmail.com'

        APP_IMAGE        = 'task-tracker-app'
        TEST_IMAGE       = 'task-tracker-selenium'
        NETWORK          = 'task-net'
        DB_CONTAINER     = 'task-db'
        APP_CONTAINER    = 'task-app'
        APP_PORT         = '5000'

        DB_NAME          = 'taskdb'
        DB_USER          = 'taskuser'
        DB_PASSWORD      = 'taskpass'
        DB_ROOT_PASSWORD = 'rootpass'
    }

    stages {

        stage('Stage 1: Code Linting') {
            steps {
                echo 'Fetching source code from GitHub...'
                git branch: "${BRANCH}", url: "${REPO_URL}"

                script {
                    docker.image('python:3.11-slim').inside {
                        sh '''
                            python -m venv .venv-lint
                            . .venv-lint/bin/activate
                            pip install --no-cache-dir --quiet flake8

                            echo "===== Full lint report (style issues) ====="
                            flake8 . --exit-zero --format=pylint --output-file=lint-report.txt
                            cat lint-report.txt
                            echo "Total issues: $(wc -l < lint-report.txt)"

                            echo "===== Blocking check: syntax errors / undefined names ====="
                            flake8 . --select=E9,F63,F7,F82 --show-source --statistics
                        '''
                    }
                }
            }
            post {
                always {
                    archiveArtifacts artifacts: 'lint-report.txt', allowEmptyArchive: true
                }
            }
        }

        stage('Stage 2: Code Build') {
            steps {
                script {
                    docker.image('python:3.11-slim').inside {
                        sh '''
                            python -m venv .venv-build
                            . .venv-build/bin/activate
                            pip install --no-cache-dir -r app/requirements.txt
                            pip install --no-cache-dir -r tests/requirements.txt

                            # Compile every module; fails the stage on any error
                            python -m compileall -q app tests

                            # Make sure the app module imports with its dependencies
                            cd app && python -c "import app; print('Build OK:', app.app.name)"
                        '''
                    }
                }
            }
        }

        stage('Stage 3: Containerized Deployment') {
            steps {
                script {
                    docker.build("${APP_IMAGE}:${BUILD_NUMBER}", 'app')
                }
                sh '''
                    docker network inspect ${NETWORK} >/dev/null 2>&1 || docker network create ${NETWORK}
                    docker rm -f ${APP_CONTAINER} ${DB_CONTAINER} >/dev/null 2>&1 || true

                    echo "Starting MySQL container..."
                    docker run -d --name ${DB_CONTAINER} --network ${NETWORK} \
                        -e MYSQL_ROOT_PASSWORD=${DB_ROOT_PASSWORD} \
                        -e MYSQL_DATABASE=${DB_NAME} \
                        -e MYSQL_USER=${DB_USER} \
                        -e MYSQL_PASSWORD=${DB_PASSWORD} \
                        -v task-db-data:/var/lib/mysql \
                        mysql:8.0

                    for i in $(seq 1 40); do
                        if docker exec ${DB_CONTAINER} mysqladmin ping -h localhost \
                               -u root -p${DB_ROOT_PASSWORD} --silent; then
                            echo "MySQL is up"; break
                        fi
                        sleep 3
                    done

                    echo "Starting application container..."
                    docker run -d --name ${APP_CONTAINER} --network ${NETWORK} \
                        -p ${APP_PORT}:5000 \
                        -e DB_HOST=${DB_CONTAINER} \
                        -e DB_NAME=${DB_NAME} \
                        -e DB_USER=${DB_USER} \
                        -e DB_PASSWORD=${DB_PASSWORD} \
                        ${APP_IMAGE}:${BUILD_NUMBER}

                    echo "Verifying app on port ${APP_PORT} and its DB connection..."
                    for i in $(seq 1 40); do
                        if curl -fs http://localhost:${APP_PORT}/health; then
                            echo ""
                            echo "Application is reachable and connected to MySQL."
                            docker ps --filter name=task-
                            exit 0
                        fi
                        sleep 3
                    done
                    echo "Application failed the health check"
                    docker logs ${APP_CONTAINER}
                    exit 1
                '''
            }
        }

        stage('Stage 4: Containerized Selenium Testing') {
            steps {
                script {
                    docker.build("${TEST_IMAGE}:${BUILD_NUMBER}", 'tests')
                }
                sh '''
                    mkdir -p reports
                    rm -f reports/report.xml

                    docker run --rm --name selenium-tests-${BUILD_NUMBER} \
                        --network ${NETWORK} \
                        --shm-size=2g \
                        -u $(id -u):$(id -g) -e HOME=/tmp \
                        -e APP_URL=http://${APP_CONTAINER}:5000 \
                        -v "$WORKSPACE/reports:/tests/reports" \
                        ${TEST_IMAGE}:${BUILD_NUMBER}
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/report.xml'
                    archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
                }
            }
        }
    }

    // Stage 5: Email Notification (runs for SUCCESS and FAILURE)
    post {
        always {
            emailext(
                to: "${EMAIL_TO}",
                subject: "Jenkins Build #${env.BUILD_NUMBER} - ${currentBuild.currentResult}: ${env.JOB_NAME}",
                mimeType: 'text/html',
                body: """
                    <h2>CI/CD Pipeline Finished</h2>
                    <p><b>Job:</b> ${env.JOB_NAME}</p>
                    <p><b>Build Number:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> ${currentBuild.currentResult}</p>
                    <p><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                    <p>The Selenium test report (report.xml, JUnit XML) is attached.</p>
                """,
                attachmentsPattern: 'reports/report.xml'
            )
        }
    }
}
