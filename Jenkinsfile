def testSummary = "Tests did not run"

pipeline {
    agent any

    options {
        timeout(time: 20, unit: 'MINUTES')
    }

    triggers {
        githubPush()
    }

    environment {
        TEST_REPO = 'https://github.com/emanmansoor33-creator/student-app-tests.git'
    }

    stages {
        stage('Checkout App') {
            steps {
                checkout scm
            }
        }

        stage('Deploy App (Docker Compose)') {
            steps {
                sh 'docker compose up -d --build'
                sh '''
                    for i in $(seq 1 40); do
                        if curl -sf http://localhost:5000/health > /dev/null; then
                            echo "App is up and running"
                            exit 0
                        fi
                        echo "Waiting for app... ($i)"
                        sleep 3
                    done
                    echo "App did not start in time"
                    docker compose logs
                    exit 1
                '''
            }
        }

        stage('Checkout Tests') {
            steps {
                dir('tests') {
                    git branch: 'main', url: "${env.TEST_REPO}"
                }
            }
        }

        stage('Run Selenium Tests (Docker)') {
            steps {
                dir('tests') {
                    sh 'docker build -t student-tests .'
                    sh '''
                        docker rm -f student-tests-run || true
                        docker run --name student-tests-run --network studentapp_default student-tests \
                            pytest -v -p no:cacheprovider --junitxml=/tests/results.xml || true
                        docker logs student-tests-run > test-output.txt 2>&1
                        docker cp student-tests-run:/tests/results.xml results.xml
                        docker rm -f student-tests-run
                    '''
                    script {
                        def r = junit testResults: 'results.xml', allowEmptyResults: false
                        testSummary = "${r.totalCount} total, ${r.passCount} passed, ${r.failCount} failed, ${r.skipCount} skipped"
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                def authorEmail = sh(script: 'git log -1 --pretty=format:%ae', returnStdout: true).trim()
                def authorName  = sh(script: 'git log -1 --pretty=format:%an', returnStdout: true).trim()
                def commitMsg   = sh(script: 'git log -1 --pretty=format:%s', returnStdout: true).trim()
                echo "Sending test results to the commit author: ${authorEmail}"

                emailext(
                    to: authorEmail,
                    subject: "Selenium Test Results: ${currentBuild.currentResult} - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                    mimeType: 'text/html',
                    attachmentsPattern: 'tests/test-output.txt, tests/results.xml',
                    body: """
                        <h2>Selenium Test Results</h2>
                        <p><b>Build status:</b> ${currentBuild.currentResult}</p>
                        <p><b>Tests:</b> ${testSummary}</p>
                        <p><b>Pushed by:</b> ${authorName} (${authorEmail})</p>
                        <p><b>Commit:</b> ${commitMsg}</p>
                        <p><b>Build link:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                        <p>The full pytest output and the JUnit XML report are attached.</p>
                    """
                )
            }
        }
    }
}
