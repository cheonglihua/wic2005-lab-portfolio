$ErrorActionPreference = 'Stop'
foreach ($credentialName in @('LAB_USERNAME', 'LAB_PASSWORD', 'LAB_VIEWER_PASSWORD')) {
    if (-not [Environment]::GetEnvironmentVariable($credentialName)) {
        throw "Set $credentialName in this terminal before running the lab."
    }
}
Push-Location $PSScriptRoot
try {
    docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'Could not start the Week 7 containers.' }
    New-Item -ItemType Directory -Force lab7, evidence | Out-Null
    docker network inspect apilab | Set-Content -Encoding utf8 lab7/network.txt
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect apilab.' }
    docker compose exec -T client getent hosts api | Add-Content -Encoding utf8 lab7/network.txt
    if ($LASTEXITCODE -ne 0) { throw 'Client could not resolve the API.' }
    docker compose exec -T client python3 -c "import requests; r=requests.get('http://api:8000/api/v1/',timeout=5); r.raise_for_status(); print('GET http://api:8000/api/v1/ =>',r.status_code); print(r.text)" |
        Add-Content -Encoding utf8 lab7/network.txt
    if ($LASTEXITCODE -ne 0) { throw 'Client could not reach the API.' }
    docker compose exec -T client python3 -c "import sys,requests,yaml; print(sys.version); print('requests',requests.__version__); print('PyYAML',yaml.__version__)" |
        Set-Content -Encoding utf8 evidence/environment.txt
    if ($LASTEXITCODE -ne 0) { throw 'Could not record the software versions.' }
    docker compose exec -T client python3 -m unittest discover -s . -p test_sync.py -v 2>&1 |
        Tee-Object -FilePath evidence/tests.txt
    if ($LASTEXITCODE -ne 0) { throw 'Focused regression tests failed.' }
    docker compose exec -T -e LAB_USERNAME -e LAB_PASSWORD client python3 check_network.py
    if ($LASTEXITCODE -ne 0) { throw 'Cross-container sync checks failed.' }
    docker compose exec -T -e LAB_USERNAME -e LAB_PASSWORD -e LAB_VIEWER_PASSWORD client python3 -u record_evidence.py
    if ($LASTEXITCODE -ne 0) { throw 'Real HTTP lab evidence checks failed; inspect the partial transcripts.' }
} finally {
    docker compose down
    Pop-Location
}
