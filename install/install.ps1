# FieldLab installer for Windows (install.sh does the same on macOS and Linux).
#
#   install.bat                      double-click; project in the home folder, fieldlab-project
#   .\install.bat another-project    another project, next to the first one
#
# Every step may be repeated: running it again repairs or updates the same project.
# FieldLab comes from the wheel next to this script, else from GitHub; $env:FIELDLAB_SOURCE
# overrides. Nothing here needs administrator rights.
#
# Must run on Windows PowerShell 5.1, which reads a script without a BOM in the local code page,
# while a BOM breaks "irm ... | iex". So: ASCII only, Serbian without diacritics.

& {
param([string]$Project = 'fieldlab-project')

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'      # the progress bar makes downloads very slow in 5.1

$GithubSource = 'https://github.com/zorban/fieldlab/archive/refs/heads/main.zip'
# The newest Python with ready-made packages for Manim; x86_64 runs on ARM computers too, and
# manimpango has no ARM package.
$Python = 'cpython-3.13-windows-x86_64-none'
$TexPackages = 'standalone', 'preview', 'dvisvgm', 'babel-english'

# --- Messages -------------------------------------------------------------------------------
$Msg = @{
    Hello       = 'FieldLab: instalacija. Traje 5 do 15 minuta; ne zatvaraj ovaj prozor.'
    Folder      = 'Folder projekta:'
    StepUv      = 'uv (instalira Python i biblioteke)'
    StepProject = 'Python 3.13, FieldLab, Manim i IPython'
    StepFiles   = 'Pocetni fajlovi i primeri'
    StepTex     = 'LaTeX za natpise (TinyTeX)'
    StepCheck   = 'Provera: probni 3D crtez'
    Failed      = 'Nije uspelo:'
    Log         = 'Ceo zapis je u fajlu:'
    Retry       = 'Proveri vezu sa internetom i pokreni instalaciju ponovo; zavrseni koraci se ne kvare. Ako opet ne uspe, posalji taj fajl nastavniku.'
    OldTex      = 'Ako zapis pominje stariju verziju (older than remote repository), obrisi folder TinyTeX-a pa pokreni ponovo:'
    Done        = 'Gotovo! Sve radi.'
    Next        = 'Otvori NOV terminal (PowerShell) i pokreni svoj prvi zadatak:'
    VsCode      = 'U VS Code-u: File > Open Folder > folder projekta, otvori my_problem.py i klikni Run (trougao gore desno).'
}

# --- Helpers --------------------------------------------------------------------------------
function Add-LogLine([string]$Text) {
    [IO.File]::AppendAllText($script:LogFile, "$Text`r`n")      # UTF-8 without a BOM
}

# Run a program quietly, with its output in the log; returns whether it succeeded.
function Invoke-Quiet([string]$Program, [string[]]$Arguments) {
    Add-LogLine "`r`n> $Program $($Arguments -join ' ')"
    # With 'Stop', PowerShell 5.1 would end at the first line a program writes to stderr.
    $ErrorActionPreference = 'Continue'
    & $Program @Arguments 2>&1 | ForEach-Object {
        if ($_ -is [Management.Automation.ErrorRecord]) { Add-LogLine $_.Exception.Message } else { Add-LogLine "$_" }
    }
    return ($LASTEXITCODE -eq 0)
}

# Run an installer script from the web in its own PowerShell, so that its "exit" is not ours.
function Invoke-FromWeb([string]$Url) {
    $tls = '[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12'
    $command = "`$ErrorActionPreference = 'Stop'; $tls; Invoke-RestMethod $Url | Invoke-Expression"
    $shell = (Get-Process -Id $PID).Path
    return Invoke-Quiet $shell @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', $command)
}

function Invoke-Step([string]$Name, [scriptblock]$Action) {
    Write-Host ''
    Write-Host "==> $Name"
    $script:Step = $Name
    & $Action
}

# --- Steps ----------------------------------------------------------------------------------
function Install-Uv {
    $env:Path = (Join-Path $HOME '.local\bin') + [IO.Path]::PathSeparator + $env:Path
    if (Get-Command uv -ErrorAction SilentlyContinue) { return }
    if (-not (Invoke-FromWeb 'https://astral.sh/uv/install.ps1')) { throw 'uv' }
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'uv' }
}

function Install-Project {
    if (-not (Test-Path 'pyproject.toml')) {
        $toml = @(
            '[project]'
            'name = "fieldlab-project"'
            'version = "0.1.0"'
            'requires-python = ">=3.13,<3.14"'
            'dependencies = []'
            ''
            '[tool.uv]'
            '# The same Python for everyone, not one that is already on the computer.'
            'python-preference = "only-managed"'
            ''
        ) -join "`n"
        [IO.File]::WriteAllText((Join-Path $PWD.Path 'pyproject.toml'), $toml)
        [IO.File]::WriteAllText((Join-Path $PWD.Path '.python-version'), "$Python`n")
    }
    $source = $env:FIELDLAB_SOURCE
    if (-not $source -and $Here) {
        $wheel = Get-ChildItem -Path $Here -Filter 'fieldlab-*.whl' | Select-Object -Last 1
        if ($wheel) { $source = $wheel.FullName }
    }
    if (-not $source) { $source = $GithubSource }
    $kept = ''
    if ($source -like '*.whl' -and (Test-Path $source)) {
        # The project keeps its own copy, so that the unpacked bundle can be deleted.
        New-Item -ItemType Directory -Force 'wheels' | Out-Null
        Copy-Item $source 'wheels' -Force
        $kept = Split-Path $source -Leaf
        $source = "./wheels/$kept"
    }
    $ok = Invoke-Quiet 'uv' @('add', '--upgrade-package', 'fieldlab', '--reinstall-package', 'fieldlab',
        '--refresh-package', 'fieldlab', "fieldlab[viz] @ $source", 'ipython')
    if (-not $ok) { throw 'uv add' }
    if (Test-Path 'wheels') {
        Get-ChildItem 'wheels' -Filter 'fieldlab-*.whl' | Where-Object { $_.Name -ne $kept } | Remove-Item
    }
}

function Test-Drawing { return Invoke-Quiet 'uv' @('run', 'python', '-m', 'fieldlab.viz.hello') }

function Find-TinyTex {
    foreach ($base in @($env:APPDATA, $env:ProgramData)) {
        if ($base) {
            $tlmgr = Join-Path $base 'TinyTeX\bin\windows\tlmgr.bat'
            if (Test-Path $tlmgr) { return $tlmgr }
        }
    }
}

function Install-Tex {
    # A LaTeX that already draws is kept.
    if ((Get-Command latex -ErrorAction SilentlyContinue) -or (Find-TinyTex)) {
        if (Test-Drawing) { return }
    }
    if (-not (Find-TinyTex)) {
        if (-not (Invoke-FromWeb 'https://tinytex.yihui.org/install-bin-windows.ps1')) { throw 'TinyTeX' }
    }
    $tlmgr = Find-TinyTex
    if (-not $tlmgr) { throw 'TinyTeX' }
    $arguments = @('install') + $TexPackages
    if (-not (Invoke-Quiet $tlmgr $arguments) -and -not (Invoke-Quiet $tlmgr $arguments)) {
        throw "$($Msg.OldTex) $(Split-Path (Split-Path (Split-Path $tlmgr)))"
    }
}

# --- Main -----------------------------------------------------------------------------------
$Here = $PSScriptRoot
if (-not [IO.Path]::IsPathRooted($Project)) {
    # LaTeX is unreliable in a folder with letters outside ASCII, such as C:\Users\(Dj)ordje.
    $base = $HOME
    if ($base -notmatch '^[ -~]+$') { $base = "$env:SystemDrive\" }
    $Project = Join-Path $base $Project
}
$script:LogFile = Join-Path $Project 'install.log'
$script:Step = "$($Msg.Folder) $Project"
$startFolder = Get-Location
$oldEncoding = [Console]::OutputEncoding
$env:PYTHONUTF8 = '1'
$env:VIRTUAL_ENV = $null

Write-Host $Msg.Hello
Write-Host "$($Msg.Folder) $Project"
try {
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
    New-Item -ItemType Directory -Force $Project | Out-Null
    Set-Location $Project
    [IO.File]::WriteAllText($script:LogFile, '')

    Invoke-Step $Msg.StepUv { Install-Uv }
    Invoke-Step $Msg.StepProject { Install-Project }
    Invoke-Step $Msg.StepFiles {
        if (-not (Invoke-Quiet 'uv' @('run', 'python', '-m', 'fieldlab.start'))) { throw 'fieldlab.start' }
    }
    Invoke-Step $Msg.StepTex { Install-Tex }
    Invoke-Step $Msg.StepCheck {
        if (-not (Invoke-Quiet 'uv' @('run', 'python', '-m', 'fieldlab.doctor', '--viz'))) { throw 'fieldlab.doctor' }
        if (-not (Test-Drawing)) { throw 'fieldlab.viz.hello' }
    }

    Write-Host ''
    Write-Host $Msg.Done -ForegroundColor Green
    Write-Host ''
    Write-Host $Msg.Next
    Write-Host ''
    Write-Host "    cd `"$Project`""
    Write-Host '    uv run my_problem.py'
    Write-Host ''
    Write-Host $Msg.VsCode
    $global:LASTEXITCODE = 0
} catch {
    Write-Host ''
    Write-Host "$($Msg.Failed) $script:Step" -ForegroundColor Red
    if (Test-Path $script:LogFile) {
        Write-Host '----------------------------------------'
        Get-Content $script:LogFile -Tail 15 -Encoding UTF8 | ForEach-Object { Write-Host $_ }
        Write-Host '----------------------------------------'
        Write-Host "$($Msg.Log) $script:LogFile"
    }
    Write-Host $_.Exception.Message
    Write-Host $Msg.Retry
    $global:LASTEXITCODE = 1
} finally {
    [Console]::OutputEncoding = $oldEncoding
    Set-Location $startFolder
}
} @args

# As a file, report the result to install.bat; under "irm | iex", "exit" would close the window.
if ($PSScriptRoot) { exit $global:LASTEXITCODE }
