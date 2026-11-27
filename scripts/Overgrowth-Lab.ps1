# Windows PowerShell 5.1 or PowerShell 7. Python 3.10+ used for portable validation.
[CmdletBinding()]
param(
    [ValidateSet('Detect','Bootstrap','Deploy','Backup','Validate','Index','Labs','Package','Manim')]
    [string] $Action = 'Detect',
    [string] $UserData,
    [string] $GameInstall,
    [string] $Scene = 'DotProduct',
    [switch] $Apply
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot

function Find-SteamRoot {
    $roots = @()
    foreach ($key in @('HKCU:\Software\Valve\Steam','HKLM:\SOFTWARE\WOW6432Node\Valve\Steam','HKLM:\SOFTWARE\Valve\Steam')) {
        $properties = Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue
        if ($null -eq $properties) { continue }
        foreach ($name in @('SteamPath','InstallPath')) {
            $property = $properties.PSObject.Properties[$name]
            if ($null -ne $property -and $property.Value) { $roots += [string] $property.Value }
        }
    }
    $pf = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
    if ($pf) { $roots += (Join-Path $pf 'Steam') }
    return @($roots | Select-Object -Unique | Where-Object { Test-Path -LiteralPath $_ -PathType Container })
}

function Find-GameInstall {
    param([string[]] $SteamRoots)
    $libraries = @($SteamRoots)
    foreach ($root in $SteamRoots) {
        $folders = Join-Path $root 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $folders -PathType Leaf) {
            $vdf = Get-Content -LiteralPath $folders -Raw
            foreach ($hit in [regex]::Matches($vdf, '"path"\s+"([^"]+)"')) {
                $libraries += $hit.Groups[1].Value.Replace('\\','\')
            }
        }
    }
    foreach ($library in @($libraries | Select-Object -Unique)) {
        $steamApps = Join-Path $library 'steamapps'
        $manifest = Join-Path $steamApps 'appmanifest_25000.acf'
        if (-not (Test-Path -LiteralPath $manifest -PathType Leaf)) { continue }
        $metadata = Get-Content -LiteralPath $manifest -Raw
        $folder = [regex]::Match($metadata,'"installdir"\s+"([^"]+)"').Groups[1].Value
        if (-not $folder -or [IO.Path]::GetFileName($folder) -ne $folder) { continue }
        $root = Join-Path (Join-Path $steamApps 'common') $folder
        if (Test-Path -LiteralPath (Join-Path $root 'Data') -PathType Container) {
            [pscustomobject]@{ Path = $root; Manifest = $manifest
                SteamBuild = [regex]::Match($metadata,'"buildid"\s+"([^"]+)"').Groups[1].Value }
        }
    }
}

function Run-Python {
    param([string[]] $ArgsList)
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($null -ne $launcher) { & $launcher.Source -3 @ArgsList }
    else {
        $python = Get-Command python -ErrorAction Stop
        & $python.Source @ArgsList
    }
    if ($LASTEXITCODE -ne 0) { throw "Python exited with code $LASTEXITCODE" }
}

$steamRoots = @(Find-SteamRoot)
$detected = @(Find-GameInstall -SteamRoots $steamRoots)
if (-not $UserData) {
    $documents = [Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments)
    if (-not $documents) { throw 'Pass -UserData with an explicit Windows write root.' }
    $UserData = Join-Path $documents 'Wolfire\Overgrowth'
}

if ($Action -eq 'Detect') {
    foreach ($tool in @('git','py','python','cmake','g++','blender','manim','ffmpeg')) {
        $cmd = Get-Command $tool -ErrorAction SilentlyContinue
        [pscustomobject]@{ Tool=$tool; Available=($null -ne $cmd); Path=if ($cmd) {$cmd.Source} else {''} }
    }
    foreach ($candidate in $detected) { $candidate | Format-List }
    if ($GameInstall) {
        $binary = Join-Path $GameInstall 'Overgrowth.exe'
        if (Test-Path -LiteralPath $binary -PathType Leaf) {
            Get-Item -LiteralPath $binary | Select-Object FullName,@{N='FileVersion';E={$_.VersionInfo.FileVersion}}
        }
    }
    $log = Join-Path $UserData 'logfile.txt'
    if (Test-Path -LiteralPath $log -PathType Leaf) { Write-Output "Prior game log: $log" }
    Write-Output "Write root: $UserData"
    Write-Output ("Local mod root: " + (Join-Path $UserData 'Data\Mods'))
    return
}

Push-Location -LiteralPath $Project
try {
    switch ($Action) {
        'Bootstrap' {
            $call = @('scripts/bootstrap_upstream.py')
            if ($Apply) { $call += '--apply' }
            Run-Python -ArgsList $call
        }
        { $_ -in @('Deploy','Backup') } {
            if (-not $GameInstall -and $detected.Count -eq 1) { $GameInstall = $detected[0].Path }
            $root = [IO.Path]::GetFullPath($UserData)
            foreach ($candidate in $detected) {
                $protected = [IO.Path]::GetFullPath($candidate.Path).TrimEnd('\','/')
                if ($root.Equals($protected, [StringComparison]::OrdinalIgnoreCase) -or
                    $root.StartsWith($protected + '\', [StringComparison]::OrdinalIgnoreCase)) {
                    throw 'The requested write root is inside the detected Steam installation.'
                }
            }
            $call = @('scripts/deploy_mod.py','--user-data',$UserData,'--action',$Action.ToLowerInvariant())
            if ($GameInstall) { $call += @('--game-install',$GameInstall) }
            if ($Apply) { $call += '--apply' }
            Run-Python -ArgsList $call
        }
        'Validate' { Run-Python -ArgsList @('tools/validate.py') }
        'Index' { Run-Python -ArgsList @('tools/index_engine.py') }
        'Labs' { Run-Python -ArgsList @('-m','labs.run','--verify') }
        'Package' { Run-Python -ArgsList @('scripts/package_mod.py') }
        'Manim' {
            $renderer = Get-Command manim -ErrorAction Stop
            & $renderer.Source -ql --media_dir 'visualizations/renders' 'visualizations/manim/scenes.py' $Scene
            if ($LASTEXITCODE -ne 0) { throw "Manim exited with code $LASTEXITCODE" }
        }
    }
} finally { Pop-Location }
