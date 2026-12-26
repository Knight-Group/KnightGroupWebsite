# Shared portable path resolution helpers for Knight Group PowerShell ops scripts.
# Dot-source this file: . (Join-Path $PSScriptRoot "Resolve-OpsPaths.ps1")

function Get-KgWorkspaceRoots {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SiteRoot,
        [switch]$NoPlatformDefaults
    )

    $roots = New-Object System.Collections.Generic.List[string]
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)

    $addRoot = {
        param([string]$Candidate)
        if ([string]::IsNullOrWhiteSpace($Candidate)) { return }
        $normalized = $Candidate.TrimEnd('\', '/')
        if ($normalized -match '^[A-Za-z]:$') {
            $normalized = "$normalized\"
        }
        if ($seen.Add($normalized)) {
            $roots.Add($normalized)
        }
    }

    $current = $SiteRoot
    try {
        $current = [System.IO.Path]::GetFullPath($SiteRoot)
    }
    catch {
        $current = $SiteRoot
    }

    while (-not [string]::IsNullOrWhiteSpace($current)) {
        & $addRoot $current
        $parent = Split-Path -Parent $current
        if ([string]::IsNullOrWhiteSpace($parent) -or $parent -eq $current) {
            break
        }
        $current = $parent
    }

    if (-not $NoPlatformDefaults) {
        & $addRoot "C:\KnightApps"
        & $addRoot "E:\"
    }

    return $roots.ToArray()
}

function Resolve-KgMainSiteRoot {
    param(
        [string]$ExplicitRoot,
        [Parameter(Mandatory = $true)]
        [string]$SiteRoot,
        [switch]$NoPlatformDefaults
    )

    if (-not [string]::IsNullOrWhiteSpace($ExplicitRoot)) {
        if (Test-Path -LiteralPath $ExplicitRoot -PathType Container) {
            return (Resolve-Path -LiteralPath $ExplicitRoot).Path
        }
        throw "Configured -MainSiteRoot does not exist or is not a directory: $ExplicitRoot"
    }

    foreach ($varName in @("KG_MAINSITE_ROOT", "KL_MAINSITE_ROOT")) {
        $raw = [Environment]::GetEnvironmentVariable($varName)
        if (-not [string]::IsNullOrWhiteSpace($raw)) {
            $trimmed = $raw.Trim()
            if (Test-Path -LiteralPath $trimmed -PathType Container) {
                return (Resolve-Path -LiteralPath $trimmed).Path
            }
            throw "Environment variable $varName points to a missing directory: $trimmed"
        }
    }

    foreach ($varName in @("KG_GROWTH_ROOT", "KNIGHTLOGICS_GROWTH_ROOT")) {
        $raw = [Environment]::GetEnvironmentVariable($varName)
        if (-not [string]::IsNullOrWhiteSpace($raw)) {
            $candidate = Join-Path $raw.Trim() "MainSite"
            if (Test-Path -LiteralPath $candidate -PathType Container) {
                return (Resolve-Path -LiteralPath $candidate).Path
            }
            throw "Environment variable $varName does not contain MainSite: $candidate"
        }
    }

    $searched = New-Object System.Collections.Generic.List[string]
    foreach ($base in (Get-KgWorkspaceRoots -SiteRoot $SiteRoot -NoPlatformDefaults:$NoPlatformDefaults)) {
        $candidate = Join-Path (Join-Path $base "KnightLogics-Growth-System") "MainSite"
        $searched.Add($candidate)
        $marker = Join-Path $candidate "scripts\gsc_api.py"
        if ((Test-Path -LiteralPath $candidate -PathType Container) -and (Test-Path -LiteralPath $marker -PathType Leaf)) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }

    throw "Unable to locate KnightLogics MainSite directory. Set KG_MAINSITE_ROOT (or KG_GROWTH_ROOT) or pass -MainSiteRoot <path>. Searched: $($searched -join ', ')"
}

function Resolve-KgOutreachRoot {
    param(
        [string]$ExplicitRoot,
        [Parameter(Mandatory = $true)]
        [string]$SiteRoot,
        [switch]$Optional,
        [switch]$NoPlatformDefaults
    )

    if (-not [string]::IsNullOrWhiteSpace($ExplicitRoot)) {
        if (Test-Path -LiteralPath $ExplicitRoot -PathType Container) {
            return (Resolve-Path -LiteralPath $ExplicitRoot).Path
        }
        throw "Configured -OutreachRoot does not exist or is not a directory: $ExplicitRoot"
    }

    foreach ($varName in @("KG_OUTREACH_ROOT", "OUTREACH_ROOT")) {
        $raw = [Environment]::GetEnvironmentVariable($varName)
        if (-not [string]::IsNullOrWhiteSpace($raw)) {
            $trimmed = $raw.Trim()
            if (Test-Path -LiteralPath $trimmed -PathType Container) {
                return (Resolve-Path -LiteralPath $trimmed).Path
            }
            throw "Environment variable $varName points to a missing directory: $trimmed"
        }
    }

    foreach ($varName in @("KG_GROWTH_ROOT", "KNIGHTLOGICS_GROWTH_ROOT")) {
        $raw = [Environment]::GetEnvironmentVariable($varName)
        if (-not [string]::IsNullOrWhiteSpace($raw)) {
            $candidate = Join-Path $raw.Trim() "CRM\OutreachEngine"
            if (Test-Path -LiteralPath $candidate -PathType Container) {
                return (Resolve-Path -LiteralPath $candidate).Path
            }
            throw "Environment variable $varName does not contain CRM\OutreachEngine: $candidate"
        }
    }

    $searched = New-Object System.Collections.Generic.List[string]
    foreach ($base in (Get-KgWorkspaceRoots -SiteRoot $SiteRoot -NoPlatformDefaults:$NoPlatformDefaults)) {
        $candidate = Join-Path (Join-Path $base "KnightLogics-Growth-System") "CRM\OutreachEngine"
        $searched.Add($candidate)
        $marker = Join-Path $candidate "serp_intel.py"
        if ((Test-Path -LiteralPath $candidate -PathType Container) -and (Test-Path -LiteralPath $marker -PathType Leaf)) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }

    if ($Optional) {
        return $null
    }

    throw "Unable to locate OutreachEngine directory. Set KG_OUTREACH_ROOT (or KG_GROWTH_ROOT) or pass -OutreachRoot <path>. Searched: $($searched -join ', ')"
}
