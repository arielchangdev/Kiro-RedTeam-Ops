# Configuration validation and repair script for Red Team Automation (PowerShell)
# This script provides a simple interface to validate and repair system configurations.

param(
    [Parameter(Position=0)]
    [string]$Command = "validate",
    
    [Parameter()]
    [string]$Output,
    
    [Parameter()]
    [switch]$Yes,
    
    [Parameter()]
    [string]$Description,
    
    [Parameter()]
    [string]$BackupPath
)

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

# Set Python path
$env:PYTHONPATH = "$ProjectRoot\src"

# Build command arguments
$Args = @($Command)

switch ($Command) {
    "validate" {
        if ($Output) {
            $Args += "--output", $Output
        }
    }
    "repair" {
        if ($Yes) {
            $Args += "--yes"
        }
    }
    "backup" {
        if ($Description) {
            $Args += "--description", $Description
        }
    }
    "restore" {
        if ($BackupPath) {
            $Args += $BackupPath
        } else {
            Write-Error "BackupPath parameter is required for restore command"
            exit 1
        }
    }
}

# Execute Python script
try {
    & python "$ProjectRoot\scripts\config-validator.py" @Args
} catch {
    Write-Error "Failed to execute configuration validator: $_"
    exit 1
}

# Examples of usage:
# .\config-validator.ps1 validate
# .\config-validator.ps1 validate -Output "report.json"
# .\config-validator.ps1 repair
# .\config-validator.ps1 repair -Yes
# .\config-validator.ps1 backup -Description "Before update"
# .\config-validator.ps1 restore -BackupPath "backup_file.backup"
# .\config-validator.ps1 list-backups