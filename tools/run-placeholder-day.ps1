param(
    [Parameter(Mandatory)][ValidatePattern('^[a-z0-9][a-z0-9-]{0,70}$')][string]$RunId,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{40}$')][string]$Revision,
    [switch]$PlanOnly,
    [ValidateSet('regional-landscape', 'storm-world')][string]$Landscape
)

$ErrorActionPreference = 'Stop'
$mode = if ($PlanOnly) { 'plan' } else { 'launch' }
$keepAwake = $false
$result = 1
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    if (-not $PlanOnly) {
        Add-Type -Name Power -Namespace HistoricBattles -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("kernel32.dll", SetLastError = true)]
public static extern uint SetThreadExecutionState(uint flags);
'@
        if ([HistoricBattles.Power]::SetThreadExecutionState([uint32]2147483649) -eq 0) {
            throw 'Windows could not keep the computer awake for this run.'
        }
        $keepAwake = $true
    }
    $selection = @()
    if ($Landscape) { $selection += $Landscape }
    & wsl.exe -d Ubuntu -u anubis --exec /bin/bash tools/run_placeholder_day.sh $RunId $Revision $mode @selection
    $result = $LASTEXITCODE
}
finally {
    if ($keepAwake) {
        [void][HistoricBattles.Power]::SetThreadExecutionState([uint32]2147483648)
    }
    Pop-Location
}
exit $result
