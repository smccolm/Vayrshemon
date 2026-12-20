# Per-user installation and sign-in shortcut. No elevation or machine-wide changes.
$ErrorActionPreference='Stop'
$file='Meridian Clock.exe'
$source=(Get-Item -LiteralPath (Join-Path $PSScriptRoot "..\..\$file")).FullName
$folder=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\Meridian Clock'
$destination=Join-Path $folder $file
$startup=[Environment]::GetFolderPath('Startup')
if (-not $startup) {throw 'No Startup folder was found for this user.'}
$shortcut=Join-Path $startup 'Meridian Clock.lnk'
$shell=New-Object -ComObject WScript.Shell
$link=$shell.CreateShortcut($shortcut)
if ((Test-Path -LiteralPath $shortcut) -and ($link.TargetPath -ne $destination -or $link.Arguments)) {throw 'An unrelated startup shortcut already uses this name.'}
$hash=(Get-FileHash -LiteralPath $source).Hash
if (Test-Path -LiteralPath $destination) {
  if ((Get-FileHash -LiteralPath $destination).Hash -ne $hash) {throw 'A different executable already exists at the destination.'}
} else {
  if (-not (Test-Path -LiteralPath $folder)) {New-Item -Path $folder -ItemType Directory -Force | Out-Null}
  [IO.File]::Copy($source,$destination,$false)
}
if ((Get-FileHash -LiteralPath $destination).Hash -ne $hash) {throw 'The installed copy did not verify.'}
$link.TargetPath=$destination
$link.WorkingDirectory=$folder
$link.IconLocation="$destination,0"
$link.Description='Meridian and Porcelain desktop clock'
$link.WindowStyle=1
$link.Save()
$check=$shell.CreateShortcut($shortcut)
if ($check.TargetPath -ne $destination -or $check.Arguments) {throw 'Startup shortcut did not verify.'}
[PSCustomObject]@{Startup=$shortcut;Target=$check.TargetPath;SHA256=$hash} | Format-List
Start-Process -FilePath $shortcut -WindowStyle Normal
Start-Sleep -Seconds 3
$running=Get-Process -Name 'Meridian Clock' -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $destination}
if (-not $running) {throw 'The clock is installed but the app did not remain running.'}
$running | Select-Object Id,Path,MainWindowTitle,Responding,SessionId | Format-List
