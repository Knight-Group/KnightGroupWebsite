#!/usr/bin/env python3
"""Copy the public vendor packet onto the Knight Group site.

Source of truth: Vendor Info inside Handyman Ticket Manager (resolved via
`--vendor-info`, `--htm-root`, `KG_VENDOR_INFO_DIR`, `KG_HTM_ROOT` / `HTM_ROOT`,
or ancestor auto-detection).
Public dest:     vendor/

Never copies ACH, bank secrets, driver's licenses, wallet cards, or the full policy PDF.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from io_guards import atomic_write_bytes, atomic_write_text  # noqa: E402
from ops_paths import resolve_vendor_info_dir  # noqa: E402

# Optional module-level override for callers/tests; otherwise resolved via ops_paths.
VENDOR_INFO: Path | None = None
SITE_VENDOR = ROOT / "vendor"
TODAY = date.today().isoformat()

# (source filename in Vendor Info, public filename)
PUBLIC_DOCS: list[tuple[str, str, str]] = [
    ("IRS_Form_W-9_FILLED.pdf", "knight-group-w9.pdf", "IRS W-9 (LLC / partnership; EIN 33-2557284)"),
    (
        "Coterie Standard Certificate.pdf",
        "knight-group-gl-certificate.pdf",
        "ACORD 25 general liability ($1M / $2M; certificate holder is proof of coverage)",
    ),
    (
        "ExemptionCertificate.pdf",
        "knight-group-wc-exemption-nicholas-knight.pdf",
        "Florida WC officer exemption — Nicholas J. Knight (through 1/16/2027)",
    ),
    (
        "Vince_ExemptionCertificate.pdf",
        "knight-group-wc-exemption-vincent-knight.pdf",
        "Florida WC officer exemption — Vincent E. Knight (through 6/28/2028)",
    ),
    ("Sunbiz LLC Registration.pdf", "knight-group-sunbiz-llc.pdf", "Florida Sunbiz LLC annual report (L24000528363)"),
    ("KG_SERVICES_ONE_PAGER.pdf", "knight-group-services-one-pager.pdf", "Services one-pager for property managers"),
]

ZIP_NAME = "knight-group-vendor-packet.zip"

README = f"""Knight Group Handyman Services LLC — vendor packet
Updated {TODAY}

Legal name: Knight Group Handyman Services LLC
DBA: Knight Group
FEIN: 33-2557284
Sunbiz: L24000528363
Address: 1225 7th St S, Safety Harbor, FL 34695
Contact: Nicholas Knight · (813) 649-3341 · nknight@knightgroup.com

This zip is what most Pinellas property managers need to add us as a vendor.

How we work with property managers and businesses
  - Fast response on work orders during business hours
  - Work-order or PO number and unit/area on every invoice; one invoice per work order
  - Before-and-after photos and plain-language notes on every job
  - Portfolio pricing for multi-property clients
  - Priority care for repeat clients

Start here: https://www.knightgroup.com/property-manager-handyman#vendor-form

Included
""" + "\n".join(
    f"  - {dest}: {label}" for _src, dest, label in PUBLIC_DOCS
) + """

Not included (on purpose)
  - ACH / bank account details — email nknight@knightgroup.com after you approve the vendor
  - Additional-insured COI in your legal name — email the exact certificate-holder wording
  - Company workers' compensation policy — not bound yet; officer exemptions are enclosed
  - Full Coterie policy package — available on request

https://www.knightgroup.com/property-manager-handyman
"""


def redact_personal_gmail(pdf_bytes: bytes) -> bytes:
    """Blank nickknight488@gmail.com on the public WC exemption copy. Leaves Vendor Info source intact."""
    import fitz

    needles = (
        "nickknight488@gmail.com",
        "NICKKNIGHT488@GMAIL.COM",
        "NickKnight488@gmail.com",
        "nickknight488",
        "NICKKNIGHT488",
    )
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        for page in doc:
            for needle in needles:
                for rect in page.search_for(needle):
                    padded = fitz.Rect(rect.x0 - 1, rect.y0 - 1, rect.x1 + 1, rect.y1 + 1)
                    page.add_redact_annot(padded, fill=(1, 1, 1))
            page.apply_redactions()
        out = doc.tobytes()
    finally:
        doc.close()
    return out


def _write_zip_atomic(zip_path: Path, readme_text: str, doc_paths: list[Path]) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{zip_path.name}.",
            suffix=".tmp",
            dir=str(zip_path.parent),
        )
        os.close(fd)
        tmp_path = Path(tmp_name)
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("README.txt", readme_text)
            for doc in doc_paths:
                zf.write(doc, doc.name)
        os.replace(tmp_path, zip_path)
        tmp_path = None
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass


def copy_public_doc(src: Path, dest: Path, dest_name: str) -> None:
    data = src.read_bytes()
    if dest_name == "knight-group-wc-exemption-nicholas-knight.pdf":
        data = redact_personal_gmail(data)
        print(f"redacted gmail on {dest_name}")
    atomic_write_bytes(dest, data)


def refresh_readme_only() -> int:
    """Rewrite README.txt and rebuild the zip from the public files already in vendor/.

    Used when only the README wording changes (no access to Vendor Info needed).
    """
    SITE_VENDOR.mkdir(parents=True, exist_ok=True)
    doc_paths: list[Path] = []
    for _src, dest_name, _label in PUBLIC_DOCS:
        dest = SITE_VENDOR / dest_name
        if not dest.is_file():
            raise FileNotFoundError(f"Missing public packet file: {dest}")
        doc_paths.append(dest)

    readme = SITE_VENDOR / "README.txt"
    atomic_write_text(readme, README, encoding="utf-8")
    zip_path = SITE_VENDOR / ZIP_NAME
    _write_zip_atomic(zip_path, README, doc_paths)
    print(f"refreshed vendor/README.txt and vendor/{ZIP_NAME}")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Copy the public vendor packet onto the Knight Group site.")
    parser.add_argument(
        "--readme-only",
        action="store_true",
        help="Rewrite vendor/README.txt and rebuild the zip from existing files in vendor/ without Vendor Info.",
    )
    parser.add_argument(
        "--vendor-info",
        help="Path to the Vendor Info source directory (overrides KG_VENDOR_INFO_DIR / auto-detection).",
    )
    parser.add_argument(
        "--htm-root",
        help="Path to Handyman Ticket Manager root containing 'Vendor Info' (overrides KG_HTM_ROOT / HTM_ROOT).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.readme_only:
        return refresh_readme_only()

    vendor_info = resolve_vendor_info_dir(
        cli_dir=args.vendor_info if args.vendor_info else VENDOR_INFO,
        cli_htm_root=args.htm_root,
        repo_root=ROOT,
        required=True,
    )
    assert vendor_info is not None

    SITE_VENDOR.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for src_name, dest_name, _label in PUBLIC_DOCS:
        src = vendor_info / src_name
        if not src.is_file():
            raise FileNotFoundError(f"Missing packet file: {src}")
        dest = SITE_VENDOR / dest_name
        copy_public_doc(src, dest, dest_name)
        copied.append(dest)
        print(f"copied {src_name} -> vendor/{dest_name} ({dest.stat().st_size} bytes)")

    readme = SITE_VENDOR / "README.txt"
    atomic_write_text(readme, README, encoding="utf-8")

    zip_path = SITE_VENDOR / ZIP_NAME
    _write_zip_atomic(zip_path, README, copied)
    print(f"wrote vendor/{ZIP_NAME} ({zip_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
