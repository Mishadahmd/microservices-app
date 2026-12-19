param([string]$BaseUrl = 'http://127.0.0.1:8090')
$ErrorActionPreference = 'Stop'
$api = "$BaseUrl/api/goals"
$day = Get-Date -Format 'yyyy-MM-dd'
$sample = @{name = "Smoke test $([guid]::NewGuid())"; starts = $day; ends = $day} | ConvertTo-Json
$created = Invoke-RestMethod -Uri $api -Method Post -Body $sample -ContentType 'application/json'
try {
    $task = @{day = $day; title = 'Verify PostgreSQL'} | ConvertTo-Json
    $saved = Invoke-RestMethod -Uri "$api/$($created.id)/tasks" -Method Post -Body $task -ContentType 'application/json'
    Invoke-RestMethod -Uri "$BaseUrl/api/tasks/$($saved.id)" -Method Patch -Body '{"done":true}' -ContentType 'application/json' | Out-Null
    $all = Invoke-RestMethod -Uri $api
    $goal = $all | Where-Object { $_.id -eq $created.id }
    if ($goal.tasks[0].done -ne $true) { throw 'Completed task missing' }
    Write-Host 'PASS - created a goal, added a task and verified its completion.'
} finally {
    Invoke-RestMethod -Uri "$api/$($created.id)" -Method Delete | Out-Null
}
