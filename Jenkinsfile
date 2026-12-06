pipeline {
  agent any

  environment {
    PERF_P95_THRESHOLD_PCT = '10'
    PERF_P99_THRESHOLD_PCT = '20'
    PERF_MEM_THRESHOLD_PCT = '15'
  }

  stages {
    stage('Install') {
      steps {
        sh '''
          python3 -m venv .venv
          . .venv/bin/activate
          pip install -r requirements.txt
        '''
      }
    }

    stage('Risk Score') {
      steps {
        sh '''
          git fetch origin main:refs/remotes/origin/main
          . .venv/bin/activate
          python ml/generate_history.py
          python ml/train.py
          python ml/predict_risk.py origin/main
          python ml/flaky.py
        '''
        script {
          env.RISK = readFile('risk_level.txt').trim()
        }
      }
    }

    stage('Test') {
      parallel {
        stage('Lint') {
          steps {
            sh '''
              . .venv/bin/activate
              flake8 app tests --max-line-length 100
            '''
          }
        }

        stage('Pytest') {
          steps {
            sh '''
              . .venv/bin/activate
              if [ "$RISK" = "LOW" ]; then
                python -m pytest tests -m core -v
              else
                python -m pytest tests -v
              fi
            '''
          }
        }
      }
    }

    stage('Performance Gate') {
      when {
        expression { return env.CHANGE_ID != null }
      }
      steps {
        sh '''
          . .venv/bin/activate
          BASE_BRANCH="${CHANGE_TARGET:-main}"
          git fetch origin "${BASE_BRANCH}:refs/remotes/origin/${BASE_BRANCH}"
          git checkout "origin/${BASE_BRANCH}" -- app
          python -m perf.measure perf/baseline.json
          git checkout HEAD -- app
          python -m perf.measure perf/current.json
          python perf/perf_gate.py
        '''
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'risk_comment.md, quarantine.txt', allowEmptyArchive: true
    }
    failure {
      sh '''
        echo "=== Risk Report ==="
        if [ -f risk_comment.md ]; then
          cat risk_comment.md
        else
          echo "risk_comment.md not generated."
        fi
        echo "=== Quarantine List ==="
        if [ -f quarantine.txt ]; then
          cat quarantine.txt
        else
          echo "quarantine.txt not generated."
        fi
      '''
    }
  }
}
