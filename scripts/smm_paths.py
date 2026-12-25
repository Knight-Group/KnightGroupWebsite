#!/usr/bin/env python3
"""Portable Social-Media-Manager path resolution for Knight Group publish scripts.

Resolution order:
1. Explicit CLI override (`--smm-root`) — fails closed if missing/non-directory.
2. Environment variables (`KG_SMM_ROOT`, then `SMM_ROOT`) — fails closed if set
   to a missing/non-directory path.
3. Auto-detection relative to repository ancestors (handles C:\\KnightApps,
   E:\\, worktrees, and POSIX sibling checkouts), followed on Windows by
   standard C:\\KnightApps and E:\\ fallback roots. Auto-detected candidates
   must contain the `scheduled_brand_posting` directory marker.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

SMM_ENV_VARS: tuple[str, ...] = ("KG_SMM_ROOT", "SMM_ROOT")
SMM_RELATIVE_PARTS: tuple[str, ...] = (
    "KnightLogics-Growth-System",
    "Social",
    "Social-Media-Manager",
)
SMM_MARKER_REL = Path("scheduled_brand_posting")
DRIVE_UPLOAD_REL = SMM_MARKER_REL / "drive" / "upload_to_gallery.py"
KG_MEDIA_LIB_REL = SMM_MARKER_REL / "media_library" / "kg"


@dataclass(frozen=True)
class SmmPaths:
    root: Path
    drive_upload: Path
    kg_media_lib: Path


def _expand_path(raw: str | Path) -> Path:
    return Path(os.path.expandvars(str(raw).strip())).expanduser()


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _looks_like_smm_root(path: Path) -> bool:
    return _safe_is_dir(path) and _safe_is_dir(path / SMM_MARKER_REL)


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    unique: list[Path] = []
    for path in paths:
        key = os.path.normcase(os.path.normpath(str(path)))
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def iter_smm_candidates(
    repo_root: Path,
    *,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> list[Path]:
    """Return ordered auto-detection candidate roots for Social-Media-Manager."""
    try:
        resolved_root = Path(repo_root).resolve()
    except OSError:
        resolved_root = Path(repo_root)

    candidates: list[Path] = []
    for ancestor in (resolved_root, *resolved_root.parents):
        candidates.append(ancestor.joinpath(*SMM_RELATIVE_PARTS))

    windows_host = (os.name == "nt") if is_windows is None else is_windows
    if include_platform_defaults and windows_host:
        candidates.append(Path("C:/KnightApps").joinpath(*SMM_RELATIVE_PARTS))
        candidates.append(Path("E:/").joinpath(*SMM_RELATIVE_PARTS))

    return _dedupe_paths(candidates)


def resolve_smm_root(
    *,
    cli_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> Path | None:
    """Resolve the Social-Media-Manager root via CLI, env vars, or auto-detection."""
    if cli_root is not None and str(cli_root).strip():
        candidate = _expand_path(cli_root)
        if _safe_is_dir(candidate):
            return candidate
        raise FileNotFoundError(
            f"Configured --smm-root does not exist or is not a directory: {candidate}"
        )

    environ = os.environ if env is None else env
    for var_name in SMM_ENV_VARS:
        raw = (environ.get(var_name) or "").strip()
        if raw:
            candidate = _expand_path(raw)
            if _safe_is_dir(candidate):
                return candidate
            raise FileNotFoundError(
                f"Environment variable {var_name} points to a missing directory: {candidate}"
            )

    effective_repo = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
    candidates = iter_smm_candidates(
        effective_repo,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    for candidate in candidates:
        if _looks_like_smm_root(candidate):
            return candidate

    if not required:
        return None

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Unable to locate Social-Media-Manager root. "
        "Set KG_SMM_ROOT (or SMM_ROOT), pass --smm-root <path>, "
        "or pass --skip-drive --skip-media-lib when running without SMM. "
        f"Searched: {searched}"
    )


def build_smm_paths(smm_root: Path) -> SmmPaths:
    root = Path(smm_root)
    return SmmPaths(
        root=root,
        drive_upload=root / DRIVE_UPLOAD_REL,
        kg_media_lib=root / KG_MEDIA_LIB_REL,
    )


def resolve_smm_paths(
    *,
    cli_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
    required: bool = True,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> SmmPaths | None:
    smm_root = resolve_smm_root(
        cli_root=cli_root,
        env=env,
        repo_root=repo_root,
        required=required,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    if smm_root is None:
        return None
    return build_smm_paths(smm_root)


def resolve_publish_smm_paths(
    *,
    cli_root: str | Path | None,
    repo_root: Path,
    need_drive: bool,
    need_media_lib: bool,
    smm_root_override: Path | None = None,
    drive_upload_override: Path | None = None,
    media_lib_override: Path | None = None,
    env: Mapping[str, str] | None = None,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> tuple[Path | None, Path | None]:
    """Return (drive_upload, kg_media_lib) honoring CLI, module overrides, env vars, and auto-detect."""
    if cli_root is not None and str(cli_root).strip():
        smm = resolve_smm_paths(
            cli_root=cli_root,
            env=env,
            repo_root=repo_root,
            required=True,
            include_platform_defaults=include_platform_defaults,
            is_windows=is_windows,
        )
        assert smm is not None
        return smm.drive_upload, smm.kg_media_lib

    drive_upload = drive_upload_override
    media_lib = media_lib_override
    if smm_root_override is not None:
        smm_from_override = build_smm_paths(smm_root_override)
        if drive_upload is None:
            drive_upload = smm_from_override.drive_upload
        if media_lib is None:
            media_lib = smm_from_override.kg_media_lib

    missing_required = (need_drive and drive_upload is None) or (
        need_media_lib and media_lib is None
    )
    if missing_required:
        smm = resolve_smm_paths(
            env=env,
            repo_root=repo_root,
            required=True,
            include_platform_defaults=include_platform_defaults,
            is_windows=is_windows,
        )
        assert smm is not None
        if drive_upload is None:
            drive_upload = smm.drive_upload
        if media_lib is None:
            media_lib = smm.kg_media_lib

    return drive_upload, media_lib
