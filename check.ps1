$ErrorActionPreference='Continue'
$log=Join-Path $env:TEMP 'JXLNovorius-diagnostics.txt'
Start-Transcript -Path $log -Force
try {
 . (Join-Path $PSScriptRoot 'discovery.ps1')
 $targets=@(Get-CorelTargets)
 $targets|Format-Table Major,Version,Machine,Eligible,Programs -AutoSize
 foreach($target in ($targets|Where-Object Eligible)){
  $suiteRoot=Split-Path $target.Programs -Parent
  Write-Host "SDK files under: $suiteRoot"
  foreach($sdkFile in @('Corel.Interop.VGCore.dll','VGCoreAuto.tlb')){
   $matches=@(Get-ChildItem -LiteralPath $suiteRoot -Recurse -File -Filter $sdkFile -ErrorAction SilentlyContinue)
   if($matches.Count){$matches | Select-Object FullName | Format-List}else{Write-Host "MISSING SDK FILE: $sdkFile"}
  }
  $exe=Get-Item -LiteralPath $target.Exe
  $dest=Join-Path $exe.DirectoryName 'Addons\JXLNovorius'
  Write-Host "Expected addon: $dest"
  $info=Join-Path $dest 'build-info.json'; if(Test-Path $info){Get-Content $info}
  foreach($name in @('JXLNovorius.cpg','Coreldrw.addon','AppUI.xslt','UserUI.xslt','JXLNovorius.Addon.dll','engine\novorius.exe')){
   $path=Join-Path $dest $name
   if(Test-Path $path){Get-Item $path | Select-Object FullName,Length,LastWriteTime | Format-List}else{Write-Host "MISSING: $path"}
  }
  $builtEngine=Join-Path $dest 'engine\novorius.exe'
  if(Test-Path $builtEngine){
   Write-Host 'Engine capabilities:'
   & $builtEngine doctor
   Write-Host ('Animation encoder bundled: '+(Test-Path (Join-Path $dest 'engine\tools\cjxl.exe')))
  }
 }
 $root=Join-Path $env:APPDATA 'Corel'
 Get-ChildItem $root -Recurse -File -Filter '*.xml' -ErrorAction SilentlyContinue | ForEach-Object {
  $raw=Get-Content $_.FullName -Raw
  Write-Host ('Workspace: '+$_.FullName+' | Docker menu GUID: '+$raw.Contains('3eaa9bbe-28fd-4672-9128-02974ee96332')+' | Deck GUID: '+$raw.Contains('5fc642e6-edef-4046-9736-53108abce563'))
 }
 $startup=Join-Path $env:LOCALAPPDATA 'JXLNovorius\startup.log'
 if(Test-Path $startup){Get-Content $startup -Tail 30}else{Write-Host 'No native startup log yet.'}
 $hostlog=Join-Path $env:LOCALAPPDATA 'JXLNovorius\addon.log'
 if(Test-Path $hostlog){Get-Content $hostlog -Tail 30}else{Write-Host 'No docker constructor/import log yet.'}
 $conversion=Join-Path $env:LOCALAPPDATA 'JXLNovorius\conversion.log'
 if(Test-Path $conversion){Get-Content $conversion -Tail 60}else{Write-Host 'No conversion log yet.'}
}finally{Stop-Transcript; Write-Host "Send this report: $log"}
