$ErrorActionPreference='Stop'
if(Get-Process CorelDRW -ErrorAction SilentlyContinue){throw 'Close CorelDRAW first.'}
 . (Join-Path $PSScriptRoot 'discovery.ps1')
$dirs=@(Get-CorelTargets|Where-Object Eligible|ForEach-Object {Join-Path $_.Programs 'Addons\JXLNovorius'}|Where-Object {Test-Path (Join-Path $_ 'JXLNovorius.Addon.dll')}|ForEach-Object {Get-Item -LiteralPath $_})
foreach($d in $dirs){if((Read-Host "Remove $($d.FullName)? [y/N]") -eq 'y'){Remove-Item -LiteralPath $d.FullName -Recurse -Force}}
Write-Host 'For custom install locations remove only Programs64\Addons\JXLNovorius manually. Existing macro/engine files are retained.'
Read-Host 'Press Enter'
