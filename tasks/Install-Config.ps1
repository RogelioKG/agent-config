#Requires -Version 7
<#
.SYNOPSIS
Links ~\.agents and ~\.claude to this repo with directory junctions.

.DESCRIPTION
Windows counterpart of `stow .` on Linux, meant for a fresh machine.
Requires Developer Mode and a clone made with `-c core.symlinks=true`,
so that .claude\skills is checked out as a symlink to ..\.agents\skills.
#>

$ErrorActionPreference = 'Stop'

$Repo = Split-Path $PSScriptRoot -Parent

if ((Get-Item "$Repo\.claude\skills" -Force).LinkType -ne 'SymbolicLink') {
    throw '.claude\skills is not a symlink; enable Developer Mode and clone with -c core.symlinks=true'
}

foreach ($name in '.agents', '.claude') {
    New-Item -ItemType Junction -Path "$HOME\$name" -Target "$Repo\$name" | Out-Null
    Write-Host "link  ~\$name -> $Repo\$name"
}

# MCP servers used by agents (re-runnable: --force reinstalls)
uv tool install --force --editable "$Repo\mcp\notion-kit"
if ($LASTEXITCODE -ne 0) { throw 'uv tool install failed for mcp\notion-kit' }
