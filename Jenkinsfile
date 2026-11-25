pipeline {
    agent any
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 15, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }
    stages {
        stage('Obtener código limpio') {
            steps {
                deleteDir()
                sh 'cp -R /opt/novaservicios-source/. .'
                sh 'test -f manage.py && test ! -f db.sqlite3 && test ! -d privado'
            }
        }
        stage('Preparar Python') {
            steps {
                sh 'python3 -m venv .venv'
                sh '.venv/bin/python -m pip install -r requirements.txt'
            }
        }
        stage('Comprobar y probar') {
            steps { sh '.venv/bin/python validar.py' }
        }
    }
    post {
        always {
            archiveArtifacts artifacts: 'docs/evidencias/*.txt,docs/evidencias/resultados.json', allowEmptyArchive: true
        }
    }
}
