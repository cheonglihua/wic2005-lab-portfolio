$ErrorActionPreference = 'Stop'
$composePath = Join-Path $PSScriptRoot 'compose.yaml'

function Invoke-LabDocker {
    param([string[]] $DockerArguments)
    & docker @DockerArguments
    if ($LASTEXITCODE -ne 0) { throw "Lab command failed (exit $LASTEXITCODE)." }
}

try {
    Invoke-LabDocker -DockerArguments @('compose', '-f', $composePath, 'up', '-d', '--build')
    # These are the supplied public lab account, not personal credentials.
    Invoke-LabDocker -DockerArguments @('compose', '-f', $composePath, 'exec', '-T',
        '-e', 'LAB_USERNAME=netops', '-e', 'LAB_PASSWORD=netops-pass',
        'yanglab', 'python3', 'record_evidence.py')
    Invoke-LabDocker -DockerArguments @('compose', '-f', $composePath, 'exec', '-T',
        'yanglab', 'python3', 'record_practice.py')
} finally {
    & docker compose -f $composePath down
}
