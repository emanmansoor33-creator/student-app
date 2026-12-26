pipeline {
    agent any

    options {
        timeout(time: 10, unit: 'MINUTES')
        disableConcurrentBuilds()
    }

    triggers {
        githubPush()
    }

    environment {
        IMAGE = "emanmansoor/student-app:build-${BUILD_NUMBER}"
        KUBECONFIG = '/etc/rancher/k3s/k3s.yaml'
        APP_URL = 'http://172.31.23.109:30080/'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'echo "RESPONSE_DELAY is $(cat RESPONSE_DELAY)"'
            }
        }

        stage('Build Image') {
            steps {
                sh 'docker build -f app/Dockerfile -t "$IMAGE" .'
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    sh '''
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push "$IMAGE"
                        docker logout
                    '''
                }
            }
        }

        stage('Deploy to K3s') {
            steps {
                sh '''
                    kubectl set image deployment/web web="$IMAGE"
                    kubectl rollout status deployment/web --timeout=240s
                '''
            }
        }

        stage('Check Response Time') {
            steps {
                sh '''
                    kubectl get pods -l app=web -o wide
                    curl -sf --max-time 30 -o /dev/null -w "Home page: status %{http_code}, time %{time_total}s\n" "$APP_URL"
                '''
            }
        }
    }
}
