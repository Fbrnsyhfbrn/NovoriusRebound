# Official upstream Windows x64 static distribution, pinned for reproducibility.
function Install-LibJxlTools([string]$Destination) {
 $version='0.11.1'
 $url="https://github.com/libjxl/libjxl/releases/download/v$version/jxl-x64-windows-static.zip"
 $cache=Join-Path $env:LOCALAPPDATA "JXLNovorius\libjxl-$version-x64.zip"
 $work=Join-Path $env:TEMP ('novorius-libjxl-'+[guid]::NewGuid().ToString('N'))
 New-Item -ItemType Directory -Path $work,$Destination,(Split-Path $cache -Parent) -Force | Out-Null
 try {
  $local=Join-Path $PSScriptRoot 'engine\tools\jxl-x64-windows-static.zip'
  if(Test-Path -LiteralPath $local){$archive=$local} else {
   $archive=$cache
   if(!(Test-Path -LiteralPath $cache)){
    Write-Host "[LIBJXL] Downloading official v$version Windows x64..."
    [Net.ServicePointManager]::SecurityProtocol=[Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $partial=Join-Path $work 'download.zip'
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $partial -TimeoutSec 180
    Copy-Item -LiteralPath $partial -Destination $cache -Force
   } else {Write-Host '[LIBJXL] Using cached archive.'}
  }
  Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $work 'extract') -Force
  $encoder=Get-ChildItem (Join-Path $work 'extract') -Recurse -File -Filter 'cjxl.exe' | Select-Object -First 1
  $decoder=Get-ChildItem (Join-Path $work 'extract') -Recurse -File -Filter 'djxl.exe' | Select-Object -First 1
  if(!$encoder -or !$decoder){throw 'Official archive lacks cjxl.exe or djxl.exe.'}
  foreach($tool in @($encoder,$decoder)){
   Copy-Item -LiteralPath $tool.FullName -Destination $Destination -Force
   Get-ChildItem -LiteralPath $tool.DirectoryName -File -Filter '*.dll' | ForEach-Object {Copy-Item -LiteralPath $_.FullName -Destination $Destination -Force}
  }
  Get-ChildItem (Join-Path $work 'extract') -Recurse -File | Where-Object {$_.Name -match '^(LICENSE|COPYING|NOTICE)'} | ForEach-Object {Copy-Item -LiteralPath $_.FullName -Destination $Destination -Force}
  Get-ChildItem -LiteralPath $Destination -File | Unblock-File
  foreach($name in @('cjxl.exe','djxl.exe')){
   & (Join-Path $Destination $name) --version
   if($LASTEXITCODE -ne 0){throw "$name failed runtime check (exit $LASTEXITCODE)."}
  }
  Write-Host '[LIBJXL] Encoder and decoder installed and verified.' -ForegroundColor Green
 } catch {
  if(Test-Path -LiteralPath $cache){Remove-Item -LiteralPath $cache -Force -ErrorAction SilentlyContinue}
  throw "Automatic libjxl installation failed: $($_.Exception.Message). Retry online or place official ZIP in engine\tools. No add-on deployed for this target."
 } finally {Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue}
}
