[CmdletBinding()]
param([switch]$RefreshArtwork)
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
  if ($RefreshArtwork) {
    node layers.cjs
    if ($LASTEXITCODE) {throw 'Layer extraction failed.'}
    magick layers/reference-M.png -resize 256x256 -define icon:auto-resize=256,128,64,48,32,24,16 Meridian.ico
    if ($LASTEXITCODE) {throw 'Icon generation failed.'}
  }
  if ((Get-FileHash -LiteralPath 'astronomy.cs').Hash -ne '475BE41084BEDDF3EB13878ADACB7C58C73D1864221464464CCF147C99CFA508') {throw 'Unexpected Astronomy Engine source.'}
  $compiler = 'C:/Program Files/Microsoft Visual Studio/2022/Community/MSBuild/Current/Bin/Roslyn/csc.exe'
  $framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
  $options = @('/nologo','/platform:x64','/optimize+','/deterministic','/utf8output','/win32manifest:app.manifest','/win32icon:Meridian.ico','/codepage:65001')
  foreach ($name in 'WindowsBase','PresentationCore','PresentationFramework') {$options += "/reference:$framework\WPF\$name.dll"}
  foreach ($name in 'System.Xaml','System.Windows.Forms','System.Drawing','System','System.Core') {$options += "/reference:$framework\$name.dll"}
  foreach ($file in (Get-ChildItem -LiteralPath 'layers' -File | Where-Object { $_.Name -notlike 'reference-*' })) {
    $options += "/resource:layers\$($file.Name),$($file.Name)"
  }
  & $compiler @options /target:exe /out:Proof.exe Proof.cs Dial.cs astronomy.cs
  if ($LASTEXITCODE) {throw 'Proof compilation failed.'}
  & .\Proof.exe
  if ($LASTEXITCODE) {throw 'Proof failed.'}
  & $compiler @options /target:winexe '/out:..\..\Meridian Clock.exe' Widget.cs Dial.cs astronomy.cs
  if ($LASTEXITCODE) {throw 'Clock compilation failed.'}
  Get-Item -LiteralPath '..\..\Meridian Clock.exe' | Select-Object FullName,Length
} finally {Pop-Location}
