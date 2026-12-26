#!/usr/bin/env python3
"""Portable path resolution for Knight Group operational helper scripts.

Resolves external sibling checkouts (Handyman Ticket Manager, Vendor Info,
KnightLogics Growth System MainSite / OutreachEngine) without hardcoding drive
letters inside individual ops scripts.

Resolution order for each root:
1. Explicit CLI override (`--htm-root`, `--vendor-info`, `--outreach-root`,
   `--env-file`, etc.) — fails closed if missing or wrong type.
2. Environment variables (`KG_*` primary, then legacy alias) — fails closed if
   explicitly set to a missing or invalid path.
3. Auto-detection relative to repository ancestors (handles C:\\KnightApps,
   E:\\, worktrees, and POSIX sibling checkouts), followed on Windows by
   standard C:\\KnightApps (preferred) and E:\\ (legacy) fallback roots.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from pathlib import Path

HTM_ENV_VARS: tuple[str, ...] = ("KG_HTM_ROOT", "HTM_ROOT")
HTM_DIR_NAMES: tuple[str, ...] = ("HandymanTicketManager", "Handyman Ticket Manager")
HTM_MARKER_REL = Path("ticket_manager")

VENDOR_INFO_ENV_VARS: tuple[str, ...] = ("KG_VENDOR_INFO_DIR", "VENDOR_INFO_DIR")
VENDOR_INFO_SUBDIR = "Vendor Info"

GROWTH_ENV_VARS: tuple[str, ...] = ("KG_GROWTH_ROOT", "KNIGHTLOGICS_GROWTH_ROOT")
GROWTH_DIR_NAME = "KnightLogics-Growth-System"

MAINSITE_ENV_VARS: tuple[str, ...] = ("KG_MAINSITE_ROOT", "KL_MAINSITE_ROOT")
MAINSITE_REL_PARTS: tuple[str, ...] = ("MainSite",)
MAINSITE_MARKER_REL = Path("scripts") / "gsc_api.py"

OUTREACH_ENV_VARS: tuple[str, ...] = ("KG_OUTREACH_ROOT", "OUTREACH_ROOT")
OUTREACH_REL_PARTS: tuple[str, ...] = ("CRM", "OutreachEngine")
OUTREACH_MARKER_REL = Path("serp_intel.py")

SERPER_ENV_FILE_VARS: tuple[str, ...] = ("KG_SERPER_ENV_FILE", "KG_OUTREACH_ENV")


def _expand_path(raw: str | Path) -> Path:
    return Path(os.path.expandvars(str(raw).strip())).expanduser()


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _safe_is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def _dedupe_paths(paths: Iterable[Path]) -> list[Path]:
    seen: set[str] = set()
    unique: list[Path] = []
    for path in paths:
        key = os.path.normcase(os.path.normpath(str(path)))
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _workspace_roots(
    repo_root: Path,
    *,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> list[Path]:
    try:
        resolved_root = Path(repo_root).resolve()
    except OSError:
        resolved_root = Path(repo_root)

    roots: list[Path] = [resolved_root, *resolved_root.parents]
    windows_host = (os.name == "nt") if is_windows is None else is_windows
    if include_platform_defaults and windows_host:
        roots.append(Path("C:/KnightApps"))
        roots.append(Path("E:/"))
    return _dedupe_paths(roots)


def _first_env(environ: Mapping[str, str], names: tuple[str, ...]) -> tuple[str, str] | None:
    for var_name in names:
        raw = (environ.get(var_name) or "").strip()
        if raw:
            return var_name, raw
    return None


def iter_htm_candidates(
    repo_root: Path,
    *,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> list[Path]:
    """Return ordered auto-detection candidate roots for Handyman Ticket Manager."""
    candidates: list[Path] = []
    for base in _workspace_roots(
        repo_root,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    ):
        for dir_name in HTM_DIR_NAMES:
            candidates.append(base / dir_name)
    return _dedupe_paths(candidates)


def resolve_htm_root(
    *,
    cli_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    require_ticket_manager_pkg: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> Path | None:
    """Resolve the Handyman Ticket Manager root via CLI, env vars, or auto-detection."""
    if cli_root is not None and str(cli_root).strip():
        candidate = _expand_path(cli_root)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --htm-root does not exist or is not a directory: {candidate}"
        )

    environ = os.environ if env is None else env
    env_hit = _first_env(environ, HTM_ENV_VARS)
    if env_hit is not None:
        var_name, raw = env_hit
        candidate = _expand_path(raw)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} points to a missing directory: {candidate}"
        )

    effective_repo = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
    candidates = iter_htm_candidates(
        effective_repo,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    for candidate in candidates:
        if not _safe_is_dir(candidate):
            continue
        if require_ticket_manager_pkg and not _safe_is_dir(candidate / HTM_MARKER_REL):
            continue
        return candidate

    if not required:
        return None

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Unable to locate Handyman Ticket Manager root. "
        "Set KG_HTM_ROOT (or HTM_ROOT) or pass --htm-root <path>. "
        f"Searched: {searched}"
    )


def iter_vendor_info_candidates(
    repo_root: Path,
    *,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> list[Path]:
    """Return ordered auto-detection candidates for the Vendor Info directory."""
    htm_candidates = iter_htm_candidates(
        repo_root,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    return _dedupe_paths(candidate / VENDOR_INFO_SUBDIR for candidate in htm_candidates)


def resolve_vendor_info_dir(
    *,
    cli_dir: str | Path | None = None,
    cli_htm_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> Path | None:
    """Resolve the Vendor Info source directory via CLI, env vars, HTM root, or auto-detect."""
    if cli_dir is not None and str(cli_dir).strip():
        candidate = _expand_path(cli_dir)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --vendor-info does not exist or is not a directory: {candidate}"
        )

    environ = os.environ if env is None else env
    env_hit = _first_env(environ, VENDOR_INFO_ENV_VARS)
    if env_hit is not None:
        var_name, raw = env_hit
        candidate = _expand_path(raw)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} points to a missing directory: {candidate}"
        )

    if cli_htm_root is not None and str(cli_htm_root).strip():
        htm_dir = resolve_htm_root(
            cli_root=cli_htm_root,
            env=environ,
            repo_root=repo_root,
            required=True,
            require_ticket_manager_pkg=False,
            include_platform_defaults=include_platform_defaults,
            is_windows=is_windows,
        )
        assert htm_dir is not None
        candidate = htm_dir / VENDOR_INFO_SUBDIR
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --htm-root does not contain '{VENDOR_INFO_SUBDIR}': {candidate}"
        )

    htm_env_hit = _first_env(environ, HTM_ENV_VARS)
    if htm_env_hit is not None:
        var_name, raw = htm_env_hit
        htm_dir = _expand_path(raw)
        if not _safe_is_dir(htm_dir):
            raise FileNotFoundError(
                f"Environment variable {var_name} points to a missing directory: {htm_dir}"
            )
        candidate = htm_dir / VENDOR_INFO_SUBDIR
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} does not contain '{VENDOR_INFO_SUBDIR}': {candidate}"
        )

    effective_repo = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
    candidates = iter_vendor_info_candidates(
        effective_repo,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    for candidate in candidates:
        if _safe_is_dir(candidate):
            return candidate

    if not required:
        return None

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Unable to locate Vendor Info directory. "
        "Set KG_VENDOR_INFO_DIR (or KG_HTM_ROOT / HTM_ROOT), "
        "pass --vendor-info <path> (or --htm-root <path>), "
        "or pass --readme-only when Vendor Info is not needed. "
        f"Searched: {searched}"
    )


def iter_mainsite_candidates(
    repo_root: Path,
    *,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> list[Path]:
    """Return ordered auto-detection candidates for KnightLogics-Growth-System/MainSite."""
    candidates: list[Path] = []
    for base in _workspace_roots(
        repo_root,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    ):
        candidates.append(base.joinpath(GROWTH_DIR_NAME, *MAINSITE_REL_PARTS))
    return _dedupe_paths(candidates)


def resolve_mainsite_root(
    *,
    cli_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> Path | None:
    """Resolve KnightLogics-Growth-System/MainSite via CLI, env vars, or auto-detection."""
    if cli_root is not None and str(cli_root).strip():
        candidate = _expand_path(cli_root)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --mainsite-root does not exist or is not a directory: {candidate}"
        )

    environ = os.environ if env is None else env
    env_hit = _first_env(environ, MAINSITE_ENV_VARS)
    if env_hit is not None:
        var_name, raw = env_hit
        candidate = _expand_path(raw)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} points to a missing directory: {candidate}"
        )

    growth_hit = _first_env(environ, GROWTH_ENV_VARS)
    if growth_hit is not None:
        var_name, raw = growth_hit
        candidate = _expand_path(raw).joinpath(*MAINSITE_REL_PARTS)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} does not contain MainSite: {candidate}"
        )

    effective_repo = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
    candidates = iter_mainsite_candidates(
        effective_repo,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    for candidate in candidates:
        if _safe_is_dir(candidate) and _safe_is_file(candidate / MAINSITE_MARKER_REL):
            return candidate

    if not required:
        return None

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Unable to locate KnightLogics MainSite directory. "
        "Set KG_MAINSITE_ROOT (or KG_GROWTH_ROOT). "
        f"Searched: {searched}"
    )


def iter_outreach_candidates(
    repo_root: Path,
    *,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> list[Path]:
    """Return ordered auto-detection candidates for KnightLogics-Growth-System/CRM/OutreachEngine."""
    candidates: list[Path] = []
    for base in _workspace_roots(
        repo_root,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    ):
        candidates.append(base.joinpath(GROWTH_DIR_NAME, *OUTREACH_REL_PARTS))
    return _dedupe_paths(candidates)


def resolve_outreach_root(
    *,
    cli_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> Path | None:
    """Resolve KnightLogics OutreachEngine root via CLI, env vars, or auto-detection."""
    if cli_root is not None and str(cli_root).strip():
        candidate = _expand_path(cli_root)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --outreach-root does not exist or is not a directory: {candidate}"
        )

    environ = os.environ if env is None else env
    env_hit = _first_env(environ, OUTREACH_ENV_VARS)
    if env_hit is not None:
        var_name, raw = env_hit
        candidate = _expand_path(raw)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} points to a missing directory: {candidate}"
        )

    growth_hit = _first_env(environ, GROWTH_ENV_VARS)
    if growth_hit is not None:
        var_name, raw = growth_hit
        candidate = _expand_path(raw).joinpath(*OUTREACH_REL_PARTS)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} does not contain CRM/OutreachEngine: {candidate}"
        )

    effective_repo = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
    candidates = iter_outreach_candidates(
        effective_repo,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    for candidate in candidates:
        if _safe_is_dir(candidate) and (
            _safe_is_file(candidate / OUTREACH_MARKER_REL) or _safe_is_file(candidate / ".env")
        ):
            return candidate

    if not required:
        return None

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Unable to locate OutreachEngine root. "
        "Set KG_OUTREACH_ROOT (or KG_GROWTH_ROOT) or pass --outreach-root <path>. "
        f"Searched: {searched}"
    )


def resolve_outreach_env_file(
    *,
    cli_env_file: str | Path | None = None,
    cli_outreach_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> Path | None:
    """Resolve OutreachEngine .env file via CLI, env vars, Outreach root, or auto-detect."""
    if cli_env_file is not None and str(cli_env_file).strip():
        candidate = _expand_path(cli_env_file)
        if _safe_is_file(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --env-file does not exist or is not a file: {candidate}"
        )

    environ = os.environ if env is None else env
    env_hit = _first_env(environ, SERPER_ENV_FILE_VARS)
    if env_hit is not None:
        var_name, raw = env_hit
        candidate = _expand_path(raw)
        if _safe_is_file(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} points to a missing file: {candidate}"
        )

    if cli_outreach_root is not None and str(cli_outreach_root).strip():
        outreach_dir = resolve_outreach_root(
            cli_root=cli_outreach_root,
            env=environ,
            repo_root=repo_root,
            required=True,
            include_platform_defaults=include_platform_defaults,
            is_windows=is_windows,
        )
        assert outreach_dir is not None
        candidate = outreach_dir / ".env"
        if _safe_is_file(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --outreach-root does not contain .env: {candidate}"
        )

    outreach_env_hit = _first_env(environ, OUTREACH_ENV_VARS)
    if outreach_env_hit is not None:
        var_name, raw = outreach_env_hit
        outreach_dir = _expand_path(raw)
        if not _safe_is_dir(outreach_dir):
            raise FileNotFoundError(
                f"Environment variable {var_name} points to a missing directory: {outreach_dir}"
            )
        candidate = outreach_dir / ".env"
        if _safe_is_file(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} does not contain .env: {candidate}"
        )

    growth_hit = _first_env(environ, GROWTH_ENV_VARS)
    if growth_hit is not None:
        var_name, raw = growth_hit
        candidate = _expand_path(raw).joinpath(*OUTREACH_REL_PARTS, ".env")
        if _safe_is_file(candidate):
            return candidate
        raise FileNotFoundError(
            f"Environment variable {var_name} does not contain CRM/OutreachEngine/.env: {candidate}"
        )

    effective_repo = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
    candidates = [
        outreach_dir / ".env"
        for outreach_dir in iter_outreach_candidates(
            effective_repo,
            include_platform_defaults=include_platform_defaults,
            is_windows=is_windows,
        )
    ]
    for candidate in candidates:
        if _safe_is_file(candidate):
            return candidate

    if not required:
        return None

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Unable to locate Serper .env file. "
        "Set SERPER_API_KEY directly, set KG_SERPER_ENV_FILE (or KG_OUTREACH_ROOT / KG_GROWTH_ROOT), "
        "or pass --env-file <path>. "
        f"Searched: {searched}"
    )
