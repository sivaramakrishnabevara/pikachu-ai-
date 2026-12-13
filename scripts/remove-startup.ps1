# PIKACHU AI — Remove Windows Task Scheduler Startup Task
param(
    [string]$TaskName = "PIKACHU_AI_AutoStart"
)
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Write-Host "Removed Windows startup task '$TaskName'."
