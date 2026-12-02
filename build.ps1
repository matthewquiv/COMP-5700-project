param([string]$Python = "python")

$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    & $Python -m PyInstaller --noconfirm --clean --onefile --name COMP-5700-project `
        --add-data 'pipeline.py:.' `
        --add-data 'task1/extractor.py:task1' `
        --add-data 'task1/PROMPT.md:task1' `
        --add-data 'task2/comparator.py:task2' `
        --add-data 'task3/executor.py:task3' `
        launch.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}

