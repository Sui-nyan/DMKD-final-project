# Run from the extracted package in PowerShell 7.
$ErrorActionPreference = 'Stop'
$container = 'homematch-indoor-neo4j'
$label = 'org.homematch.indoor-demo'
$import = Join-Path $PSScriptRoot 'HomeMatch_Indoor_Import.cypher'
$queries = Join-Path $PSScriptRoot 'HomeMatch_Indoor_Queries.cypher'
foreach ($path in @($import, $queries)) {
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Missing package file: $path"
    }
}
function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed (exit $LASTEXITCODE)." }
}

Invoke-Docker version --format '{{.Server.Version}}'
$names = Invoke-Docker ps -a --format '{{.Names}}'
$existing = $container -in $names
if ($existing) {
    $owner = Invoke-Docker inspect --format '{{index .Config.Labels "org.homematch.indoor-demo"}}' $container
    if ($owner -ne '1') { throw "An unrelated container already uses the name $container." }
    $password = Read-Host 'Enter the existing HomeMatch Neo4j password' -MaskInput
} else {
    $password = Read-Host 'Choose a new HomeMatch Neo4j password (at least 8 characters, no slash)' -MaskInput
}
if ($password.Length -lt 8 -or $password.Contains('/')) { throw 'Use at least 8 characters with no slash.' }
if ($existing) {
    Invoke-Docker start $container | Out-Null
} else {
    Invoke-Docker run -d --name $container --label "$label=1" --publish '127.0.0.1:7474:7474' --publish '127.0.0.1:7687:7687' --env "NEO4J_AUTH=neo4j/$password" neo4j:2026.11.0 | Out-Null
}

Write-Host 'Waiting for Neo4j...'
$ready = $false
for ($attempt = 0; $attempt -lt 24; $attempt++) {
    & docker exec $container cypher-shell -u neo4j -p $password 'RETURN 1;' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    $running = Invoke-Docker inspect --format '{{.State.Running}}' $container
    if ($running -ne 'true') { throw "Neo4j exited. Check docker logs $container." }
    Start-Sleep -Seconds 3
}
if (!$ready) { throw 'Neo4j did not accept the connection. Verify the password and container logs.' }

Invoke-Docker cp $import "${container}:/tmp/homematch-import.cypher"
Invoke-Docker cp $queries "${container}:/tmp/homematch-queries.cypher"
Invoke-Docker exec $container cypher-shell -u neo4j -p $password --fail-fast --file /tmp/homematch-import.cypher
Invoke-Docker exec $container cypher-shell -u neo4j -p $password --fail-fast --file /tmp/homematch-queries.cypher
Write-Host 'Open http://localhost:7474 and sign in as neo4j.'

