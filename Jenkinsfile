pipeline {
  agent any

  options {
    timeout(time: 15, unit: 'MINUTES')
    buildDiscarder(logRotator(numToKeepStr: '20'))
    disableConcurrentBuilds()          // never two deploys at once
  }

  triggers {
    pollSCM('H/2 * * * *')             // GitHub can't send webhooks to localhost, so poll
  }

  environment {
    IMAGE_NAME   = 'devops-lab'
    NAMESPACE    = 'lab'
    KIND_CLUSTER = 'lab'
  }

  stages {
    stage('Init') {
      steps {
        script {
          // Tag every image with the commit SHA: traceable, unique, never "latest"
          env.IMAGE_TAG = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
        }
        echo "Building ${env.IMAGE_NAME}:${env.IMAGE_TAG}"
      }
    }

    stage('Test') {
      steps {
        sh '''
          python3 -m venv .venv
          . .venv/bin/activate
          pip install -q -r requirements-dev.txt
          mkdir -p reports
          pytest -v --junitxml=reports/junit.xml
        '''
      }
    }

    stage('Build image') {
      steps {
        sh 'docker build --build-arg APP_VERSION=$IMAGE_TAG -t $IMAGE_NAME:$IMAGE_TAG .'
      }
    }

    stage('Load image into kind') {
      steps {
        sh 'kind load docker-image $IMAGE_NAME:$IMAGE_TAG --name $KIND_CLUSTER'
      }
    }

    stage('Deploy') {
      steps {
        withCredentials([file(credentialsId: 'kind-kubeconfig', variable: 'KUBECONFIG')]) {
          sh '''
            kubectl apply -f k8s/namespace.yaml
            kubectl apply -f k8s/service.yaml
            # put this build's image tag into the Deployment and apply it
            sed "s|image: devops-lab:.*|image: $IMAGE_NAME:$IMAGE_TAG|" k8s/deployment.yaml \
              | kubectl apply -f -
          '''
          script {
            try {
              sh 'kubectl -n $NAMESPACE rollout status deployment/devops-lab --timeout=90s'
            } catch (err) {
              echo 'Rollout failed. Rolling back to the previous version.'
              sh 'kubectl -n $NAMESPACE rollout undo deployment/devops-lab'
              sh 'kubectl -n $NAMESPACE rollout status deployment/devops-lab --timeout=90s'
              error("Deployment of $IMAGE_TAG failed and was rolled back")
            }
          }
        }
      }
    }

    stage('Smoke test') {
      steps {
        withCredentials([file(credentialsId: 'kind-kubeconfig', variable: 'KUBECONFIG')]) {
          sh '''
            RESPONSE=$(kubectl -n $NAMESPACE run smoke-$BUILD_NUMBER --rm -i --restart=Never \
                        --image=curlimages/curl --quiet -- \
                        curl -fsS http://devops-lab/version)
            echo "Service says: $RESPONSE"
            echo "$RESPONSE" | grep -q "$IMAGE_TAG"
          '''
        }
      }
    }
  }

  post {
    always  { junit allowEmptyResults: true, testResults: 'reports/*.xml' }
    success { echo "Deployed ${env.IMAGE_NAME}:${env.IMAGE_TAG}" }
    failure { echo "Pipeline failed. See the stage that turned red." }
    cleanup { cleanWs() }
  }
}
