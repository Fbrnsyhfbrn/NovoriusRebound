# Shared discovery for Windows x64. No registry changes.
function Get-PeMachine([string]$Path) {
 $s=[IO.File]::OpenRead($Path)
 try { $r=New-Object IO.BinaryReader($s); if($r.ReadUInt16() -ne 0x5a4d){return 0}; $s.Position=60; $offset=$r.ReadInt32(); if($offset -lt 0 -or $offset -gt ($s.Length-6)){return 0}; $s.Position=$offset; if($r.ReadUInt32() -ne 0x4550){return 0}; return $r.ReadUInt16() } finally {$s.Dispose()}
}
function Get-CorelTargets([string]$Explicit='') {
 $paths=@(); $roots=@()
 if($Explicit){$paths+=Join-Path $Explicit 'CorelDRW.exe'} else {
 foreach($key in @('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\CorelDRW.exe','HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\CorelDRW.exe','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\CorelDRW.exe')){
  if(Test-Path $key){$v=(Get-Item $key).GetValue(''); if($v){$paths+=$v.Trim('"')}}
 }
 foreach($base in @($env:ProgramFiles,${env:ProgramFiles(x86)})){if($base){$roots+=Join-Path $base 'Corel'}}
 foreach($reg in @('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*')){
  foreach($entry in @(Get-ItemProperty $reg -ErrorAction SilentlyContinue)){if($entry.DisplayName -match 'CorelDRAW' -and $entry.InstallLocation){$roots+=$entry.InstallLocation.Trim('"')}}
 }
 foreach($root in ($roots|Select-Object -Unique)){if(Test-Path -LiteralPath $root -PathType Container){$paths+=@(Get-ChildItem -LiteralPath $root -Filter CorelDRW.exe -File -Recurse -ErrorAction SilentlyContinue|ForEach-Object FullName)}}
 }
 foreach($path in ($paths|Select-Object -Unique)){
  if(!(Test-Path -LiteralPath $path -PathType Leaf)){continue}
  try {
   $exe=Get-Item -LiteralPath $path -ErrorAction Stop; $major=$exe.VersionInfo.FileMajorPart
   $machine=Get-PeMachine $exe.FullName
  } catch { Write-Warning ("Skipping unreadable Corel executable: $path"); continue }
  [pscustomobject]@{Programs=$exe.DirectoryName; Exe=$exe.FullName; Major=$major; Version=$exe.VersionInfo.FileVersion; Machine=$machine; Eligible=($major -ge 17 -and $major -le 27 -and $machine -eq 0x8664)}
 }
}

# Resolve SDK files only within the selected suite, never another installation.
function Get-CorelSdkFile([string]$Programs,[string]$Name) {
 if(!(Test-Path -LiteralPath (Join-Path $Programs 'CorelDRW.exe') -PathType Leaf)){throw 'CorelDRAW executable missing.'}
 $direct=Join-Path $Programs $Name
 if(Test-Path -LiteralPath $direct -PathType Leaf){return (Get-Item -LiteralPath $direct)}
 $matches=@(Get-ChildItem -LiteralPath $Programs -Recurse -File -Filter $Name -ErrorAction SilentlyContinue)
 if(!$matches.Count){$matches=@(Get-ChildItem -LiteralPath (Split-Path $Programs -Parent) -Recurse -File -Filter $Name -ErrorAction SilentlyContinue)}
 if($matches.Count -eq 1){return $matches[0]}
 if($matches.Count -gt 1){throw "Ambiguous SDK file: $Name"}
 throw "Missing SDK file: $Name"
}
