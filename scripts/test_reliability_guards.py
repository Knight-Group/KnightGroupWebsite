#!/usr/bin/env python3
"""Unit tests for reliability guards, fail-closed checks, atomic JSON I/O, and Windows subprocess hygiene."""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import io_guards  # noqa: E402
import ops_paths  # noqa: E402
import schema_graph  # noqa: E402
import smm_paths  # noqa: E402
from seo_page_data import NICHE_SERVICES, TRUST_PAGES  # noqa: E402
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree as ET


def _load_script(filename: str, module_name: str):
    path = SCRIPT_DIR / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AtomicIoTests(unittest.TestCase):
    def test_atomic_write_json_replaces_without_temp_residue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "manifest.json"
            target.write_text('{"old": true}\n', encoding="utf-8")

            io_guards.atomic_write_json(target, {"new": 42}, indent=2)

            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"new": 42})
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["manifest.json"])

    def test_atomic_write_json_preserves_target_on_serialization_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "state.json"
            target.write_text('{"keep": 1}\n', encoding="utf-8")

            with self.assertRaises(TypeError):
                io_guards.atomic_write_json(target, {"bad": {1, 2, 3}})

            self.assertEqual(target.read_text(encoding="utf-8"), '{"keep": 1}\n')
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["state.json"])

    def test_atomic_write_text_cleans_up_temp_on_replace_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "page.html"
            target.write_text("original", encoding="utf-8")

            with mock.patch("io_guards.os.replace", side_effect=OSError("simulated replace error")):
                with self.assertRaises(OSError):
                    io_guards.atomic_write_text(target, "updated")

            self.assertEqual(target.read_text(encoding="utf-8"), "original")
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["page.html"])

    def test_atomic_write_bytes_replaces_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sitemap.xml"
            target.write_bytes(b"old")

            io_guards.atomic_write_bytes(target, b"<?xml version='1.0' encoding='UTF-8'?>\n<urlset />")

            self.assertIn(b"<urlset />", target.read_bytes())
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["sitemap.xml"])


class BuildSitemapGuardTests(unittest.TestCase):
    def test_load_state_returns_empty_when_missing(self) -> None:
        mod = _load_script("build-sitemap.py", "test_build_sitemap_missing")
        with tempfile.TemporaryDirectory() as tmp:
            mod.LASTMOD_STATE = Path(tmp) / "missing.json"
            mod._state = None
            self.assertEqual(mod._load_state(), {})

    def test_load_state_fails_closed_on_corrupt_json(self) -> None:
        mod = _load_script("build-sitemap.py", "test_build_sitemap_corrupt")
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "sitemap-lastmod.json"
            state_path.write_text("{corrupt json", encoding="utf-8")
            mod.LASTMOD_STATE = state_path
            mod._state = None
            with self.assertRaises(RuntimeError):
                mod._load_state()

    def test_load_state_fails_closed_on_non_dict_json(self) -> None:
        mod = _load_script("build-sitemap.py", "test_build_sitemap_list")
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "sitemap-lastmod.json"
            state_path.write_text("[]", encoding="utf-8")
            mod.LASTMOD_STATE = state_path
            mod._state = None
            with self.assertRaises(RuntimeError):
                mod._load_state()

    def test_main_fails_closed_on_missing_or_empty_manifest(self) -> None:
        mod = _load_script("build-sitemap.py", "test_build_sitemap_manifest")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mod.MANIFEST = tmp_dir / "missing-manifest.json"
            mod.SITEMAP = tmp_dir / "sitemap.xml"
            mod.LASTMOD_STATE = tmp_dir / "sitemap-lastmod.json"
            mod._state = None
            with self.assertRaises(SystemExit):
                mod.main()
            self.assertFalse(mod.SITEMAP.exists())

            mod.MANIFEST.write_text('{"pages": []}', encoding="utf-8")
            with self.assertRaises(SystemExit):
                mod.main()
            self.assertFalse(mod.SITEMAP.exists())

    def test_main_writes_sitemap_and_state_atomically_and_idempotently(self) -> None:
        mod = _load_script("build-sitemap.py", "test_build_sitemap_idempotent")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            (tmp_dir / "index.html").write_text("<html><body>Home</body></html>\n", encoding="utf-8")
            (tmp_dir / "custom-page.html").write_text("<html><body>Custom</body></html>\n", encoding="utf-8")
            seo_dir = tmp_dir / "seo"
            seo_dir.mkdir()
            manifest_path = seo_dir / "page-manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "pages": [
                            {
                                "path": "custom-page.html",
                                "canonical": "https://www.knightgroup.com/custom-page",
                                "priority": "0.80",
                                "indexable": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            mod.ROOT = tmp_dir
            mod.MANIFEST = manifest_path
            mod.SITEMAP = tmp_dir / "sitemap.xml"
            mod.LASTMOD_STATE = seo_dir / "sitemap-lastmod.json"
            mod._state = None
            mod._state_dirty = False
            mod._git_ok = False

            self.assertEqual(mod.main(), 0)
            first_xml = mod.SITEMAP.read_bytes()
            first_state = mod.LASTMOD_STATE.read_bytes()
            self.assertTrue(first_xml.startswith(b"<?xml version='1.0' encoding='UTF-8'?>"))
            self.assertIn(b"https://www.knightgroup.com/custom-page", first_xml)

            mod._state = None
            mod._state_dirty = False
            self.assertEqual(mod.main(), 0)
            self.assertEqual(mod.SITEMAP.read_bytes(), first_xml)
            self.assertEqual(mod.LASTMOD_STATE.read_bytes(), first_state)
            self.assertEqual([p.name for p in seo_dir.iterdir() if p.suffix == ".tmp"], [])
            self.assertEqual([p.name for p in tmp_dir.iterdir() if p.suffix == ".tmp"], [])


class SyncGalleryHubGuardTests(unittest.TestCase):
    def test_load_manifest_titles_fails_closed_on_corrupt_manifest(self) -> None:
        mod = _load_script("sync-gallery-hub.py", "test_sync_gallery_hub")
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "gallery-manifest.json"
            mod.MANIFEST_JSON = manifest
            self.assertEqual(mod.load_manifest_titles(), {})

            manifest.write_text("{broken", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                mod.load_manifest_titles()

            manifest.write_text('{"groups": "not-a-list"}', encoding="utf-8")
            with self.assertRaises(RuntimeError):
                mod.load_manifest_titles()

            manifest.write_text(
                json.dumps({"groups": [{"id": "fence-job", "title": "Fence repair"}]}),
                encoding="utf-8",
            )
            self.assertEqual(mod.load_manifest_titles(), {"fence-job": "Fence repair"})

    def test_sync_and_check_roundtrip_preserves_hand_added_block_and_is_idempotent(self) -> None:
        mod = _load_script("sync-gallery-hub.py", "test_sync_gallery_hub_roundtrip")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            gallery_dir = tmp_dir / "gallery"
            gallery_dir.mkdir()
            (gallery_dir / "static-linked-job.html").write_text(
                "<html><head><title>Static Job | Knight Group</title></head></html>\n",
                encoding="utf-8",
            )
            (gallery_dir / "new-dispatch-job-a1b2c3d-before-after.html").write_text(
                "<html><head><title>Fallback Title | Knight Group</title></head></html>\n",
                encoding="utf-8",
            )
            (gallery_dir / "title-only-job-7654321-before-after.html").write_text(
                "<html><head><title>Porch rail repair &amp; stain | Knight Group</title></head></html>\n",
                encoding="utf-8",
            )

            manifest = tmp_dir / "gallery-manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "groups": [
                            {
                                "id": "new-dispatch-job-a1b2c3d-before-after",
                                "title": "Kitchen Cabinet & Hinge Alignment",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            hand_added = (
                "                <!-- KGWG hand-added 2026-10-31 -->\n"
                '                <li><a href="/gallery/static-linked-job">Static Job</a></li>\n'
                "                <!-- /KGWG hand-added -->"
            )
            galleries_html = tmp_dir / "galleries.html"
            galleries_html.write_text(
                "<!DOCTYPE html><html><body><ul>\n"
                f"{hand_added}\n"
                "</ul>\n"
                '<img id="gallery-lightbox-img" alt="Project photo">\n'
                "</body></html>\n",
                encoding="utf-8",
            )

            mod.GALLERY_DIR = gallery_dir
            mod.MANIFEST_JSON = manifest
            mod.GALLERIES_HTML = galleries_html

            with mock.patch.object(sys, "argv", ["sync-gallery-hub.py", "--check"]):
                self.assertEqual(mod.main(), 1)

            with mock.patch.object(sys, "argv", ["sync-gallery-hub.py"]):
                self.assertEqual(mod.main(), 0)

            synced = galleries_html.read_text(encoding="utf-8")
            self.assertIn(hand_added, synced)
            self.assertIn(
                f"{mod.KGWG_END_MARKER}\n                {mod.BEGIN_MARKER}\n",
                synced,
            )
            self.assertIn(
                '<li><a href="/gallery/new-dispatch-job-a1b2c3d-before-after">Kitchen Cabinet &amp; Hinge Alignment</a></li>',
                synced,
            )
            self.assertIn(
                '<li><a href="/gallery/title-only-job-7654321-before-after">Porch rail repair &amp; stain</a></li>',
                synced,
            )
            self.assertEqual(synced.count("/gallery/static-linked-job"), 1)
            self.assertIn(f'src="{mod.TRANSPARENT_GIF}"', synced)
            self.assertEqual([p.name for p in tmp_dir.iterdir() if p.suffix == ".tmp"], [])

            with mock.patch.object(sys, "argv", ["sync-gallery-hub.py", "--check"]):
                self.assertEqual(mod.main(), 0)

            with mock.patch.object(sys, "argv", ["sync-gallery-hub.py"]):
                self.assertEqual(mod.main(), 0)
            self.assertEqual(galleries_html.read_text(encoding="utf-8"), synced)

    def test_build_updated_html_fails_closed_on_missing_marker_or_empty_gallery_dir(self) -> None:
        mod = _load_script("sync-gallery-hub.py", "test_sync_gallery_hub_fail_closed")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mod.GALLERY_DIR = tmp_dir / "missing-gallery"
            mod.MANIFEST_JSON = tmp_dir / "missing.json"

            with self.assertRaises(RuntimeError):
                mod.build_updated_html("<html><body>no marker</body></html>")

            with self.assertRaises(RuntimeError):
                mod.build_updated_html(f"<html><body>{mod.KGWG_END_MARKER}</body></html>")

            mod.GALLERY_DIR.mkdir()
            with self.assertRaises(RuntimeError):
                mod.build_updated_html(f"<html><body>{mod.KGWG_END_MARKER}</body></html>")


class BuildGalleryManifestGuardTests(unittest.TestCase):
    def test_merge_dispatch_catalog_fails_closed_on_bad_shape(self) -> None:
        mod = _load_script("build-gallery-manifest.py", "test_build_gallery_manifest_shape")
        with tempfile.TemporaryDirectory() as tmp:
            catalog = Path(tmp) / "dispatch-gallery-catalog.json"
            mod.DISPATCH_CATALOG_PATH = catalog

            catalog.write_text("[]", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                mod.merge_dispatch_catalog()

            catalog.write_text('{"bad.webp": "not-an-object"}', encoding="utf-8")
            with self.assertRaises(RuntimeError):
                mod.merge_dispatch_catalog()

    def test_main_refuses_empty_manifest_overwrite(self) -> None:
        mod = _load_script("build-gallery-manifest.py", "test_build_gallery_manifest_empty")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            manifest = tmp_dir / "gallery-manifest.json"
            manifest.write_text('{"keep": true}\n', encoding="utf-8")
            mod.GALLERY_DIR = tmp_dir
            mod.MANIFEST_PATH = manifest
            mod.DISPATCH_CATALOG_PATH = tmp_dir / "missing.json"
            with self.assertRaises(SystemExit):
                mod.main()
            self.assertEqual(manifest.read_text(encoding="utf-8"), '{"keep": true}\n')


class SeoAuditGuardTests(unittest.TestCase):
    def test_manifest_issues_fails_closed_when_missing(self) -> None:
        mod = _load_script("seo-audit.py", "test_seo_audit")
        with tempfile.TemporaryDirectory() as tmp:
            mod.ROOT = Path(tmp)
            self.assertEqual(mod.manifest_issues(), 1)
            self.assertEqual(mod.run_script("does-not-exist.py"), 1)


class BuildSeoPagesGuardTests(unittest.TestCase):
    def test_write_page_writes_atomically_without_temp_residue(self) -> None:
        mod = _load_script("build-seo-pages.py", "test_build_seo_pages_write")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mod.ROOT = tmp_dir
            target = tmp_dir / "Services" / "sample.html"
            mod.write_page(target, "<!DOCTYPE html><html></html>\n")
            self.assertEqual(target.read_text(encoding="utf-8"), "<!DOCTYPE html><html></html>\n")
            self.assertEqual([p.name for p in target.parent.iterdir()], ["sample.html"])

    def test_main_refuses_empty_manifest_overwrite(self) -> None:
        mod = _load_script("build-seo-pages.py", "test_build_seo_pages_empty")
        with tempfile.TemporaryDirectory() as tmp:
            seo_dir = Path(tmp) / "seo"
            seo_dir.mkdir()
            manifest_path = seo_dir / "page-manifest.json"
            manifest_path.write_text('{"keep": true}\n', encoding="utf-8")
            mod.SEO = seo_dir
            with mock.patch.object(mod, "build_manifest", return_value=[]):
                with self.assertRaises(SystemExit):
                    mod.main()
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), '{"keep": true}\n')

    def test_main_writes_page_manifest_atomically_and_passes_creationflags(self) -> None:
        mod = _load_script("build-seo-pages.py", "test_build_seo_pages_main")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            seo_dir = tmp_dir / "seo"
            seo_dir.mkdir()
            mod.ROOT = tmp_dir
            mod.SEO = seo_dir
            sample_pages = [
                {
                    "pageType": "city",
                    "slug": "clearwater-handyman",
                    "path": "clearwater-handyman.html",
                    "canonical": "https://www.knightgroup.com/clearwater-handyman",
                    "priority": "0.82",
                }
            ]
            with (
                mock.patch.object(mod, "build_manifest", return_value=sample_pages),
                mock.patch.object(mod.subprocess, "run") as run_mock,
                mock.patch("audit_gallery_refs.main", return_value=0),
                mock.patch("audit_image_refs.main", return_value=0),
            ):
                rc = mod.main()

            self.assertEqual(rc, 0)
            manifest_path = seo_dir / "page-manifest.json"
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(data["generated"], True)
            self.assertEqual(data["pages"], sample_pages)
            self.assertEqual([p.name for p in seo_dir.iterdir()], ["page-manifest.json"])
            run_mock.assert_called_once()
            _, kwargs = run_mock.call_args
            self.assertEqual(kwargs.get("check"), True)
            self.assertEqual(
                kwargs.get("creationflags"),
                getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )

    def test_build_manifest_fails_closed_on_missing_or_corrupt_gallery_manifest(self) -> None:
        mod = _load_script("build-seo-pages.py", "test_build_seo_pages_gallery_manifest")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mod.ROOT = tmp_dir
            with (
                mock.patch.object(mod, "NICHE_SERVICES", []),
                mock.patch.object(mod, "COUNTY_REGIONS", []),
                mock.patch.object(mod, "PRICING_PAGES", []),
                mock.patch.object(mod, "TRUST_PAGES", []),
                mock.patch.object(mod, "CITY_COMBOS", []),
                mock.patch.object(mod, "generate_combo"),
            ):
                with self.assertRaises(RuntimeError):
                    mod.build_manifest()

                gallery_dir = tmp_dir / "GalleryImages"
                gallery_dir.mkdir()
                manifest_file = gallery_dir / "gallery-manifest.json"
                manifest_file.write_text("{corrupt", encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    mod.build_manifest()

                manifest_file.write_text('{"groups": "bad"}', encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    mod.build_manifest()


class PublishBeforeAfterGuardTests(unittest.TestCase):
    def test_gallery_run_passes_creationflags(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_run")
        with mock.patch.object(mod.subprocess, "run") as run_mock:
            mod.run(["python", "--version"])
        run_mock.assert_called_once_with(
            ["python", "--version"],
            cwd=str(mod.ROOT),
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def test_gallery_main_rejects_empty_basename(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_basename")
        with mock.patch.object(sys, "argv", ["publish-before-after-gallery.py", "--basename", "!!!"]):
            with self.assertRaises(SystemExit) as ctx:
                mod.main()
        self.assertIn("Invalid or empty --basename", str(ctx.exception))

    def test_gallery_main_fails_closed_on_corrupt_manifest(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_manifest")
        with tempfile.TemporaryDirectory() as tmp:
            gallery_dir = Path(tmp) / "GalleryImages"
            gallery_dir.mkdir()
            (gallery_dir / "sample-job.webp").write_bytes(b"webp")
            (gallery_dir / "sample-job-social.jpg").write_bytes(b"jpg")
            (gallery_dir / "gallery-manifest.json").write_text("{broken json", encoding="utf-8")
            mod.GALLERY_DIR = gallery_dir
            with (
                mock.patch.object(mod, "run"),
                mock.patch.object(
                    sys,
                    "argv",
                    ["publish-before-after-gallery.py", "--basename", "sample-job", "--skip-drive"],
                ),
            ):
                with self.assertRaises(SystemExit) as ctx:
                    mod.main()
            self.assertIn("Invalid JSON", str(ctx.exception))

    def test_gallery_main_invokes_sync_gallery_hub_and_check_in_pipeline_order(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_pipeline")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            media_lib = tmp_dir / "media_library"
            sync_hub = tmp_dir / "scripts" / "sync-gallery-hub.py"
            sync_hub.parent.mkdir(parents=True)
            sync_hub.write_text("# stub\n", encoding="utf-8")

            (gallery_dir / "sample-job.webp").write_bytes(b"webp")
            (gallery_dir / "sample-job-640w.webp").write_bytes(b"webp640")
            (gallery_dir / "sample-job-social.jpg").write_bytes(b"jpg")
            (gallery_dir / "gallery-manifest.json").write_text(
                json.dumps(
                    {
                        "groups": [
                            {
                                "id": "sample-job-before-after",
                                "images": [{"filename": "sample-job.webp"}],
                            }
                        ],
                        "images": [{"filename": "sample-job.webp", "seoAlt": "Sample alt"}],
                    }
                ),
                encoding="utf-8",
            )

            mod.GALLERY_DIR = gallery_dir
            mod.KG_MEDIA_LIB = media_lib
            mod.SYNC_GALLERY_HUB = sync_hub

            invoked: list[list[str]] = []

            def fake_run(cmd: list[str], *, cwd: Path | None = None) -> None:
                invoked.append(cmd)

            with (
                mock.patch.object(mod, "run", side_effect=fake_run),
                mock.patch.object(
                    sys,
                    "argv",
                    ["publish-before-after-gallery.py", "--basename", "sample-job", "--skip-drive"],
                ),
            ):
                rc = mod.main()

            self.assertEqual(rc, 0)
            script_steps = [(Path(cmd[1]).name, tuple(cmd[2:])) for cmd in invoked]
            self.assertEqual(
                script_steps,
                [
                    ("build-gallery-manifest.py", ()),
                    ("build-homepage-job-carousel.py", ()),
                    ("build-seo-pages.py", ()),
                    ("sync-gallery-hub.py", ()),
                    ("build-schema-graph.py", ()),
                    ("sync-gallery-hub.py", ("--check",)),
                    ("build-sitemap.py", ()),
                ],
            )
            self.assertTrue((media_lib / "sample-job-social.jpg").is_file())

    def test_gallery_main_fails_closed_when_sync_gallery_hub_missing(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_missing_sync")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            (gallery_dir / "sample-job.webp").write_bytes(b"webp")
            (gallery_dir / "sample-job-social.jpg").write_bytes(b"jpg")
            (gallery_dir / "gallery-manifest.json").write_text(
                json.dumps(
                    {
                        "groups": [
                            {
                                "id": "sample-job-before-after",
                                "images": [{"filename": "sample-job.webp"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            mod.GALLERY_DIR = gallery_dir
            mod.KG_MEDIA_LIB = tmp_dir / "media_library"
            mod.SYNC_GALLERY_HUB = tmp_dir / "scripts" / "sync-gallery-hub.py"
            with (
                mock.patch.object(mod, "run"),
                mock.patch.object(
                    sys,
                    "argv",
                    ["publish-before-after-gallery.py", "--basename", "sample-job", "--skip-drive"],
                ),
            ):
                with self.assertRaises(SystemExit) as ctx:
                    mod.main()
            self.assertIn("Required pipeline script missing", str(ctx.exception))

    def test_batch_run_passes_creationflags(self) -> None:
        mod = _load_script("publish-before-after-batch.py", "test_publish_batch_run")
        with mock.patch.object(mod.subprocess, "run") as run_mock:
            mod.run(["python", "--version"])
        run_mock.assert_called_once_with(
            ["python", "--version"],
            cwd=str(mod.ROOT),
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def test_batch_main_fails_closed_on_missing_pipeline_script(self) -> None:
        mod = _load_script("publish-before-after-batch.py", "test_publish_batch_missing")
        with tempfile.TemporaryDirectory() as tmp:
            mod.ROOT = Path(tmp)
            with mock.patch.object(sys, "argv", ["publish-before-after-batch.py", "--skip-drive"]):
                with self.assertRaises(SystemExit) as ctx:
                    mod.main()
            self.assertIn("Required pipeline script missing", str(ctx.exception))

    def test_batch_main_invokes_sync_gallery_hub_and_check_in_order(self) -> None:
        mod = _load_script("publish-before-after-batch.py", "test_publish_batch_pipeline")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            scripts_dir = tmp_dir / "scripts"
            scripts_dir.mkdir()
            for name in mod.SCRIPTS:
                (scripts_dir / name).write_text("# stub\n", encoding="utf-8")
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            mod.ROOT = tmp_dir
            mod.GALLERY_DIR = gallery_dir
            mod.KG_MEDIA_LIB = tmp_dir / "media_library"

            invoked: list[list[str]] = []

            def fake_run(cmd: list[str]) -> None:
                invoked.append(cmd)

            with (
                mock.patch.object(mod, "run", side_effect=fake_run),
                mock.patch.object(sys, "argv", ["publish-before-after-batch.py", "--skip-drive"]),
            ):
                rc = mod.main()

            self.assertEqual(rc, 0)
            script_steps = [(Path(cmd[1]).name, tuple(cmd[2:])) for cmd in invoked]
            self.assertEqual(
                script_steps,
                [
                    ("build-gallery-manifest.py", ()),
                    ("optimize-home-images.py", ()),
                    ("build-homepage-job-carousel.py", ()),
                    ("build-seo-pages.py", ()),
                    ("sync-gallery-hub.py", ()),
                    ("build-schema-graph.py", ()),
                    ("build-sitemap.py", ()),
                    ("sync-gallery-hub.py", ("--check",)),
                ],
            )

    def test_gallery_main_resolves_smm_root_from_env_and_copies_social_jpg(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_env_smm")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            env_smm = tmp_dir / "custom-smm"
            env_smm.mkdir()
            sync_hub = tmp_dir / "scripts" / "sync-gallery-hub.py"
            sync_hub.parent.mkdir(parents=True)
            sync_hub.write_text("# stub\n", encoding="utf-8")

            (gallery_dir / "sample-job.webp").write_bytes(b"webp")
            (gallery_dir / "sample-job-640w.webp").write_bytes(b"webp640")
            (gallery_dir / "sample-job-social.jpg").write_bytes(b"jpg-bytes")
            (gallery_dir / "gallery-manifest.json").write_text(
                json.dumps(
                    {
                        "groups": [
                            {
                                "id": "sample-job-before-after",
                                "images": [{"filename": "sample-job.webp"}],
                            }
                        ],
                        "images": [{"filename": "sample-job.webp", "seoAlt": "Sample alt"}],
                    }
                ),
                encoding="utf-8",
            )

            mod.ROOT = tmp_dir
            mod.GALLERY_DIR = gallery_dir
            mod.SYNC_GALLERY_HUB = sync_hub
            mod.SMM_ROOT = None
            mod.DRIVE_UPLOAD = None
            mod.KG_MEDIA_LIB = None

            with (
                mock.patch.dict(os.environ, {"KG_SMM_ROOT": str(env_smm)}, clear=False),
                mock.patch.object(mod, "run"),
                mock.patch.object(
                    sys,
                    "argv",
                    ["publish-before-after-gallery.py", "--basename", "sample-job", "--skip-drive"],
                ),
            ):
                rc = mod.main()

            self.assertEqual(rc, 0)
            copied = env_smm / "scheduled_brand_posting" / "media_library" / "kg" / "sample-job-social.jpg"
            self.assertTrue(copied.is_file())
            self.assertEqual(copied.read_bytes(), b"jpg-bytes")

    def test_gallery_main_honors_cli_smm_root_over_env_and_runs_drive_upload(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_cli_smm")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            env_smm = tmp_dir / "env-smm"
            env_smm.mkdir()
            cli_smm = tmp_dir / "cli-smm"
            drive_script = cli_smm / "scheduled_brand_posting" / "drive" / "upload_to_gallery.py"
            drive_script.parent.mkdir(parents=True)
            drive_script.write_text("# stub\n", encoding="utf-8")
            sync_hub = tmp_dir / "scripts" / "sync-gallery-hub.py"
            sync_hub.parent.mkdir(parents=True)
            sync_hub.write_text("# stub\n", encoding="utf-8")

            (gallery_dir / "sample-job.webp").write_bytes(b"webp")
            (gallery_dir / "sample-job-640w.webp").write_bytes(b"webp640")
            (gallery_dir / "sample-job-social.jpg").write_bytes(b"jpg-bytes")
            (gallery_dir / "gallery-manifest.json").write_text(
                json.dumps(
                    {
                        "groups": [
                            {
                                "id": "sample-job-before-after",
                                "images": [{"filename": "sample-job.webp"}],
                            }
                        ],
                        "images": [{"filename": "sample-job.webp", "seoAlt": "Sample alt"}],
                    }
                ),
                encoding="utf-8",
            )

            mod.ROOT = tmp_dir
            mod.GALLERY_DIR = gallery_dir
            mod.SYNC_GALLERY_HUB = sync_hub
            mod.SMM_ROOT = None
            mod.DRIVE_UPLOAD = None
            mod.KG_MEDIA_LIB = None

            invoked: list[list[str]] = []

            def fake_run(cmd: list[str], *, cwd: Path | None = None) -> None:
                invoked.append(cmd)

            with (
                mock.patch.dict(os.environ, {"KG_SMM_ROOT": str(env_smm)}, clear=False),
                mock.patch.object(mod, "run", side_effect=fake_run),
                mock.patch.object(
                    sys,
                    "argv",
                    [
                        "publish-before-after-gallery.py",
                        "--basename",
                        "sample-job",
                        "--smm-root",
                        str(cli_smm),
                    ],
                ),
            ):
                rc = mod.main()

            self.assertEqual(rc, 0)
            self.assertTrue(any(Path(cmd[1]) == drive_script for cmd in invoked))
            self.assertTrue(
                (cli_smm / "scheduled_brand_posting" / "media_library" / "kg" / "sample-job-social.jpg").is_file()
            )
            self.assertFalse(
                (env_smm / "scheduled_brand_posting" / "media_library" / "kg" / "sample-job-social.jpg").exists()
            )

    def test_gallery_main_ci_mode_skips_smm_and_fails_closed_when_required(self) -> None:
        mod = _load_script("publish-before-after-gallery.py", "test_publish_gallery_ci_mode")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            sync_hub = tmp_dir / "scripts" / "sync-gallery-hub.py"
            sync_hub.parent.mkdir(parents=True)
            sync_hub.write_text("# stub\n", encoding="utf-8")

            (gallery_dir / "sample-job.webp").write_bytes(b"webp")
            (gallery_dir / "sample-job-640w.webp").write_bytes(b"webp640")
            (gallery_dir / "sample-job-social.jpg").write_bytes(b"jpg-bytes")
            (gallery_dir / "gallery-manifest.json").write_text(
                json.dumps(
                    {
                        "groups": [
                            {
                                "id": "sample-job-before-after",
                                "images": [{"filename": "sample-job.webp"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            mod.ROOT = tmp_dir
            mod.GALLERY_DIR = gallery_dir
            mod.SYNC_GALLERY_HUB = sync_hub
            mod.SMM_ROOT = None
            mod.DRIVE_UPLOAD = None
            mod.KG_MEDIA_LIB = None

            with (
                mock.patch.object(
                    smm_paths,
                    "resolve_smm_paths",
                    side_effect=FileNotFoundError("Unable to locate Social-Media-Manager root"),
                ),
                mock.patch.object(mod, "run"),
            ):
                with mock.patch.object(
                    sys,
                    "argv",
                    [
                        "publish-before-after-gallery.py",
                        "--basename",
                        "sample-job",
                        "--skip-drive",
                        "--skip-media-lib",
                    ],
                ):
                    self.assertEqual(mod.main(), 0)

                with mock.patch.object(
                    sys,
                    "argv",
                    ["publish-before-after-gallery.py", "--basename", "sample-job", "--skip-drive"],
                ):
                    with self.assertRaises(SystemExit) as ctx:
                        mod.main()
                self.assertIn("Unable to locate Social-Media-Manager root", str(ctx.exception))

    def test_batch_main_resolves_smm_from_env_and_supports_ci_skip_media_lib(self) -> None:
        mod = _load_script("publish-before-after-batch.py", "test_publish_batch_env_smm")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            scripts_dir = tmp_dir / "scripts"
            scripts_dir.mkdir()
            for name in mod.SCRIPTS:
                (scripts_dir / name).write_text("# stub\n", encoding="utf-8")
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            (gallery_dir / "before-after-test-social.jpg").write_bytes(b"social-jpg")
            env_smm = tmp_dir / "env-smm"
            env_smm.mkdir()

            mod.ROOT = tmp_dir
            mod.GALLERY_DIR = gallery_dir
            mod.SMM_ROOT = None
            mod.DRIVE_UPLOAD = None
            mod.KG_MEDIA_LIB = None

            with (
                mock.patch.dict(os.environ, {"KG_SMM_ROOT": str(env_smm)}, clear=False),
                mock.patch.object(mod, "run"),
                mock.patch.object(sys, "argv", ["publish-before-after-batch.py", "--skip-drive"]),
            ):
                self.assertEqual(mod.main(), 0)

            copied = env_smm / "scheduled_brand_posting" / "media_library" / "kg" / "before-after-test-social.jpg"
            self.assertTrue(copied.is_file())

            with (
                mock.patch.object(
                    smm_paths,
                    "resolve_smm_paths",
                    side_effect=FileNotFoundError("no smm"),
                ),
                mock.patch.object(mod, "run"),
                mock.patch.object(
                    sys,
                    "argv",
                    ["publish-before-after-batch.py", "--skip-drive", "--skip-media-lib"],
                ),
            ):
                self.assertEqual(mod.main(), 0)

    def test_batch_main_fails_closed_on_invalid_cli_smm_root(self) -> None:
        mod = _load_script("publish-before-after-batch.py", "test_publish_batch_bad_cli")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            scripts_dir = tmp_dir / "scripts"
            scripts_dir.mkdir()
            for name in mod.SCRIPTS:
                (scripts_dir / name).write_text("# stub\n", encoding="utf-8")
            gallery_dir = tmp_dir / "GalleryImages"
            gallery_dir.mkdir()
            mod.ROOT = tmp_dir
            mod.GALLERY_DIR = gallery_dir
            mod.SMM_ROOT = None
            mod.DRIVE_UPLOAD = None
            mod.KG_MEDIA_LIB = None

            missing_smm = tmp_dir / "does-not-exist"
            with (
                mock.patch.object(mod, "run"),
                mock.patch.object(
                    sys,
                    "argv",
                    [
                        "publish-before-after-batch.py",
                        "--skip-drive",
                        "--smm-root",
                        str(missing_smm),
                    ],
                ),
            ):
                with self.assertRaises(SystemExit) as ctx:
                    mod.main()
            self.assertIn("Configured --smm-root does not exist", str(ctx.exception))


class SmmPathResolutionTests(unittest.TestCase):
    def test_resolution_precedence_cli_then_kg_smm_root_then_smm_root_then_autodetect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_root = base / "All Client Websites" / "KnightGroupWebsite"
            repo_root.mkdir(parents=True)
            auto_smm = base / "KnightLogics-Growth-System" / "Social" / "Social-Media-Manager"
            (auto_smm / "scheduled_brand_posting").mkdir(parents=True)

            cli_dir = base / "cli-smm"
            kg_env_dir = base / "kg-env-smm"
            alt_env_dir = base / "alt-env-smm"
            for d in (cli_dir, kg_env_dir, alt_env_dir):
                d.mkdir()

            self.assertEqual(
                smm_paths.resolve_smm_root(
                    cli_root=cli_dir,
                    env={"KG_SMM_ROOT": str(kg_env_dir), "SMM_ROOT": str(alt_env_dir)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                cli_dir,
            )
            self.assertEqual(
                smm_paths.resolve_smm_root(
                    env={"KG_SMM_ROOT": str(kg_env_dir), "SMM_ROOT": str(alt_env_dir)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                kg_env_dir,
            )
            self.assertEqual(
                smm_paths.resolve_smm_root(
                    env={"KG_SMM_ROOT": "", "SMM_ROOT": str(alt_env_dir)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                alt_env_dir,
            )
            self.assertEqual(
                smm_paths.resolve_smm_root(
                    env={},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                auto_smm.resolve(),
            )

    def test_explicit_missing_env_or_cli_fails_closed_without_falling_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_root = base / "All Client Websites" / "KnightGroupWebsite"
            repo_root.mkdir(parents=True)
            auto_smm = base / "KnightLogics-Growth-System" / "Social" / "Social-Media-Manager"
            (auto_smm / "scheduled_brand_posting").mkdir(parents=True)
            missing = base / "missing-smm"

            with self.assertRaises(FileNotFoundError) as cli_ctx:
                smm_paths.resolve_smm_root(
                    cli_root=missing,
                    env={},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                )
            self.assertIn("--smm-root", str(cli_ctx.exception))

            with self.assertRaises(FileNotFoundError) as env_ctx:
                smm_paths.resolve_smm_root(
                    env={"KG_SMM_ROOT": str(missing)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                )
            self.assertIn("KG_SMM_ROOT", str(env_ctx.exception))

    def test_auto_detect_requires_scheduled_brand_posting_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_root = base / "All Client Websites" / "KnightGroupWebsite"
            repo_root.mkdir(parents=True)
            empty_smm = base / "KnightLogics-Growth-System" / "Social" / "Social-Media-Manager"
            empty_smm.mkdir(parents=True)

            self.assertIsNone(
                smm_paths.resolve_smm_root(
                    env={},
                    repo_root=repo_root,
                    required=False,
                    include_platform_defaults=False,
                )
            )
            with self.assertRaises(FileNotFoundError):
                smm_paths.resolve_smm_root(
                    env={},
                    repo_root=repo_root,
                    required=True,
                    include_platform_defaults=False,
                )

    def test_iter_smm_candidates_platform_defaults_ordering(self) -> None:
        fake_repo = Path("/workspace/All Client Websites/KnightGroupWebsite")
        c_default = "C:/KnightApps/KnightLogics-Growth-System/Social/Social-Media-Manager"
        e_default = "E:/KnightLogics-Growth-System/Social/Social-Media-Manager"
        posix_candidates = [
            str(p).replace("\\", "/")
            for p in smm_paths.iter_smm_candidates(fake_repo, is_windows=False)
        ]
        self.assertNotIn(c_default, posix_candidates)
        self.assertNotIn(e_default, posix_candidates)

        win_candidates = [
            str(p).replace("\\", "/")
            for p in smm_paths.iter_smm_candidates(fake_repo, is_windows=True)
        ]
        c_idx = win_candidates.index(c_default)
        e_idx = win_candidates.index(e_default)
        self.assertLess(c_idx, e_idx)

    def test_publish_scripts_contain_no_hardcoded_drive_letter_paths(self) -> None:
        drive_pattern = re.compile(r"""['"][A-Za-z]:[/\\]""")
        for script_name in ("publish-before-after-gallery.py", "publish-before-after-batch.py"):
            source = (SCRIPT_DIR / script_name).read_text(encoding="utf-8")
            matches = drive_pattern.findall(source)
            self.assertEqual(
                matches,
                [],
                f"{script_name} still contains hardcoded drive-letter path(s): {matches}",
            )


class TrackedBytecodeHygieneTests(unittest.TestCase):
    def test_tracked_bytecode_errors_flags_pycache_and_compiled_extensions(self) -> None:
        mod = _load_script("validate-static-site.py", "test_validate_bytecode")
        fake_root = Path("/repo")
        sample_tracked = [
            fake_root / "scripts" / "__pycache__" / "schema_graph.cpython-312.pyc",
            fake_root / "scripts" / "helper.pyo",
            fake_root / "scripts" / "ext.PYD",
            fake_root / "scripts" / "legacy$py.class",
            fake_root / "__pycache__" / "root_mod.pyc",
            fake_root / "scripts" / "validate-static-site.py",
            fake_root / "index.html",
        ]
        errors = mod.tracked_bytecode_errors(sample_tracked, root=fake_root)
        self.assertEqual(len(errors), 5)
        joined = "\n".join(errors)
        self.assertIn("scripts/__pycache__/schema_graph.cpython-312.pyc", joined)
        self.assertIn("scripts/helper.pyo", joined)
        self.assertIn("scripts/ext.PYD", joined)
        self.assertIn("scripts/legacy$py.class", joined)
        self.assertIn("__pycache__/root_mod.pyc", joined)
        self.assertNotIn("validate-static-site.py", joined)
        self.assertNotIn("index.html", joined)

    def test_repo_has_zero_tracked_python_bytecode(self) -> None:
        mod = _load_script("validate-static-site.py", "test_validate_repo_bytecode")
        self.assertEqual(mod.tracked_bytecode_errors(mod.tracked_files()), [])

    def test_gitignore_ignores_scripts_pycache_artifacts(self) -> None:
        candidates = [
            "scripts/__pycache__/sample.cpython-312.pyc",
            "scripts/sample.pyo",
            "scripts/sample$py.class",
        ]
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", *candidates],
            cwd=SCRIPT_DIR.parent,
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        ignored = {line.strip() for line in result.stdout.splitlines() if line.strip()}
        for candidate in candidates:
            self.assertIn(candidate, ignored)

    def test_ci_workflow_enforces_zero_tracked_bytecode_and_clean_compileall(self) -> None:
        workflow = (SCRIPT_DIR.parent / ".github" / "workflows" / "static-site.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("git ls-files -- '*__pycache__*' '*.pyc' '*.pyo' '*.pyd' '*$py.class'", workflow)
        self.assertIn("python -m compileall -q scripts", workflow)
        self.assertIn("git status --porcelain -- '*__pycache__*' '*.pyc' '*.pyo' '*.pyd' '*$py.class'", workflow)


class SchemaGraphVerificationTests(unittest.TestCase):
    @staticmethod
    def _sample_html(canonical: str, graph: list[dict], *, extra_block: str = "") -> str:
        payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=4)
        return (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n"
            f"    <title>Sample Page | Knight Group</title>\n"
            f"    <meta name=\"description\" content=\"Sample Knight Group handyman page.\">\n"
            f"    <link rel=\"canonical\" href=\"{canonical}\">\n\n"
            "    <!-- JSON-LD entity graph -->\n"
            f"    <script type=\"application/ld+json\">\n{payload}\n    </script>\n"
            f"{extra_block}"
            "    <meta name=\"robots\" content=\"index, follow\">\n"
            "</head>\n<body></body>\n</html>\n"
        )

    @staticmethod
    def _base_nodes(url: str) -> list[dict]:
        return [
            {"@type": "Organization", "@id": "https://www.knightgroup.com/#organization"},
            {"@type": "HomeAndConstructionBusiness", "@id": "https://www.knightgroup.com/#business"},
            {"@type": "WebSite", "@id": "https://www.knightgroup.com/#website"},
            {"@type": "BreadcrumbList", "@id": f"{url}#breadcrumb"},
            {"@type": "WebPage", "@id": f"{url}#webpage"},
        ]

    def test_faq_schema_allowlist_drives_verifier_requirements(self) -> None:
        mod = _load_script("verify-schema-graph.py", "test_verify_schema_allowlist")
        targets = dict(mod.collect_targets())
        for slug in schema_graph.FAQ_SCHEMA_SLUGS:
            rel = "index.html" if slug == "" else f"{slug}.html"
            self.assertIn(rel, targets, f"Allowlisted FAQ slug {slug!r} missing from verifier targets")
            self.assertIn(
                "FAQPage",
                targets[rel],
                f"Allowlisted FAQ page {rel} must require FAQPage",
            )
            self.assertIn("FAQPage", mod.requirements_for(rel))

        for non_allowlisted in (
            "dunedin-handyman.html",
            "Services/carpentry-framing.html",
            "clearwater-sink-repair.html",
            "handyman-scope-florida.html",
        ):
            self.assertIn(non_allowlisted, targets)
            self.assertNotIn("FAQPage", targets[non_allowlisted])
            self.assertIn("Service", targets[non_allowlisted])
            self.assertIn("ImageObject", targets[non_allowlisted])

    def test_verify_schema_graph_covers_all_sitemap_urls(self) -> None:
        mod = _load_script("verify-schema-graph.py", "test_verify_schema_sitemap")
        targets = {rel for rel, _ in mod.collect_targets()}
        tree = ET.parse(SCRIPT_DIR.parent / "sitemap.xml")
        missing: list[str] = []
        for node in tree.iter():
            if node.tag.rsplit("}", 1)[-1] != "loc":
                continue
            loc = (node.text or "").strip()
            route = unquote(urlparse(loc).path).lstrip("/")
            rel = "index.html" if not route else (route if route.endswith(".html") else f"{route}.html")
            if rel not in targets:
                missing.append(rel)
        self.assertEqual(missing, [], f"Sitemap pages missing from verify-schema-graph.py: {missing}")

    def test_verify_schema_graph_check_mode_fails_closed_and_skips_report(self) -> None:
        mod = _load_script("verify-schema-graph.py", "test_verify_schema_check")
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "seo").mkdir()
            (root / "PolicyPages").mkdir()
            (root / "Services").mkdir()

            manifest_path = root / "seo" / "page-manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "pages": [
                            {"pageType": "city", "slug": "tampa-handyman", "path": "tampa-handyman.html"},
                            {"pageType": "city", "slug": "dunedin-handyman", "path": "dunedin-handyman.html"},
                            {"pageType": "trust-guide", "slug": "handyman-scope-florida", "path": "handyman-scope-florida.html"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            # Minimal valid pages
            tampa_url = "https://www.knightgroup.com/tampa-handyman"
            tampa_nodes = self._base_nodes(tampa_url) + [
                {"@type": "Service", "@id": f"{tampa_url}#service"},
                {"@type": "ImageObject", "@id": f"{tampa_url}#primary-image"},
                {"@type": "FAQPage", "@id": f"{tampa_url}#faq"},
            ]
            dunedin_url = "https://www.knightgroup.com/dunedin-handyman"
            dunedin_nodes = self._base_nodes(dunedin_url) + [
                {"@type": "Service", "@id": f"{dunedin_url}#service"},
                {"@type": "ImageObject", "@id": f"{dunedin_url}#primary-image"},
            ]
            scope_url = "https://www.knightgroup.com/handyman-scope-florida"
            scope_nodes = self._base_nodes(scope_url) + [
                {"@type": "Service", "@id": f"{scope_url}#service"},
                {"@type": "ImageObject", "@id": f"{scope_url}#primary-image"},
            ]
            (root / "tampa-handyman.html").write_text(
                self._sample_html(tampa_url, tampa_nodes), encoding="utf-8"
            )
            (root / "dunedin-handyman.html").write_text(
                self._sample_html(dunedin_url, dunedin_nodes), encoding="utf-8"
            )
            (root / "handyman-scope-florida.html").write_text(
                self._sample_html(scope_url, scope_nodes), encoding="utf-8"
            )

            report_path = root / "seo" / "schema-verification-report.json"
            with mock.patch.object(mod, "ROOT", root), mock.patch.object(
                mod, "MANIFEST", manifest_path
            ), mock.patch.object(mod, "CORE_REQUIREMENTS", {}):
                # 1) --check passes and does NOT write report
                self.assertEqual(mod.main(["--check", "--quiet"]), 0)
                self.assertFalse(report_path.exists())

                # 2) default mode writes atomic JSON report
                self.assertEqual(mod.main(["--quiet"]), 0)
                self.assertTrue(report_path.is_file())
                written = json.loads(report_path.read_text(encoding="utf-8"))
                self.assertEqual(written["failed"], 0)
                self.assertEqual(written["checked"], 3)

                # 3) stripping FAQPage from an allowlisted page fails closed
                tampa_no_faq = [n for n in tampa_nodes if n["@type"] != "FAQPage"]
                (root / "tampa-handyman.html").write_text(
                    self._sample_html(tampa_url, tampa_no_faq), encoding="utf-8"
                )
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)
                (root / "tampa-handyman.html").write_text(
                    self._sample_html(tampa_url, tampa_nodes), encoding="utf-8"
                )

                # 4) stripping Service from a trust-guide page fails closed
                scope_no_service = [n for n in scope_nodes if n["@type"] != "Service"]
                (root / "handyman-scope-florida.html").write_text(
                    self._sample_html(scope_url, scope_no_service), encoding="utf-8"
                )
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)
                (root / "handyman-scope-florida.html").write_text(
                    self._sample_html(scope_url, scope_nodes), encoding="utf-8"
                )

                # 5) .html URL inside JSON-LD fails closed
                bad_url_nodes = self._base_nodes(dunedin_url) + [
                    {"@type": "Service", "@id": f"{dunedin_url}.html#service"},
                    {"@type": "ImageObject", "@id": f"{dunedin_url}#primary-image"},
                ]
                (root / "dunedin-handyman.html").write_text(
                    self._sample_html(dunedin_url, bad_url_nodes), encoding="utf-8"
                )
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)

                # 6) corrupt or missing manifest fails closed
                manifest_path.write_text("{bad json", encoding="utf-8")
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)
                manifest_path.unlink()
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)

    def test_build_schema_graph_preserves_trust_guides_and_indentation(self) -> None:
        bsg = _load_script("build-schema-graph.py", "test_build_schema_graph_trust")
        trust_slugs = {item["slug"] for item in TRUST_PAGES}
        core_paths = {rel for rel, _ in bsg.CORE_PAGES}
        for slug in trust_slugs:
            self.assertNotIn(
                f"{slug}.html",
                core_paths,
                f"Trust guide {slug}.html must not be downgraded to policy in CORE_PAGES",
            )
            self.assertIn(slug, bsg.TRUST_BY_SLUG)

        # trust_service_payload resolves existing Images/services/<hero> assets
        for defn in TRUST_PAGES:
            payload = schema_graph.trust_service_payload(defn, "Sample description", root=SCRIPT_DIR.parent)
            img_path = SCRIPT_DIR.parent / "Images" / payload["image"]
            self.assertTrue(img_path.is_file(), f"Resolved trust-guide image missing on disk: {img_path}")

        # Hand-maintained trust guide pre-listing-punch-list is NOT in TRUST_BY_SLUG
        self.assertNotIn("pre-listing-punch-list", bsg.TRUST_BY_SLUG)

        # replace_schema_blocks preserves indentation of the next line and is idempotent
        sample_html = (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            "    <link rel=\"canonical\" href=\"https://www.knightgroup.com/handyman-scope-florida\">\n\n"
            "    <!-- JSON-LD entity graph (Organization, LocalBusiness, WebSite, WebPage, page schema) -->\n"
            "    <script type=\"application/ld+json\">\n{\"@context\": \"https://schema.org\"}\n    </script>\n"
            "    <meta name=\"robots\" content=\"index, follow\">\n"
            "</head>\n</html>\n"
        )
        graph = {"@context": "https://schema.org", "@graph": [{"@type": "WebSite"}]}
        once = schema_graph.replace_schema_blocks(sample_html, graph)
        twice = schema_graph.replace_schema_blocks(once, graph)
        self.assertEqual(once, twice)
        self.assertIn("\n    <meta name=\"robots\" content=\"index, follow\">\n", once)

    def test_service_catalog_and_niche_service_images_exist_on_disk(self) -> None:
        repo_root = SCRIPT_DIR.parent
        mod = _load_script("verify-schema-graph.py", "test_verify_schema_catalog_live")
        catalog = json.loads((repo_root / "seo" / "service-catalog.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(catalog["services"]), 10)
        for item in catalog["services"]:
            image = str(item["image"])
            self.assertTrue(
                image.startswith("services/"),
                f"Service {item['slug']!r} should use Images/services/* asset, got {image!r}",
            )
            self.assertTrue(
                mod._exists_exact_case(repo_root, f"Images/{image}"),
                f"Service catalog image missing on disk: Images/{image}",
            )
        self.assertEqual(mod.verify_service_catalog_images(root=repo_root), [])

        for defn in NICHE_SERVICES:
            payload = schema_graph.niche_service_payload(defn, "Sample description", root=repo_root)
            self.assertTrue(
                payload["image"].startswith("services/"),
                f"Niche service {defn['slug']!r} should resolve into services/*, got {payload['image']!r}",
            )
            self.assertTrue(
                mod._exists_exact_case(repo_root, f"Images/{payload['image']}"),
                f"Resolved niche service image missing on disk: Images/{payload['image']}",
            )

        with self.assertRaises(FileNotFoundError):
            schema_graph.resolve_service_image("nonexistent-service-hero.webp", root=repo_root)

        uss = _load_script("upgrade-service-schema.py", "test_upgrade_service_schema_images")
        for slug, rel_img in uss.SERVICE_IMAGES.items():
            self.assertTrue(
                mod._exists_exact_case(repo_root, f"Images/{rel_img}"),
                f"upgrade-service-schema.py image missing for {slug}: Images/{rel_img}",
            )

    def test_verify_schema_graph_image_existence_checks(self) -> None:
        mod = _load_script("verify-schema-graph.py", "test_verify_schema_images")
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "seo").mkdir()
            (root / "PolicyPages").mkdir()
            (root / "Services").mkdir()
            (root / "Images" / "services").mkdir(parents=True)
            (root / "GalleryImages").mkdir()

            (root / "Images" / "services" / "plumbing-services.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            (root / "GalleryImages" / "Refinished Bathroom_Window.webp").write_bytes(b"RIFF")

            catalog_path = root / "seo" / "service-catalog.json"
            catalog_path.write_text(
                json.dumps(
                    {
                        "services": [
                            {
                                "slug": "plumbing-services",
                                "name": "Plumbing Services",
                                "image": "services/plumbing-services.jpg",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            manifest_path = root / "seo" / "page-manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "pages": [
                            {
                                "pageType": "gallery-project",
                                "slug": "bathroom-tub-window-remodel",
                                "path": "gallery/bathroom-tub-window-remodel.html",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (root / "gallery").mkdir()

            svc_url = "https://www.knightgroup.com/Services/plumbing-services"
            svc_path = root / "Services" / "plumbing-services.html"
            valid_svc_nodes = self._base_nodes(svc_url) + [
                {
                    "@type": "Service",
                    "@id": f"{svc_url}#service",
                    "image": "https://www.knightgroup.com/Images/services/plumbing-services.jpg",
                },
                {
                    "@type": "ImageObject",
                    "@id": f"{svc_url}#primary-image",
                    "url": "https://www.knightgroup.com/Images/services/plumbing-services.jpg",
                    "contentUrl": "https://www.knightgroup.com/Images/services/plumbing-services.jpg",
                },
            ]
            svc_path.write_text(self._sample_html(svc_url, valid_svc_nodes), encoding="utf-8")

            gal_url = "https://www.knightgroup.com/gallery/bathroom-tub-window-remodel"
            gal_path = root / "gallery" / "bathroom-tub-window-remodel.html"
            valid_gal_nodes = self._base_nodes(gal_url) + [
                {"@type": ["CreativeWork", "ImageGallery"], "@id": f"{gal_url}#project"},
                {
                    "@type": "ImageObject",
                    "@id": f"{gal_url}#primary-image",
                    "url": "https://www.knightgroup.com/GalleryImages/Refinished%20Bathroom_Window.webp",
                    "contentUrl": "https://www.knightgroup.com/GalleryImages/Refinished%20Bathroom_Window.webp",
                },
            ]
            gal_path.write_text(self._sample_html(gal_url, valid_gal_nodes), encoding="utf-8")

            with mock.patch.object(mod, "ROOT", root), mock.patch.object(
                mod, "MANIFEST", manifest_path
            ), mock.patch.object(mod, "CORE_REQUIREMENTS", {}):
                # 1) Valid service asset + percent-encoded gallery asset pass
                self.assertEqual(mod.main(["--check", "--quiet"]), 0)

                # 2) Missing legacy /Images/plumbing.jpg fails closed
                broken_nodes = self._base_nodes(svc_url) + [
                    {
                        "@type": "Service",
                        "@id": f"{svc_url}#service",
                        "image": "https://www.knightgroup.com/Images/plumbing.jpg",
                    },
                    {
                        "@type": "ImageObject",
                        "@id": f"{svc_url}#primary-image",
                        "url": "https://www.knightgroup.com/Images/plumbing.jpg",
                    },
                ]
                svc_path.write_text(self._sample_html(svc_url, broken_nodes), encoding="utf-8")
                _, issues = mod.load_types(svc_path, root=root)
                self.assertTrue(any("missing JSON-LD image asset" in issue for issue in issues))
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)

                # 3) Exact-case mismatch fails even on case-insensitive Windows NTFS
                wrong_case_nodes = self._base_nodes(svc_url) + [
                    {
                        "@type": "Service",
                        "@id": f"{svc_url}#service",
                        "image": "https://www.knightgroup.com/images/services/plumbing-services.jpg",
                    },
                    {"@type": "ImageObject", "@id": f"{svc_url}#primary-image"},
                ]
                svc_path.write_text(self._sample_html(svc_url, wrong_case_nodes), encoding="utf-8")
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)

                # 4) Path traversal URL fails closed
                traversal_err = mod.validate_schema_image_url(
                    "https://www.knightgroup.com/Images/../../etc/passwd",
                    root=root,
                )
                self.assertIsNotNone(traversal_err)

                # 4b) Unencoded whitespace in JSON-LD image URL fails closed
                space_err = mod.validate_schema_image_url(
                    "https://www.knightgroup.com/GalleryImages/Refinished Bathroom_Window.webp",
                    root=root,
                )
                self.assertIsNotNone(space_err)
                self.assertIn("unencoded whitespace", space_err)

                # 5) Restore valid HTML, then break seo/service-catalog.json -> fails closed
                svc_path.write_text(self._sample_html(svc_url, valid_svc_nodes), encoding="utf-8")
                self.assertEqual(mod.main(["--check", "--quiet"]), 0)
                catalog_path.write_text(
                    json.dumps(
                        {
                            "services": [
                                {
                                    "slug": "plumbing-services",
                                    "name": "Plumbing Services",
                                    "image": "plumbing.jpg",
                                }
                            ]
                        }
                    ),
                    encoding="utf-8",
                )
                self.assertEqual(mod.main(["--check", "--quiet"]), 1)

    def test_ci_workflow_gates_verify_schema_graph(self) -> None:
        workflow = (SCRIPT_DIR.parent / ".github" / "workflows" / "static-site.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("python -B scripts/verify-schema-graph.py --check", workflow)

    def test_live_repo_passes_verify_schema_graph_check(self) -> None:
        mod = _load_script("verify-schema-graph.py", "test_verify_schema_live")
        self.assertEqual(mod.main(["--check", "--quiet"]), 0)

    def test_schema_graph_percent_encodes_gallery_asset_urls_idempotently(self) -> None:
        sg = _load_script("schema_graph.py", "test_schema_graph_encode_urls")
        raw = "https://www.knightgroup.com/GalleryImages/Refinished Bathroom_Window.webp"
        encoded = "https://www.knightgroup.com/GalleryImages/Refinished%20Bathroom_Window.webp"
        self.assertEqual(sg.encode_asset_url(raw), encoded)
        self.assertEqual(sg.encode_asset_url(encoded), encoded)

        img_obj = sg.build_image_object(
            image_id="https://www.knightgroup.com/gallery/test#primary-image",
            image_url=raw,
            name="Test",
            description="Test desc",
        )
        self.assertEqual(img_obj["url"], encoded)
        self.assertEqual(img_obj["contentUrl"], encoded)

        extracted = sg.extract_gallery_project_image(
            '<div class="kg-gallery-project-images"><figure>'
            '<img src="/GalleryImages/Refinished Bathroom_Window.webp" alt="Bathroom work">'
            "</figure></div>"
        )
        self.assertEqual(extracted, (encoded, "Bathroom work"))


class AuditMetaLengthsTests(unittest.TestCase):
    @staticmethod
    def _page_html(title: str, description: str | None) -> str:
        meta = f'<meta name="description" content="{description}">' if description is not None else ""
        return f"<!DOCTYPE html><html lang='en'><head><title>{title}</title>{meta}</head><body></body></html>"

    def test_excludes_seo_geo_proof_fragments_and_checks_relative_paths(self) -> None:
        mod = _load_script("audit-meta-lengths.py", "test_audit_meta_fragments")
        with tempfile.TemporaryDirectory() as tmp:
            # Put repo inside an ancestor named "admin" to prove relative-path skip logic works
            root = Path(tmp) / "admin" / "repo"
            (root / "seo" / "geo-proof").mkdir(parents=True)
            (root / "seo" / "geo-proof" / "clearwater-handyman.html").write_text(
                "<section><h2>Recent Clearwater handyman jobs</h2></section>",
                encoding="utf-8",
            )
            valid_desc = (
                "Knight Group handyman services in Safety Harbor and Pinellas County, Florida. "
                "Free written quotes from photos with clear scope."
            )
            (root / "about.html").write_text(
                self._page_html("About Knight Group | Handyman", valid_desc),
                encoding="utf-8",
            )
            with mock.patch.object(mod, "ROOT", root):
                result = mod.audit_meta_lengths(root)
                self.assertEqual(result["audited_pages"], 1)
                self.assertEqual(result["missing_desc"], [])
                self.assertEqual(mod.main(["--quiet"]), 0)

    def test_fails_closed_on_missing_short_long_title_bad_and_zero_pages(self) -> None:
        mod = _load_script("audit-meta-lengths.py", "test_audit_meta_failures")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Empty repo fails closed
            with mock.patch.object(mod, "ROOT", root):
                self.assertEqual(mod.main(["--quiet"]), 1)

            (root / "missing.html").write_text(self._page_html("Valid Title", None), encoding="utf-8")
            (root / "short.html").write_text(
                self._page_html("Valid Title", "Too short description."),
                encoding="utf-8",
            )
            (root / "long.html").write_text(
                self._page_html("X" * 65, "A" * 160),
                encoding="utf-8",
            )
            (root / "bad.html").write_text(
                self._page_html(
                    "Valid Title",
                    "Handyman services in Memphis, TN with a long enough description to stay cleanly within length bounds while tripping the bad pattern check.",
                ),
                encoding="utf-8",
            )
            result = mod.audit_meta_lengths(root)
            self.assertEqual(result["audited_pages"], 4)
            self.assertEqual(result["missing_desc"], ["missing.html"])
            self.assertEqual(result["desc_short"], [("short.html", 22)])
            self.assertEqual(result["desc_long"], [("long.html", 160)])
            self.assertEqual(result["title_long"], [("long.html", 65)])
            self.assertEqual(len(result["desc_bad"]), 1)
            with mock.patch.object(mod, "ROOT", root):
                self.assertEqual(mod.main(["--quiet"]), 1)

    def test_policy_pages_meta_descriptions_are_trimmed_and_synced(self) -> None:
        root = SCRIPT_DIR.parent
        meta_json = json.loads((root / "seo" / "meta-descriptions.json").read_text(encoding="utf-8"))
        by_path = {entry["path"]: entry["description"] for entry in meta_json.get("pages", [])}

        for rel in ("PolicyPages/returnpolicy.html", "PolicyPages/terms.html"):
            html_text = (root / rel).read_text(encoding="utf-8")
            desc = re.search(r'<meta name="description" content="([^"]*)"', html_text, re.I)
            og_desc = re.search(r'<meta property="og:description" content="([^"]*)"', html_text, re.I)
            tw_desc = re.search(r'<meta name="twitter:description" content="([^"]*)"', html_text, re.I)
            self.assertIsNotNone(desc, rel)
            self.assertIsNotNone(og_desc, rel)
            self.assertIsNotNone(tw_desc, rel)
            assert desc is not None and og_desc is not None and tw_desc is not None
            value = desc.group(1)
            self.assertGreaterEqual(len(value), 120, rel)
            self.assertLessEqual(len(value), 159, rel)
            self.assertEqual(og_desc.group(1), value, rel)
            self.assertEqual(tw_desc.group(1), value, rel)
            self.assertEqual(by_path.get(rel), value, rel)
            ld_match = re.search(
                r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
                html_text,
                re.S | re.I,
            )
            self.assertIsNotNone(ld_match, rel)
            assert ld_match is not None
            graph = json.loads(ld_match.group(1)).get("@graph", [])
            webpage_nodes = [n for n in graph if isinstance(n, dict) and n.get("@type") == "WebPage"]
            self.assertEqual(len(webpage_nodes), 1, rel)
            self.assertEqual(webpage_nodes[0].get("description"), value, rel)

    def test_ci_workflow_gates_audit_meta_lengths(self) -> None:
        workflow = (SCRIPT_DIR.parent / ".github" / "workflows" / "static-site.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("python -B scripts/audit-meta-lengths.py", workflow)

    def test_live_repo_passes_audit_meta_lengths(self) -> None:
        mod = _load_script("audit-meta-lengths.py", "test_audit_meta_live")
        self.assertEqual(mod.main(["--quiet"]), 0)


class AuditSchemaStrictAndSeoGateTests(unittest.TestCase):
    @staticmethod
    def _wrap_ld(*payloads: dict) -> str:
        blocks = "\n".join(
            f'<script type="application/ld+json">\n{json.dumps(payload, indent=2)}\n</script>'
            for payload in payloads
        )
        return f"<!DOCTYPE html><html lang='en'><head>{blocks}</head><body></body></html>"

    def test_id_reference_stubs_do_not_trigger_duplicate_id_errors(self) -> None:
        mod = _load_script("audit_schema_strict.py", "test_audit_schema_strict_refs")
        with tempfile.TemporaryDirectory() as tmp:
            # Put repo under an ancestor named "admin" to verify relative-path skip logic
            root = Path(tmp) / "admin" / "repo"
            root.mkdir(parents=True)
            graph = {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "Organization",
                        "@id": "https://www.knightgroup.com/#organization",
                        "name": "Knight Group",
                        "founder": {"@id": "https://www.knightgroup.com/#vince-knight"},
                    },
                    {
                        "@type": "Person",
                        "@id": "https://www.knightgroup.com/#vince-knight",
                        "name": "Vincent Knight",
                        "worksFor": {"@id": "https://www.knightgroup.com/#organization"},
                    },
                    {
                        "@type": "HomeAndConstructionBusiness",
                        "@id": "https://www.knightgroup.com/#business",
                        "name": "Knight Group",
                        "parentOrganization": {"@id": "https://www.knightgroup.com/#organization"},
                        "founder": {"@id": "https://www.knightgroup.com/#vince-knight"},
                    },
                    {
                        "@type": "Service",
                        "@id": "https://www.knightgroup.com/sample#service",
                        "name": "Sample Service",
                        "image": "https://www.knightgroup.com/Images/KGHero.webp",
                        "provider": {"@id": "https://www.knightgroup.com/#business"},
                    },
                    {
                        "@type": "ImageObject",
                        "@id": "https://www.knightgroup.com/sample#primary-image",
                        "url": "https://www.knightgroup.com/Images/KGHero.webp",
                    },
                ],
            }
            (root / "sample.html").write_text(self._wrap_ld(graph), encoding="utf-8")
            with mock.patch.object(mod, "ROOT", root):
                audited, issues = mod.audit_html_tree(root)
                self.assertEqual(audited, 1)
                self.assertEqual(issues, {})
                self.assertEqual(mod.main(["--quiet"]), 0)

    def test_true_duplicate_entity_definitions_and_schema_defects_fail_closed(self) -> None:
        mod = _load_script("audit_schema_strict.py", "test_audit_schema_strict_fail")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Empty tree fails closed
            with mock.patch.object(mod, "ROOT", root):
                self.assertEqual(mod.main(["--quiet"]), 1)

            # 1) Duplicate entity definition within one @graph
            dup_same_block = {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "Organization", "@id": "https://www.knightgroup.com/#organization", "name": "A"},
                    {"@type": "Organization", "@id": "https://www.knightgroup.com/#organization", "name": "B"},
                ],
            }
            (root / "dup-same.html").write_text(self._wrap_ld(dup_same_block), encoding="utf-8")

            # 2) Duplicate entity definition across two JSON-LD blocks (including len > 1 without @type)
            block_one = {"@context": "https://schema.org", "@type": "Organization", "@id": "https://www.knightgroup.com/#org", "name": "A"}
            block_two = {"@context": "https://schema.org", "@id": "https://www.knightgroup.com/#org", "name": "B"}
            (root / "dup-cross.html").write_text(self._wrap_ld(block_one, block_two), encoding="utf-8")

            # 3) Missing Service image/name, empty FAQPage, empty ImageObject, and .html URL
            defects = {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": ["Service"], "@id": "https://www.knightgroup.com/bad.html#service"},
                    {"@type": "FAQPage", "@id": "https://www.knightgroup.com/bad#faq", "mainEntity": []},
                    {"@type": "ImageObject", "@id": "https://www.knightgroup.com/bad#img"},
                ],
            }
            (root / "defects.html").write_text(self._wrap_ld(defects), encoding="utf-8")

            audited, issues = mod.audit_html_tree(root)
            self.assertEqual(audited, 3)
            self.assertTrue(any("duplicate @id" in m for m in issues["dup-same.html"]))
            self.assertTrue(any("duplicate @id" in m for m in issues["dup-cross.html"]))
            defect_msgs = "\n".join(issues["defects.html"])
            self.assertIn("schema contains .html in URL", defect_msgs)
            self.assertIn("Service missing name", defect_msgs)
            self.assertIn("Service missing image", defect_msgs)
            self.assertIn("FAQPage missing mainEntity", defect_msgs)
            self.assertIn("ImageObject missing url/contentUrl", defect_msgs)
            with mock.patch.object(mod, "ROOT", root):
                self.assertEqual(mod.main(["--quiet"]), 1)

    def test_audit_image_refs_cross_platform_and_exact_case(self) -> None:
        mod = _load_script("audit_image_refs.py", "test_audit_image_refs_portable")
        source = (SCRIPT_DIR / "audit_image_refs.py").read_text(encoding="utf-8")
        self.assertNotIn('rel.replace("/", "\\\\")', source)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "scripts" / "site"
            (root / "Images").mkdir(parents=True)
            (root / "Images" / "Hero.webp").write_bytes(b"RIFF")
            (root / "ok.html").write_text('<img src="/Images/Hero.webp" alt="ok">', encoding="utf-8")
            with mock.patch.object(mod, "ROOT", root):
                self.assertEqual(mod.main(), 0)

            (root / "bad-case.html").write_text('<img src="/Images/hero.webp" alt="bad">', encoding="utf-8")
            with mock.patch.object(mod, "ROOT", root):
                self.assertEqual(mod.main(), 1)

    def test_seo_audit_includes_strict_schema_and_ci_workflow_gates_both(self) -> None:
        seo_source = (SCRIPT_DIR / "seo-audit.py").read_text(encoding="utf-8")
        self.assertIn('"audit_schema_strict.py"', seo_source)
        self.assertIn('"-B"', seo_source)

        workflow = (SCRIPT_DIR.parent / ".github" / "workflows" / "static-site.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("python -B scripts/audit_schema_strict.py", workflow)
        self.assertIn("python -B scripts/seo-audit.py", workflow)

    def test_live_repo_passes_audit_schema_strict(self) -> None:
        mod = _load_script("audit_schema_strict.py", "test_audit_schema_strict_live")
        self.assertEqual(mod.main(["--quiet"]), 0)


class WindowsSubprocessHygieneTests(unittest.TestCase):
    HARDENED_SCRIPTS = (
        "build-sitemap.py",
        "validate-static-site.py",
        "seo-audit.py",
        "build-before-after-composite.py",
        "build-homepage-job-carousel.py",
        "build-seo-pages.py",
        "publish-before-after-gallery.py",
        "publish-before-after-batch.py",
    )

    def test_hardened_scripts_pass_creationflags_on_every_subprocess_call(self) -> None:
        for script_name in self.HARDENED_SCRIPTS:
            path = SCRIPT_DIR / script_name
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            found_call = False
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fn = node.func
                if (
                    isinstance(fn, ast.Attribute)
                    and isinstance(fn.value, ast.Name)
                    and fn.value.id == "subprocess"
                    and fn.attr in {"run", "Popen", "check_output", "check_call", "call"}
                ):
                    found_call = True
                    kw_names = {kw.arg for kw in node.keywords}
                    self.assertIn(
                        "creationflags",
                        kw_names,
                        f"{script_name}:{node.lineno} missing creationflags on subprocess.{fn.attr}",
                    )
            self.assertTrue(found_call, f"Expected subprocess call in {script_name}")


class TabletHeaderBrandLockupCssTests(unittest.TestCase):
    CSS_DIR = SCRIPT_DIR.parent / "CSS"

    def test_tablet_header_brand_lockup_is_not_clipped_in_source_or_minified_css(self) -> None:
        css_files = (
            "header.css",
            "header.min.css",
            "kg-redesign.css",
            "kg-redesign.min.css",
        )
        for name in css_files:
            content = (self.CSS_DIR / name).read_text(encoding="utf-8")
            compact = re.sub(r"\s+", "", content)
            self.assertNotIn(
                "max-width:min(140px,34vw)",
                compact,
                f"{name} re-introduced 140px tablet .company-name clip cap",
            )
            self.assertNotIn(
                "#header-include.logo-section{min-width:0;flex:01auto;overflow:hidden}",
                compact,
                f"{name} re-introduced overflow:hidden on tablet #header-include .logo-section",
            )
            self.assertIn(
                ".company-name",
                content,
                f"{name} missing .company-name rule",
            )
            self.assertIn(
                "max-width:none",
                compact,
                f"{name} missing uncapped max-width:none for .company-name",
            )
            self.assertIn(
                "overflow:visible",
                compact,
                f"{name} missing overflow:visible guard for tablet .logo-section",
            )

        header_css = re.sub(r";}", "}", re.sub(r"\s+", "", (self.CSS_DIR / "header.css").read_text(encoding="utf-8")))
        header_min = re.sub(r";}", "}", re.sub(r"\s+", "", (self.CSS_DIR / "header.min.css").read_text(encoding="utf-8")))
        for label, compact in (("header.css", header_css), ("header.min.css", header_min)):
            self.assertNotIn("max-width:190px", compact, f"{label} still caps .company-name at 190px")
            self.assertIn(
                "@media(max-width:600px){#header-include.header-actions.kg-header-estimate{display:none!important}#header-include.logo-section.company-name{display:none!important}}",
                compact,
                f"{label} broke mobile <=600px .company-name hiding rule",
            )


class OpsPathsAndHelperScriptsTests(unittest.TestCase):
    def test_htm_and_vendor_info_resolution_precedence_and_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_root = base / "All Client Websites" / "KnightGroupWebsite"
            repo_root.mkdir(parents=True)

            auto_htm = base / "HandymanTicketManager"
            (auto_htm / "ticket_manager").mkdir(parents=True)
            auto_vendor = auto_htm / "Vendor Info"
            auto_vendor.mkdir(parents=True)

            legacy_htm = base / "Handyman Ticket Manager"
            (legacy_htm / "ticket_manager").mkdir(parents=True)
            (legacy_htm / "Vendor Info").mkdir(parents=True)

            cli_htm = base / "cli-htm"
            (cli_htm / "Vendor Info").mkdir(parents=True)
            env_htm = base / "env-htm"
            (env_htm / "Vendor Info").mkdir(parents=True)
            cli_vendor = base / "cli-vendor"
            cli_vendor.mkdir()
            env_vendor = base / "env-vendor"
            env_vendor.mkdir()

            self.assertEqual(
                ops_paths.resolve_htm_root(
                    cli_root=cli_htm,
                    env={"KG_HTM_ROOT": str(env_htm)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                cli_htm,
            )
            self.assertEqual(
                ops_paths.resolve_htm_root(
                    env={"KG_HTM_ROOT": str(env_htm), "HTM_ROOT": str(cli_htm)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                env_htm,
            )
            self.assertEqual(
                ops_paths.resolve_htm_root(
                    env={"KG_HTM_ROOT": "", "HTM_ROOT": str(env_htm)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                env_htm,
            )
            # Prefers HandymanTicketManager over legacy spaced name when both exist.
            self.assertEqual(
                ops_paths.resolve_htm_root(
                    env={},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                auto_htm.resolve(),
            )

            # Vendor Info precedence: --vendor-info > KG_VENDOR_INFO_DIR > --htm-root > KG_HTM_ROOT > auto
            self.assertEqual(
                ops_paths.resolve_vendor_info_dir(
                    cli_dir=cli_vendor,
                    cli_htm_root=cli_htm,
                    env={"KG_VENDOR_INFO_DIR": str(env_vendor), "KG_HTM_ROOT": str(env_htm)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                cli_vendor,
            )
            self.assertEqual(
                ops_paths.resolve_vendor_info_dir(
                    cli_htm_root=cli_htm,
                    env={"KG_VENDOR_INFO_DIR": str(env_vendor)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                env_vendor,
            )
            self.assertEqual(
                ops_paths.resolve_vendor_info_dir(
                    cli_htm_root=cli_htm,
                    env={},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                cli_htm / "Vendor Info",
            )
            self.assertEqual(
                ops_paths.resolve_vendor_info_dir(
                    env={"KG_HTM_ROOT": str(env_htm)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                env_htm / "Vendor Info",
            )
            self.assertEqual(
                ops_paths.resolve_vendor_info_dir(
                    env={},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                ),
                auto_vendor.resolve(),
            )

            missing = base / "does-not-exist"
            with self.assertRaises(FileNotFoundError):
                ops_paths.resolve_htm_root(
                    cli_root=missing,
                    env={},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                )
            with self.assertRaises(FileNotFoundError):
                ops_paths.resolve_vendor_info_dir(
                    env={"KG_VENDOR_INFO_DIR": str(missing)},
                    repo_root=repo_root,
                    include_platform_defaults=False,
                )

    def test_ops_paths_platform_defaults_prefer_c_knightapps_and_skip_on_posix(self) -> None:
        fake_repo = Path("/workspace/All Client Websites/KnightGroupWebsite")
        htm_posix = [str(p).replace("\\", "/") for p in ops_paths.iter_htm_candidates(fake_repo, is_windows=False)]
        self.assertNotIn("C:/KnightApps/HandymanTicketManager", htm_posix)
        self.assertNotIn("E:/Handyman Ticket Manager", htm_posix)

        htm_win = [str(p).replace("\\", "/") for p in ops_paths.iter_htm_candidates(fake_repo, is_windows=True)]
        self.assertLess(
            htm_win.index("C:/KnightApps/HandymanTicketManager"),
            htm_win.index("E:/Handyman Ticket Manager"),
        )

        outreach_posix = [
            str(p).replace("\\", "/")
            for p in ops_paths.iter_outreach_candidates(fake_repo, is_windows=False)
        ]
        self.assertNotIn("C:/KnightApps/KnightLogics-Growth-System/CRM/OutreachEngine", outreach_posix)
        self.assertNotIn("E:/KnightLogics-Growth-System/CRM/OutreachEngine", outreach_posix)

        outreach_win = [
            str(p).replace("\\", "/")
            for p in ops_paths.iter_outreach_candidates(fake_repo, is_windows=True)
        ]
        self.assertLess(
            outreach_win.index("C:/KnightApps/KnightLogics-Growth-System/CRM/OutreachEngine"),
            outreach_win.index("E:/KnightLogics-Growth-System/CRM/OutreachEngine"),
        )

        mainsite_win = [
            str(p).replace("\\", "/")
            for p in ops_paths.iter_mainsite_candidates(fake_repo, is_windows=True)
        ]
        self.assertLess(
            mainsite_win.index("C:/KnightApps/KnightLogics-Growth-System/MainSite"),
            mainsite_win.index("E:/KnightLogics-Growth-System/MainSite"),
        )

    def test_sync_vendor_packet_supports_cli_vendor_info_and_readme_only(self) -> None:
        import zipfile

        mod = _load_script("sync-vendor-packet.py", "test_sync_vendor_packet_portable")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            vendor_src = base / "Vendor Info"
            vendor_src.mkdir()
            for src_name, _dest_name, _label in mod.PUBLIC_DOCS:
                (vendor_src / src_name).write_bytes(b"%PDF-1.4\n%%EOF\n")

            site_vendor = base / "site" / "vendor"
            mod.ROOT = base / "site"
            mod.SITE_VENDOR = site_vendor
            mod.VENDOR_INFO = None

            with mock.patch.object(mod, "redact_personal_gmail", side_effect=lambda b: b):
                self.assertEqual(mod.main(["--vendor-info", str(vendor_src)]), 0)

            zip_path = site_vendor / mod.ZIP_NAME
            self.assertTrue(zip_path.is_file())
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
            self.assertIn("README.txt", names)
            for _src_name, dest_name, _label in mod.PUBLIC_DOCS:
                self.assertIn(dest_name, names)

            # --readme-only succeeds without any Vendor Info directory available
            with mock.patch.object(
                mod,
                "resolve_vendor_info_dir",
                side_effect=AssertionError("should not resolve Vendor Info in --readme-only mode"),
            ):
                self.assertEqual(mod.main(["--readme-only"]), 0)

            # Missing --vendor-info fails closed
            with self.assertRaises(FileNotFoundError):
                mod.main(["--vendor-info", str(base / "missing-vendor")])

    def test_serp_meta_research_loads_key_from_env_var_cli_file_and_autodetect(self) -> None:
        mod = _load_script("serp-meta-research.py", "test_serp_meta_research_portable")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_root = base / "All Client Websites" / "KnightGroupWebsite"
            repo_root.mkdir(parents=True)
            auto_outreach = base / "KnightLogics-Growth-System" / "CRM" / "OutreachEngine"
            auto_outreach.mkdir(parents=True)
            (auto_outreach / ".env").write_text('SERPER_API_KEY="auto-key-123"\n', encoding="utf-8")

            cli_env = base / "custom.env"
            cli_env.write_text("SERPER_API_KEY=cli-key-456\n", encoding="utf-8")

            mod.ROOT = repo_root
            mod.OUTREACH_ENV = None

            # Direct SERPER_API_KEY env var works with zero external checkout
            self.assertEqual(
                mod.load_serper_key(
                    env={"SERPER_API_KEY": "direct-env-token"},
                    include_platform_defaults=False,
                ),
                "direct-env-token",
            )
            # --env-file overrides SERPER_API_KEY env var
            self.assertEqual(
                mod.load_serper_key(
                    cli_env_file=cli_env,
                    env={"SERPER_API_KEY": "direct-env-token"},
                    include_platform_defaults=False,
                ),
                "cli-key-456",
            )
            # Ancestor auto-detection finds OutreachEngine/.env
            self.assertEqual(
                mod.load_serper_key(
                    env={},
                    include_platform_defaults=False,
                ),
                "auto-key-123",
            )
            # Explicit missing --env-file fails closed
            with self.assertRaises(FileNotFoundError):
                mod.load_serper_key(
                    cli_env_file=base / "missing.env",
                    env={"SERPER_API_KEY": "direct-env-token"},
                    include_platform_defaults=False,
                )

    def test_export_gallery_after_stills_imports_cleanly_and_loads_htm_lazily(self) -> None:
        mod = _load_script("export_gallery_after_stills.py", "test_export_after_stills_portable")
        self.assertEqual(mod.group_hash("before-after-demo-1234abc"), "1234abc")

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_root = base / "All Client Websites" / "KnightGroupWebsite"
            repo_root.mkdir(parents=True)
            htm_root = base / "HandymanTicketManager"
            pkg = htm_root / "ticket_manager"
            pkg.mkdir(parents=True)
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "photos.py").write_text(
                "from pathlib import Path\n"
                "def photo_file_path(ticket, name):\n"
                "    return Path(ticket) / name\n",
                encoding="utf-8",
            )
            (pkg / "state_paths.py").write_text(
                "from pathlib import Path\n"
                "def tickets_db_path():\n"
                "    return Path('synthetic.db')\n",
                encoding="utf-8",
            )

            mod.ROOT = repo_root
            mod.HTM_ROOT = None

            saved_modules = {
                name: sys.modules.pop(name)
                for name in list(sys.modules)
                if name == "ticket_manager" or name.startswith("ticket_manager.")
            }
            saved_path = list(sys.path)
            try:
                resolved, photo_fn, db_fn = mod.load_ticket_manager(
                    env={},
                    include_platform_defaults=False,
                )
                self.assertEqual(resolved, htm_root.resolve())
                self.assertEqual(photo_fn("T-1", "a.jpg"), Path("T-1") / "a.jpg")
                self.assertEqual(db_fn(), Path("synthetic.db"))

                with self.assertRaises(FileNotFoundError):
                    mod.load_ticket_manager(
                        htm_root=base / "missing-htm",
                        env={},
                        include_platform_defaults=False,
                    )
            finally:
                sys.path[:] = saved_path
                for name in list(sys.modules):
                    if name == "ticket_manager" or name.startswith("ticket_manager."):
                        sys.modules.pop(name, None)
                sys.modules.update(saved_modules)

    def test_ops_helper_scripts_contain_no_hardcoded_drive_letter_paths(self) -> None:
        drive_pattern = re.compile(r"""['"][A-Za-z]:[/\\]""")
        target_scripts = (
            "sync-vendor-packet.py",
            "serp-meta-research.py",
            "export_gallery_after_stills.py",
            "knight-group-weekly-growth.ps1",
            "knight-group-weekly-seo.ps1",
            "apply-call-cta.ps1",
            "debug-hero-faithworks.js",
            "debug-hero-layout.js",
            "run-gbp-review-sync_hidden.vbs",
        )
        for script_name in target_scripts:
            source = (SCRIPT_DIR / script_name).read_text(encoding="utf-8")
            matches = drive_pattern.findall(source)
            self.assertEqual(
                matches,
                [],
                f"{script_name} still contains hardcoded drive-letter path(s): {matches}",
            )

    def test_operational_docs_use_c_knightapps_and_env_conventions_not_e_drive(self) -> None:
        repo_root = SCRIPT_DIR.parent
        legacy_e_pattern = re.compile(r"\b[Ee]:[/\\]")
        ops_docs = (
            "AGENTS.md",
            "docs/AUTOMATION.md",
            "docs/GBP-GSC-AUTOMATION-SETUP.md",
            "docs/MONTHLY-SEO-MONITOR.md",
            "docs/SEO-AUTHORITY-REPORTING.md",
            "docs/QUERY-PAGE-MAP.md",
        )
        for rel_path in ops_docs:
            content = (repo_root / rel_path).read_text(encoding="utf-8")
            matches = legacy_e_pattern.findall(content)
            self.assertEqual(
                matches,
                [],
                f"{rel_path} still contains legacy E: drive path reference(s): {matches}",
            )

        agents_md = (repo_root / "AGENTS.md").read_text(encoding="utf-8")
        for expected in (
            r"C:\KnightApps\Website Audit\GSC",
            r"C:\KnightApps\All Client Websites\KnightGroupWebsite",
            "KG_WEBSITE_ROOT",
            "KG_HTM_ROOT",
            "KG_GROWTH_ROOT",
            "KG_SMM_ROOT",
            "scripts/ops_paths.py",
            "scripts/Resolve-OpsPaths.ps1",
            "scripts/smm_paths.py",
        ):
            self.assertIn(expected, agents_md, f"AGENTS.md missing expected convention: {expected}")

        automation_md = (repo_root / "docs/AUTOMATION.md").read_text(encoding="utf-8")
        for expected in (
            r"C:\KnightApps\All Client Websites\KnightGroupWebsite",
            r"C:\KnightApps\HandymanTicketManager",
            r"C:\KnightApps\KnightLogics-Growth-System",
            "KG_WEBSITE_ROOT",
            "KG_HTM_ROOT",
            "KG_GROWTH_ROOT",
            "KG_SMM_ROOT",
            "scripts/ops_paths.py",
            "scripts/Resolve-OpsPaths.ps1",
            "scripts/smm_paths.py",
        ):
            self.assertIn(expected, automation_md, f"docs/AUTOMATION.md missing expected convention: {expected}")

        monthly_md = (repo_root / "docs/MONTHLY-SEO-MONITOR.md").read_text(encoding="utf-8")
        self.assertIn(r"C:\KnightApps\Website Audit\GSC", monthly_md)
        self.assertIn("gsc-audit/2026-08-19/CONTROL-GROUP.md", monthly_md)

        authority_md = (repo_root / "docs/SEO-AUTHORITY-REPORTING.md").read_text(encoding="utf-8")
        self.assertIn(r"C:\KnightApps\Website Audit\GSC", authority_md)
        self.assertNotIn("GSC Auditer", authority_md)

        query_map_md = (repo_root / "docs/QUERY-PAGE-MAP.md").read_text(encoding="utf-8")
        self.assertIn("gsc-audit/2026-08-19/CONTROL-GROUP.md", query_map_md)

    def test_powershell_ops_path_resolver_and_syntax_on_windows(self) -> None:
        if os.name != "nt":
            self.skipTest("PowerShell Windows path resolution test runs on Windows hosts")

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            site_root = base / "All Client Websites" / "KnightGroupWebsite"
            site_root.mkdir(parents=True)
            mainsite = base / "KnightLogics-Growth-System" / "MainSite"
            (mainsite / "scripts").mkdir(parents=True)
            (mainsite / "scripts" / "gsc_api.py").write_text("# stub\n", encoding="utf-8")
            outreach = base / "KnightLogics-Growth-System" / "CRM" / "OutreachEngine"
            outreach.mkdir(parents=True)
            (outreach / "serp_intel.py").write_text("# stub\n", encoding="utf-8")

            env_mainsite = base / "env-mainsite"
            env_mainsite.mkdir()
            env_outreach = base / "env-outreach"
            env_outreach.mkdir()

            resolver_path = SCRIPT_DIR / "Resolve-OpsPaths.ps1"
            ps_scripts = [
                str(SCRIPT_DIR / name)
                for name in (
                    "Resolve-OpsPaths.ps1",
                    "knight-group-weekly-growth.ps1",
                    "knight-group-weekly-seo.ps1",
                    "apply-call-cta.ps1",
                )
            ]
            ps_command = (
                "$ErrorActionPreference = 'Stop'; "
                f"$scripts = @({', '.join(repr(p) for p in ps_scripts)}); "
                "foreach ($p in $scripts) { "
                "  $tokens = $null; $errs = $null; "
                "  [void][System.Management.Automation.Language.Parser]::ParseFile($p, [ref]$tokens, [ref]$errs); "
                "  if ($errs.Count -gt 0) { throw \"Parse error in ${p}: $($errs[0].Message)\" } "
                "}; "
                f". {repr(str(resolver_path))}; "
                f"$autoMain = Resolve-KgMainSiteRoot -SiteRoot {repr(str(site_root))} -NoPlatformDefaults; "
                f"$autoOut = Resolve-KgOutreachRoot -SiteRoot {repr(str(site_root))} -NoPlatformDefaults; "
                f"$env:KG_MAINSITE_ROOT = {repr(str(env_mainsite))}; "
                f"$env:KG_OUTREACH_ROOT = {repr(str(env_outreach))}; "
                f"$envMain = Resolve-KgMainSiteRoot -SiteRoot {repr(str(site_root))} -NoPlatformDefaults; "
                f"$envOut = Resolve-KgOutreachRoot -SiteRoot {repr(str(site_root))} -NoPlatformDefaults; "
                "Write-Output (@{autoMain=$autoMain; autoOut=$autoOut; envMain=$envMain; envOut=$envOut} | ConvertTo-Json -Compress)"
            )
            clean_env = {
                k: v
                for k, v in os.environ.items()
                if k
                not in {
                    "KG_MAINSITE_ROOT",
                    "KL_MAINSITE_ROOT",
                    "KG_OUTREACH_ROOT",
                    "OUTREACH_ROOT",
                    "KG_GROWTH_ROOT",
                    "KNIGHTLOGICS_GROWTH_ROOT",
                }
            }
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_command],
                capture_output=True,
                text=True,
                env=clean_env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self.assertEqual(result.returncode, 0, f"stdout={result.stdout}\nstderr={result.stderr}")
            parsed = json.loads(result.stdout.strip())
            self.assertEqual(Path(parsed["autoMain"]).resolve(), mainsite.resolve())
            self.assertEqual(Path(parsed["autoOut"]).resolve(), outreach.resolve())
            self.assertEqual(Path(parsed["envMain"]).resolve(), env_mainsite.resolve())
            self.assertEqual(Path(parsed["envOut"]).resolve(), env_outreach.resolve())


class CssVersionsAndInlineCriticalHeaderTests(unittest.TestCase):
    REPO_ROOT = SCRIPT_DIR.parent

    def setUp(self) -> None:
        self.sync_mod = _load_script("sync-css-versions.py", "sync_css_versions_test_mod")
        self.versions_mod = _load_script("asset_versions.py", "asset_versions_test_mod")

    def test_sync_html_content_normalizes_versions_and_inline_critical_styles_idempotently(self) -> None:
        sample_index = (
            '<!DOCTYPE html><html><head>'
            '<link rel="preload" as="style" href="/CSS/header.min.css?v=20261005-nav">'
            '<link rel="stylesheet" href="../CSS/kg-redesign.css?v=20261205-tier0">'
            '<style>'
            + self.sync_mod.LEGACY_BASE_COMPANY_NAME
            + "@media (max-width:1200px){"
            + self.sync_mod.LEGACY_INDEX_TABLET_LOCKUP
            + "{.hamburger{display:none!important}}"
            + "</style>"
            '<script src="../JS/includes.min.js?v=20261221-turnstile" defer></script>'
            '<script src="/JS/kg-redesign.js?v=20260701-unified-includes" defer></script>'
            '<script src="../JS/kg-redesign.min.js?v=20260622-compact-buttons" defer></script>'
            '<script src="/JS/kg-analytics.js?v=20260912-lead"></script>'
            '<script src="../JS/kg-analytics.min.js?v=20261205-tier0" defer></script>'
            '<script src="/JS/kg-site-config.js" defer></script>'
            '<script src="../JS/kg-form-guard.js?v=20261219-tier0" defer></script>'
            '<script src="/JS/kg-nav-mega.js?v=20260624-mobile-submenu-fix" defer></script>'
            "</head><body></body></html>"
        )
        synced = self.sync_mod.sync_html_content(sample_index)
        self.assertIn(f'href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}"', synced)
        self.assertIn(f'href="/CSS/kg-redesign.min.css?v={self.versions_mod.REDESIGN_CSS_VERSION}"', synced)
        self.assertIn(f'src="/JS/includes.min.js?v={self.versions_mod.INCLUDES_JS_VERSION}"', synced)
        self.assertEqual(
            synced.count(
                f'<script src="/JS/kg-redesign.min.js?v={self.versions_mod.REDESIGN_JS_VERSION}" defer></script>'
            ),
            2,
        )
        self.assertNotIn("kg-redesign.js", synced)
        self.assertNotIn("../JS/kg-redesign", synced)
        self.assertIn(
            f'<script src="/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}"></script>',
            synced,
        )
        self.assertIn(
            f'<script src="/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}" defer></script>',
            synced,
        )
        self.assertIn(
            f'<script src="/JS/kg-site-config.js?v={self.versions_mod.TURNSTILE_JS_VERSION}" defer></script>',
            synced,
        )
        self.assertIn(
            f'<script src="/JS/kg-form-guard.js?v={self.versions_mod.TURNSTILE_JS_VERSION}" defer></script>',
            synced,
        )
        self.assertIn(
            f'<script src="/JS/kg-nav-mega.js?v={self.versions_mod.NAV_MEGA_JS_VERSION}" defer></script>',
            synced,
        )
        self.assertNotIn("kg-form-guard.js?v=20261219-tier0", synced)
        self.assertNotIn("kg-nav-mega.js?v=20260624-mobile-submenu-fix", synced)
        self.assertNotIn("/JS/kg-analytics.js", synced)
        self.assertNotIn("kg-analytics.min.js?v=20261205-tier0", synced)
        self.assertNotIn("kg-redesign.min.css?v=20261205-tier0", synced)
        self.assertNotIn("max-width:190px", synced)
        self.assertIn("max-width:none", synced)
        self.assertIn(".company-name__suffix{", synced)
        self.assertIn("#header-include .logo-section .company-name{display:inline-flex", synced)
        self.assertIn(
            "@media (max-width:600px){#header-include .header-actions .kg-header-estimate{display:none!important}"
            "#header-include .logo-section .company-name{display:none!important}}",
            synced,
        )
        self.assertEqual(self.sync_mod.check_inline_critical_invariants("index.html", synced), [])
        # Idempotent on second pass.
        self.assertEqual(self.sync_mod.sync_html_content(synced), synced)

        sample_shared = (
            '<html><head><link rel="stylesheet" href="/CSS/header.min.css">'
            "<style>"
            + self.sync_mod.LEGACY_BASE_COMPANY_NAME
            + "@media (max-width:1200px){"
            + self.sync_mod.LEGACY_SHARED_TABLET_LOCKUP
            + "{.hamburger{display:none!important}}</style></head></html>"
        )
        synced_shared = self.sync_mod.sync_html_content(sample_shared)
        self.assertIn(f'href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}"', synced_shared)
        self.assertEqual(self.sync_mod.check_inline_critical_invariants("galleries.html", synced_shared), [])

    def test_header_include_asset_invariant_fails_closed_when_header_or_nav_fit_assets_missing(self) -> None:
        bare_page = (
            '<!DOCTYPE html><html><head><title>Thank You</title></head>'
            '<body><div id="header-include"></div>'
            f'<script src="/JS/includes.min.js?v={self.versions_mod.INCLUDES_JS_VERSION}" defer></script>'
            "</body></html>"
        )
        issues = self.sync_mod.check_header_include_assets("thank-you.html", bare_page)
        self.assertTrue(any("header.min.css" in i for i in issues))
        self.assertTrue(any("kg-redesign.min.css" in i for i in issues))
        self.assertTrue(any("/JS/kg-redesign.min.js" in i for i in issues))

        unminified_page = (
            "<!DOCTYPE html><html><head>"
            f'<link rel="stylesheet" href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}">'
            f'<link id="kg-redesign-css" rel="stylesheet" href="/CSS/kg-redesign.min.css?v={self.versions_mod.REDESIGN_CSS_VERSION}">'
            '<script src="/JS/kg-redesign.js?v=20260701-unified-includes" defer></script>'
            "</head><body>"
            '<div id="header-include"></div>'
            f'<script src="/JS/includes.min.js?v={self.versions_mod.INCLUDES_JS_VERSION}" defer></script>'
            "</body></html>"
        )
        unminified_issues = self.sync_mod.check_header_include_assets("PolicyPages/privacy-policy.html", unminified_page)
        self.assertTrue(any("/JS/kg-redesign.min.js" in i for i in unminified_issues))

        complete_page = (
            "<!DOCTYPE html><html><head>"
            f'<link rel="stylesheet" href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}">'
            f'<link id="kg-redesign-css" rel="stylesheet" href="/CSS/kg-redesign.min.css?v={self.versions_mod.REDESIGN_CSS_VERSION}">'
            f'<script src="/JS/kg-redesign.min.js?v={self.versions_mod.REDESIGN_JS_VERSION}" defer></script>'
            "</head><body>"
            '<div id="header-include"></div>'
            f'<script src="/JS/includes.min.js?v={self.versions_mod.INCLUDES_JS_VERSION}" defer></script>'
            "</body></html>"
        )
        self.assertEqual(self.sync_mod.check_header_include_assets("thank-you.html", complete_page), [])

        no_header_page = "<!DOCTYPE html><html><head><title>404</title></head><body><main>Not found</main></body></html>"
        self.assertEqual(self.sync_mod.check_header_include_assets("404.html", no_header_page), [])

    def test_turnstile_guard_asset_invariant_fails_closed_when_scripts_missing_or_stale(self) -> None:
        missing_scripts = (
            '<!DOCTYPE html><html><head><title>Contact</title></head>'
            '<body><form action="https://kg-contact-turnstile.knightlogics.workers.dev" data-kg-guard></form></body></html>'
        )
        issues = self.sync_mod.check_turnstile_guard_assets("contact.html", missing_scripts)
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("kg-site-config.js" in i for i in issues))
        self.assertTrue(any("kg-form-guard.js" in i for i in issues))

        stale_scripts = (
            '<!DOCTYPE html><html><head>'
            '<script src="/JS/kg-site-config.js" defer></script>'
            '<script src="/JS/kg-form-guard.js?v=20261219-tier0" defer></script>'
            '</head><body><form data-kg-guard></form></body></html>'
        )
        stale_issues = self.sync_mod.check_turnstile_guard_assets("booking.html", stale_scripts)
        self.assertEqual(len(stale_issues), 2)

        canonical_scripts = (
            "<!DOCTYPE html><html><head>"
            f'<script src="/JS/kg-site-config.js?v={self.versions_mod.TURNSTILE_JS_VERSION}" defer></script>'
            f'<script src="/JS/kg-form-guard.js?v={self.versions_mod.TURNSTILE_JS_VERSION}" defer></script>'
            '</head><body><form action="https://kg-contact-turnstile.knightlogics.workers.dev" data-kg-guard></form></body></html>'
        )
        self.assertEqual(self.sync_mod.check_turnstile_guard_assets("contact.html", canonical_scripts), [])

        no_form = "<!DOCTYPE html><html><head><title>Policy</title></head><body><main>Text</main></body></html>"
        self.assertEqual(self.sync_mod.check_turnstile_guard_assets("PolicyPages/terms.html", no_form), [])

    def test_canonical_redirect_normalization_and_redirect_stub_hygiene_guards(self) -> None:
        relative_html = (
            '<!DOCTYPE html><html><head>'
            '<script src="../JS/canonical-redirect.js"></script>'
            '<script src="JS/canonical-redirect.js?v=old"></script>'
            "</head><body></body></html>"
        )
        synced = self.sync_mod.sync_html_content(relative_html)
        self.assertEqual(synced.count('src="/JS/canonical-redirect.js"'), 2)
        self.assertNotIn("../JS/canonical-redirect.js", synced)
        self.assertNotIn("?v=old", synced)

        bloated_stub = (
            '<!DOCTYPE html><html><head>'
            '<meta http-equiv="refresh" content="0; url=https://www.knightgroup.com/Services/custom-projects">'
            '<link rel="preload" as="fetch" href="../header.html?v=20260530-social-cleanup" crossorigin>'
            "<style>#header-include{min-height:96px}.company-name{color:#fff}</style>"
            '<link rel="preload" as="style" href="/CSS/hero-fx.min.css">'
            "</head><body><p>Redirecting...</p></body></html>"
        )
        stub_issues = self.sync_mod.check_redirect_stub_and_preload_hygiene(
            "Services/handcraftedfurniture&resins.html", bloated_stub
        )
        self.assertEqual(len(stub_issues), 3)
        self.assertTrue(any("header.html" in item for item in stub_issues))
        self.assertTrue(any("header critical CSS" in item for item in stub_issues))
        self.assertTrue(any("hero-fx" in item for item in stub_issues))

        clean_stub = (
            '<!DOCTYPE html><html><head>'
            '<meta http-equiv="refresh" content="0; url=https://www.knightgroup.com/Services/custom-projects">'
            '<script>window.location.replace("https://www.knightgroup.com/Services/custom-projects");</script>'
            f'<script src="/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}"></script>'
            "</head><body><p>Redirecting...</p></body></html>"
        )
        self.assertEqual(
            self.sync_mod.check_redirect_stub_and_preload_hygiene(
                "Services/handcraftedfurniture&resins.html", clean_stub
            ),
            [],
        )

    def test_inline_partial_prefetch_sync_and_relative_images_guards(self) -> None:
        stale_inline = (
            "<!DOCTYPE html><html><head>"
            "<script>(function(){window.__kgPartialCache=window.__kgPartialCache||{};"
            "var v='20260101-stale';['/header.html?v='+v,'/footer.html?v='+v].forEach(function(p){});})();</script>"
            '<link rel="icon" type="image/png" sizes="32x32" href="../Images/favicon-32x32.png">'
            '<source srcset="../Images/knight-hero-cutout-400w.webp 400w, ../Images/knight-hero-cutout-680w.webp 680w">'
            '<img src="../Images/services/general-repairs.webp" alt="">'
            "</head><body></body></html>"
        )
        prefetch_issues = self.sync_mod.check_inline_partial_prefetch_invariants("index.html", stale_inline)
        self.assertEqual(len(prefetch_issues), 1)
        self.assertIn("20260101-stale", prefetch_issues[0])

        img_issues = self.sync_mod.check_relative_image_paths("Services/general-repairs.html", stale_inline)
        self.assertEqual(len(img_issues), 1)
        self.assertIn("../Images/", img_issues[0])

        synced = self.sync_mod.sync_html_content(stale_inline)
        self.assertIn(f"var v='{self.versions_mod.PARTIAL_HTML_VERSION}'", synced)
        self.assertNotIn("20260101-stale", synced)
        self.assertNotIn("../Images/", synced)
        self.assertIn('href="/Images/favicon-32x32.png"', synced)
        self.assertIn(
            'srcset="/Images/knight-hero-cutout-400w.webp 400w, /Images/knight-hero-cutout-680w.webp 680w"',
            synced,
        )
        self.assertIn('src="/Images/services/general-repairs.webp"', synced)
        self.assertEqual(self.sync_mod.check_inline_partial_prefetch_invariants("index.html", synced), [])
        self.assertEqual(self.sync_mod.check_relative_image_paths("Services/general-repairs.html", synced), [])

        # Fail closed when __kgPartialCache prefetches header/footer with an unrecognized pattern or stale literal URL.
        malformed_inline = (
            "<!DOCTYPE html><html><head>"
            "<script>(function(){window.__kgPartialCache={};fetch('/header.html?v='+window.foo);})();</script>"
            "</head><body></body></html>"
        )
        malformed_issues = self.sync_mod.check_inline_partial_prefetch_invariants("index.html", malformed_inline)
        self.assertEqual(len(malformed_issues), 1)
        self.assertIn("missing recognizable version", malformed_issues[0])

        stale_literal_inline = (
            "<!DOCTYPE html><html><head>"
            "<script>(function(){window.__kgPartialCache={};fetch('/header.html?v=20250101-old');})();</script>"
            "</head><body></body></html>"
        )
        literal_issues = self.sync_mod.check_inline_partial_prefetch_invariants("index.html", stale_literal_inline)
        self.assertEqual(len(literal_issues), 1)
        self.assertIn("20250101-old", literal_issues[0])

    def test_sync_all_check_mode_fails_closed_on_drift_and_passes_after_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "JS").mkdir()
            (root / "admin").mkdir()
            (root / "Services").mkdir()
            (root / "index.html").write_text(
                '<!DOCTYPE html><html><head>'
                '<link rel="stylesheet" href="/CSS/header.min.css?v=20261005-nav">'
                '<link rel="stylesheet" href="/CSS/kg-redesign.min.css?v=20261205-tier0">'
                "<script>(function(){window.__kgPartialCache=window.__kgPartialCache||{};"
                "var v='20260101-stale';['/header.html?v='+v,'/footer.html?v='+v].forEach(function(p){});})();</script>"
                "<style>"
                + self.sync_mod.LEGACY_BASE_COMPANY_NAME
                + "@media (max-width:1200px){"
                + self.sync_mod.LEGACY_INDEX_TABLET_LOCKUP
                + "{}}</style>"
                '<script src="/JS/kg-redesign.js?v=20260701-unified-includes" defer></script>'
                '<script src="/JS/kg-analytics.min.js?v=20261205-tier0" defer></script>'
                '<script src="/JS/kg-site-config.js" defer></script>'
                '<script src="/JS/kg-form-guard.js?v=20261219-tier0" defer></script>'
                '<script src="/JS/includes.min.js?v=20261221-turnstile" defer></script>'
                '</head><body><form data-kg-guard></form></body></html>',
                encoding="utf-8",
            )
            (root / "Services" / "general-repairs.html").write_text(
                '<!DOCTYPE html><html><head>'
                '<link rel="icon" type="image/png" sizes="32x32" href="../Images/favicon-32x32.png">'
                "</head><body></body></html>",
                encoding="utf-8",
            )
            (root / "header.html").write_text(
                '<header></header></nav><script src="/JS/kg-nav-mega.js?v=20260624-mobile-submenu-fix" defer></script>',
                encoding="utf-8",
            )
            (root / "admin" / "index.html").write_text(
                '<!DOCTYPE html><html><head>'
                '<script src="/JS/kg-analytics.js?v=20260823-analytics"></script>'
                "</head><body></body></html>",
                encoding="utf-8",
            )
            (root / "JS" / "includes.js").write_text(
                f"var version = '{self.versions_mod.PARTIAL_HTML_VERSION}';\n"
                f"const headerVersion = '{self.versions_mod.HEADER_CSS_VERSION}';\n"
                f"const partialVersion = '{self.versions_mod.PARTIAL_HTML_VERSION}';\n"
                f"const motionVersion = '{self.versions_mod.REDESIGN_CSS_VERSION}';\n"
                f"const navVersion = '{self.versions_mod.NAV_MEGA_JS_VERSION}';\n"
                "script.src = '/JS/kg-nav-mega.js?v=' + navVersion;\n"
                f"const includeVersion = '{self.versions_mod.PARTIAL_HTML_VERSION}';\n"
                f"script.src = '/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}';\n"
                "document.querySelector('link[href*=\"kg-redesign.min.css\"]');\n",
                encoding="utf-8",
            )
            (root / "JS" / "includes.min.js").write_text(
                f'var v="{self.versions_mod.PARTIAL_HTML_VERSION}";'
                f'const p1="{self.versions_mod.PARTIAL_HTML_VERSION}";'
                f'const p2="{self.versions_mod.PARTIAL_HTML_VERSION}";'
                f'const a="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}";'
                f'const b="/CSS/kg-redesign.min.css?v={self.versions_mod.REDESIGN_CSS_VERSION}";'
                f'const c="/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}";'
                f'const d="/JS/kg-nav-mega.js?v={self.versions_mod.NAV_MEGA_JS_VERSION}";'
                'document.querySelector(\'link[href*="kg-redesign.min.css"]\');',
                encoding="utf-8",
            )
            (root / "JS" / "canonical-redirect.js").write_text(
                f"script.src = '/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}';\n",
                encoding="utf-8",
            )

            changed, drift = self.sync_mod.sync_all(root, check_only=True)
            self.assertEqual(changed, 0)
            self.assertGreaterEqual(len(drift), 6)
            self.assertTrue(any("admin/index.html" in item for item in drift))
            self.assertTrue(any("header.html" in item for item in drift))
            self.assertTrue(any("Services/general-repairs.html" in item and "../Images/" in item for item in drift))
            self.assertTrue(any("index.html" in item and "__kgPartialCache" in item for item in drift))

            changed, drift = self.sync_mod.sync_all(root, check_only=False)
            self.assertEqual(changed, 4)
            self.assertEqual(drift, [])
            self.assertIn(
                f'/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}',
                (root / "admin" / "index.html").read_text(encoding="utf-8"),
            )
            self.assertIn(
                f'/JS/kg-nav-mega.js?v={self.versions_mod.NAV_MEGA_JS_VERSION}',
                (root / "header.html").read_text(encoding="utf-8"),
            )
            index_synced = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn(
                f'/JS/kg-form-guard.js?v={self.versions_mod.TURNSTILE_JS_VERSION}',
                index_synced,
            )
            self.assertIn(
                f"var v='{self.versions_mod.PARTIAL_HTML_VERSION}'",
                index_synced,
            )
            self.assertIn(
                'href="/Images/favicon-32x32.png"',
                (root / "Services" / "general-repairs.html").read_text(encoding="utf-8"),
            )

            changed, drift = self.sync_mod.sync_all(root, check_only=True)
            self.assertEqual(changed, 0)
            self.assertEqual(drift, [])

            # Corrupt JS/includes.js, JS/includes.min.js, and JS/canonical-redirect.js to verify runtime parity fails closed.
            (root / "JS" / "includes.js").write_text(
                f"var version = '20260101-stale';\n"
                f"const headerVersion = '{self.versions_mod.HEADER_CSS_VERSION}';\n"
                f"const partialVersion = '{self.versions_mod.PARTIAL_HTML_VERSION}';\n"
                f"const motionVersion = '{self.versions_mod.REDESIGN_CSS_VERSION}';\n"
                "const navVersion = '20260622-seo-nav';\n"
                f"const includeVersion = '{self.versions_mod.PARTIAL_HTML_VERSION}';\n"
                f"script.src = '/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}';\n"
                "document.querySelector('link[href*=\"kg-redesign.min.css\"]');\n",
                encoding="utf-8",
            )
            (root / "JS" / "includes.min.js").write_text(
                'const a="/CSS/header.min.css?v=20261005-nav";'
                'const c="/JS/kg-analytics.js?v=20260912-lead";'
                'const d="/JS/kg-nav-mega.js?v=20260622-seo-nav";',
                encoding="utf-8",
            )
            (root / "JS" / "canonical-redirect.js").write_text(
                "script.src = '/JS/kg-analytics.js?v=20260823-analytics';\n",
                encoding="utf-8",
            )
            _, runtime_drift = self.sync_mod.sync_all(root, check_only=True)
            self.assertTrue(any("JS/includes.js" in item and "navVersion" in item for item in runtime_drift))
            self.assertTrue(any("JS/includes.js" in item and "prefetch version" in item for item in runtime_drift))
            self.assertTrue(any("JS/includes.min.js" in item and "kg-nav-mega.js" in item for item in runtime_drift))
            self.assertTrue(any("JS/canonical-redirect.js" in item for item in runtime_drift))

    def test_inject_kg_analytics_uses_canonical_minified_versions_and_avoids_duplicate_injection(self) -> None:
        inject_mod = _load_script("inject-kg-analytics.py", "inject_kg_analytics_test_mod")
        expected_src = f"/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}"
        expected_includes = f"/JS/includes.min.js?v={self.versions_mod.INCLUDES_JS_VERSION}"
        self.assertEqual(inject_mod.ANALYTICS_SRC, expected_src)
        self.assertEqual(inject_mod.INCLUDES_NEW, expected_includes)

        already_minified = f'<html><head><script src="{expected_src}" defer></script></head><body></body></html>'
        updated, added = inject_mod.inject_analytics(already_minified)
        self.assertFalse(added)
        self.assertEqual(updated, already_minified)

        bare_html = "<html><head><title>New</title></head><body></body></html>"
        updated, added = inject_mod.inject_analytics(bare_html)
        self.assertTrue(added)
        self.assertIn(f'<script src="{expected_src}" defer></script>', updated)

        legacy_html = (
            '<script src="/JS/kg-analytics.js?v=20260912-lead"></script>'
            '<script src="/JS/kg-analytics.js?v=20260823-analytics"></script>'
            '<script src="/JS/kg-analytics.min.js?v=20261205-tier0" defer></script>'
        )
        bumped, count = inject_mod.ANALYTICS_PAT.subn(inject_mod.ANALYTICS_SRC, legacy_html)
        self.assertEqual(count, 3)
        self.assertNotIn("kg-analytics.js", bumped)
        self.assertNotIn("20261205-tier0", bumped)
        self.assertEqual(bumped.count(expected_src), 3)
        self.assertTrue(inject_mod.should_skip(self.REPO_ROOT / "head-gtm.html"))
        self.assertTrue(inject_mod.should_skip(self.REPO_ROOT / "seo" / "geo-proof" / "snippet.html"))

    def test_live_repo_css_versions_inline_critical_css_and_ci_gate(self) -> None:
        changed, drift = self.sync_mod.sync_all(self.REPO_ROOT, check_only=True)
        self.assertEqual(changed, 0)
        self.assertEqual(drift, [], f"Live repo CSS/analytics version / inline critical CSS drift: {drift[:10]}")

        workflow = (self.REPO_ROOT / ".github" / "workflows" / "static-site.yml").read_text(encoding="utf-8")
        self.assertIn(
            "python -B scripts/sync-css-versions.py --check",
            workflow,
            "static-site.yml must gate sync-css-versions.py --check",
        )
        self.assertIn(
            "node --test scripts/test_analytics_datalayer.mjs",
            workflow,
            "static-site.yml must gate test_analytics_datalayer.mjs",
        )
        self.assertIn(
            "node --test scripts/test_ballpark_estimator.mjs",
            workflow,
            "static-site.yml must gate test_ballpark_estimator.mjs",
        )
        self.assertIn(
            "node --test scripts/test_form_guard_and_canonical.mjs",
            workflow,
            "static-site.yml must gate test_form_guard_and_canonical.mjs",
        )
        for test_script in sorted(SCRIPT_DIR.glob("test_*")):
            if test_script.suffix == ".py":
                self.assertIn(
                    f"python -B scripts/{test_script.name}",
                    workflow,
                    f"static-site.yml must gate {test_script.name}",
                )
            elif test_script.suffix == ".mjs":
                self.assertIn(
                    f"node --test scripts/{test_script.name}",
                    workflow,
                    f"static-site.yml must gate {test_script.name}",
                )

        for generator in (
            "build-seo-pages.py",
            "build-home-watch-pages.py",
            "migrate-service-pages.py",
            "patch-policy-pages.py",
            "inject-kg-analytics.py",
        ):
            src = (SCRIPT_DIR / generator).read_text(encoding="utf-8")
            self.assertIn("from asset_versions import", src, f"{generator} should import canonical asset_versions")
            self.assertNotIn(
                "header.min.css?v=20261005-nav",
                src,
                f"{generator} still hardcodes legacy header.min.css?v=20261005-nav",
            )
            self.assertNotIn(
                "kg-redesign.js",
                src,
                f"{generator} still references unminified kg-redesign.js",
            )
            if generator != "inject-kg-analytics.py":
                self.assertIn(
                    "REDESIGN_JS_VERSION",
                    src,
                    f"{generator} should import and use REDESIGN_JS_VERSION",
                )
            for legacy_analytics in (
                "kg-analytics.js?v=20260912-lead",
                "kg-analytics.js?v=20260823-analytics",
                "kg-analytics.min.js?v=20261205-tier0",
            ):
                self.assertNotIn(
                    legacy_analytics,
                    src,
                    f"{generator} still hardcodes legacy {legacy_analytics}",
                )

        for turnstile_gen in (
            "build-seo-pages.py",
            "build-home-watch-pages.py",
            "migrate-service-pages.py",
        ):
            src = (SCRIPT_DIR / turnstile_gen).read_text(encoding="utf-8")
            self.assertIn(
                "TURNSTILE_JS_VERSION",
                src,
                f"{turnstile_gen} should import and use TURNSTILE_JS_VERSION from asset_versions",
            )
            self.assertNotIn(
                "20261221-turnstile",
                src,
                f"{turnstile_gen} still hardcodes inline 20261221-turnstile",
            )
            self.assertNotIn(
                "20261219-tier0",
                src,
                f"{turnstile_gen} still hardcodes legacy 20261219-tier0",
            )

        build_nav_src = (SCRIPT_DIR / "build-nav.py").read_text(encoding="utf-8")
        self.assertIn("from asset_versions import NAV_MEGA_JS_VERSION", build_nav_src)
        self.assertNotIn("20260622-seo-nav", build_nav_src)
        self.assertNotIn("20260624-mobile-submenu-fix", build_nav_src)

        migrate_src = (SCRIPT_DIR / "migrate-service-pages.py").read_text(encoding="utf-8")
        self.assertIn('src="/JS/canonical-redirect.js"', migrate_src)
        self.assertNotIn("../JS/canonical-redirect.js", migrate_src)
        self.assertNotIn("../Images/", migrate_src)
        self.assertIn('href="/Images/favicon-32x32.png"', migrate_src)
        self.assertIn('srcset="/Images/knight-hero-cutout.webp?v={version}"', migrate_src)
        self.assertIn('src="/Images/knight-hero-cutout.png"', migrate_src)
        self.assertIn('img_src = f"/Images/services/{image}"', migrate_src)

        index_src = (self.REPO_ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("__kgPartialCache", index_src)
        self.assertIn(f"var v='{self.versions_mod.PARTIAL_HTML_VERSION}'", index_src)

        bump_inc_src = (SCRIPT_DIR / "bump-includes-version.py").read_text(encoding="utf-8")
        self.assertIn("from asset_versions import INCLUDES_JS_VERSION", bump_inc_src)
        self.assertNotIn("20260701-unified-includes", bump_inc_src)

    def test_unencoded_asset_urls_and_policy_hero_fx_guards(self) -> None:
        bad_html = (
            "<!DOCTYPE html><html><head>"
            '<noscript><link rel="stylesheet" href="/CSS/hero-fx.min.css"></noscript>'
            '<link rel="preload" as="style" href="/CSS/hero-fx.min.css" onload="this.rel=\'stylesheet\'">'
            "</head><body>"
            '<img src="/GalleryImages/Refinished Bathroom_Window.webp?v=20261205-tier0" alt="Bath">'
            '<source srcset="/GalleryImages/Refinished Bathroom_Window.webp 640w, /Images/knight-hero-cutout-400w.webp 400w">'
            "</body></html>"
        )
        url_issues = self.sync_mod.check_unencoded_asset_urls("gallery/test.html", bad_html)
        self.assertEqual(len(url_issues), 2)
        self.assertTrue(all("unencoded whitespace" in item for item in url_issues))

        policy_issues = self.sync_mod.check_redirect_stub_and_preload_hygiene(
            "PolicyPages/privacy-policy.html", bad_html
        )
        self.assertEqual(len(policy_issues), 1)
        self.assertIn("hero-fx.min.css", policy_issues[0])

        # Redundant hero-fx and empty <noscript> stubs must fail closed on ALL public pages (not only PolicyPages).
        core_bad_html = (
            "<!DOCTYPE html><html><head>"
            '<link rel="preload" as="style" href="/CSS/hero-fx.min.css?v=20260720-carousel640" onload="this.rel=\'stylesheet\'">'
            "<noscript>\n</noscript>"
            "</head><body></body></html>"
        )
        for sample_page in ("index.html", "galleries.html", "service-areas.html", "thank-you.html"):
            core_issues = self.sync_mod.check_redirect_stub_and_preload_hygiene(sample_page, core_bad_html)
            self.assertEqual(len(core_issues), 2)
            self.assertTrue(any("hero-fx.min.css" in item for item in core_issues))
            self.assertTrue(any("empty <noscript>" in item for item in core_issues))

        clean_html = (
            "<!DOCTYPE html><html><head>"
            f'<link rel="stylesheet" href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}">'
            f'<noscript><link rel="stylesheet" href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}"></noscript>'
            "</head><body>"
            '<img src="/GalleryImages/Refinished%20Bathroom_Window.webp?v=20261205-tier0" alt="Bath">'
            '<source srcset="/Images/knight-hero-cutout-400w.webp 400w, /Images/knight-hero-cutout-680w.webp 680w">'
            "</body></html>"
        )
        self.assertEqual(self.sync_mod.check_unencoded_asset_urls("gallery/test.html", clean_html), [])
        self.assertEqual(
            self.sync_mod.check_redirect_stub_and_preload_hygiene(
                "PolicyPages/privacy-policy.html", clean_html
            ),
            [],
        )
        self.assertEqual(
            self.sync_mod.check_redirect_stub_and_preload_hygiene("index.html", clean_html),
            [],
        )

        # Invariant: CSS/header.min.css must continue embedding CSS/hero-fx.min.css verbatim.
        hero_fx_css = (self.REPO_ROOT / "CSS" / "hero-fx.min.css").read_text(encoding="utf-8").strip()
        header_min_css = (self.REPO_ROOT / "CSS" / "header.min.css").read_text(encoding="utf-8")
        self.assertIn(hero_fx_css, header_min_css)

    def test_relative_css_asset_urls_and_unused_font_preconnect_guards(self) -> None:
        bad_css_html = (
            "<!DOCTYPE html><html><head>"
            "<style>.area-hero{background:url('Images/KGHero.webp') center/cover no-repeat;}"
            ".card{background:url(\"../GalleryImages/demo.webp\");}</style>"
            '<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            '</head><body><div style="background:url(Images/handyman.jpg)"></div></body></html>'
        )
        css_issues = self.sync_mod.check_relative_image_paths("service-areas.html", bad_css_html)
        self.assertEqual(len(css_issues), 3)
        self.assertTrue(any("Images/KGHero.webp" in item for item in css_issues))
        self.assertTrue(any("GalleryImages/demo.webp" in item for item in css_issues))
        self.assertTrue(any("Images/handyman.jpg" in item for item in css_issues))

        preconnect_issues = self.sync_mod.check_redirect_stub_and_preload_hygiene("service-areas.html", bad_css_html)
        self.assertEqual(len(preconnect_issues), 2)
        self.assertTrue(any("fonts.googleapis.com" in item for item in preconnect_issues))
        self.assertTrue(any("fonts.gstatic.com" in item for item in preconnect_issues))

        synced = self.sync_mod.sync_html_content(bad_css_html)
        self.assertIn("url('/Images/KGHero.webp')", synced)
        self.assertIn('url("/GalleryImages/demo.webp")', synced)
        self.assertIn("url(/Images/handyman.jpg)", synced)
        self.assertEqual(self.sync_mod.check_relative_image_paths("service-areas.html", synced), [])

        valid_fonts_html = (
            "<!DOCTYPE html><html><head>"
            '<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            "<style>.area-hero{background:url('/Images/KGHero.webp') center/cover no-repeat;}</style>"
            "<script>var l=document.createElement('link');l.href='https://fonts.googleapis.com/css2?family=Inter:wght@400&display=optional';</script>"
            "</head><body></body></html>"
        )
        self.assertEqual(self.sync_mod.check_relative_image_paths("index.html", valid_fonts_html), [])
        self.assertEqual(self.sync_mod.check_redirect_stub_and_preload_hygiene("index.html", valid_fonts_html), [])

    def test_baked_header_legacy_style_css_and_legacy_x_handle_guards(self) -> None:
        legacy_template_html = (
            "<!DOCTYPE html><html><head>"
            '<link rel="stylesheet" href="/CSS/style.css">'
            f'<link rel="stylesheet" href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}">'
            f'<link rel="stylesheet" href="/CSS/kg-redesign.min.css?v={self.versions_mod.REDESIGN_CSS_VERSION}">'
            f'<script src="/JS/kg-redesign.min.js?v={self.versions_mod.REDESIGN_JS_VERSION}" defer></script>'
            "</head><body>"
            '<div id="header-include"><header><a href="https://x.com/KnightGroupSvcs">X</a></header></div>'
            f'<script src="/JS/includes.min.js?v={self.versions_mod.INCLUDES_JS_VERSION}" defer></script>'
            "</body></html>"
        )
        header_issues = self.sync_mod.check_header_include_assets("page-template.html", legacy_template_html)
        self.assertEqual(len(header_issues), 1)
        self.assertIn("empty container", header_issues[0])

        hygiene_issues = self.sync_mod.check_redirect_stub_and_preload_hygiene(
            "page-template.html", legacy_template_html
        )
        self.assertEqual(len(hygiene_issues), 2)
        self.assertTrue(any("/CSS/style.css" in item for item in hygiene_issues))
        self.assertTrue(any("KnightGroupSvcs" in item for item in hygiene_issues))

        template_html = (self.REPO_ROOT / "page-template.html").read_text(encoding="utf-8")
        self.assertIn('<div id="header-include"></div>', template_html)
        self.assertIn('<main id="main-content">', template_html)
        self.assertIn('<meta name="robots" content="noindex, nofollow">', template_html)
        self.assertNotIn("KnightGroupSvcs", template_html)
        self.assertNotIn("/CSS/style.css", template_html)
        self.assertEqual(self.sync_mod.check_header_include_assets("page-template.html", template_html), [])
        self.assertEqual(
            self.sync_mod.check_redirect_stub_and_preload_hygiene("page-template.html", template_html),
            [],
        )

    def test_patch_policy_pages_normalizes_minified_redesign_js_idempotently(self) -> None:
        patch_mod = _load_script("patch-policy-pages.py", "patch_policy_pages_test_mod")
        expected_redesign = f'/JS/kg-redesign.min.js?v={self.versions_mod.REDESIGN_JS_VERSION}'
        expected_analytics = f'/JS/kg-analytics.min.js?v={self.versions_mod.ANALYTICS_JS_VERSION}'
        self.assertIn(expected_redesign, patch_mod.HEAD_ASSETS)
        self.assertNotIn("kg-redesign.js", patch_mod.HEAD_ASSETS)

        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "privacy-policy.html"
            page.write_text(
                "<!DOCTYPE html><html><head>"
                '<noscript><link rel="stylesheet" href="/CSS/hero-fx.min.css"></noscript>\n'
                "<noscript>\n</noscript>\n"
                '<link rel="preload" as="style" href="/CSS/hero-fx.min.css" onload="this.rel=\'stylesheet\';this.onload=null">\n'
                f'<link rel="stylesheet" href="/CSS/header.min.css?v={self.versions_mod.HEADER_CSS_VERSION}">'
                f'<link rel="stylesheet" href="/CSS/kg-redesign.min.css?v={self.versions_mod.REDESIGN_CSS_VERSION}">'
                '<script src="/JS/kg-redesign.js?v=20260701-unified-includes" defer></script>'
                '<script src="/JS/kg-analytics.js?v=20260912-lead"></script>'
                '</head><body class="kg-page kg-policy-page">'
                '<div id="header-include"></div>'
                '<main id="main-content"><div class="kg-policy-stack"></div></main>'
                '<script src="/JS/includes.min.js?v=20261221-turnstile" defer></script>'
                "</body></html>",
                encoding="utf-8",
            )
            self.assertTrue(patch_mod.patch_file(page))
            patched = page.read_text(encoding="utf-8")
            self.assertIn(f'<script src="{expected_redesign}" defer></script>', patched)
            self.assertIn(f'<script src="{expected_analytics}"></script>', patched)
            self.assertNotIn("kg-redesign.js", patched)
            self.assertNotIn("hero-fx", patched)
            self.assertNotIn("<noscript>", patched)
            # Second pass must be a no-op (idempotent).
            self.assertFalse(patch_mod.patch_file(page))


if __name__ == "__main__":
    unittest.main(verbosity=2)
