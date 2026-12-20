# Rebuild the multi-resolution Windows asset with ImageMagick 7.
param([ValidateSet('speech-engine', 'book-player')] [string] $App = 'speech-engine')
$ErrorActionPreference = 'Stop'
$frames = @('-background', 'none')
function Add-IconFrames([string] $source, [int[]] $sizes) {
    foreach ($side in $sizes) {
        '(', (Join-Path $PSScriptRoot $source), '-resize', "${side}x${side}", ')'
    }
}
if ($App -eq 'book-player') {
    $frames += Add-IconFrames 'book-player.svg' @(256,128,96,64,48,40)
    $frames += Add-IconFrames 'book-player-small.svg' @(32,28,24,20,16)
} else {
    $frames += Add-IconFrames 'speech-engine.png' @(256,128,96,64,48)
    $frames += Add-IconFrames 'speech-engine-small.svg' @(40,32,28,24)
    $frames += Add-IconFrames 'speech-engine-tiny.svg' @(20,16)
}
& magick.exe @frames -depth 8 -type TrueColorAlpha (Join-Path $PSScriptRoot "$App.ico")
if ($LASTEXITCODE -ne 0) { throw "Could not package the $App icon." }
