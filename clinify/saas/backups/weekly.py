"""Weekly tenant backup foundation.

This module deliberately contains only the reusable discovery,
manifest, checksum, and native Frappe backup helpers.

Scheduling, email delivery, R2 upload, and retention cleanup are
wired separately after this foundation is tested.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


APP_ROOT = Path(__file__).resolve().parents[3]
BENCH_ROOT = APP_ROOT.parent.parent
SITES_ROOT = BENCH_ROOT / "sites"


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


def timestamp() -> str:
    """Return a filesystem-safe UTC timestamp."""
    return utc_now().strftime("%Y%m%d_%H%M%S")


def sha256_file(path: str | Path) -> str:
    """Return SHA-256 for a file."""
    digest = hashlib.sha256()

    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def file_metadata(
    path: str | Path,
    *,
    relative_to: str | Path | None = None,
) -> dict[str, Any]:
    """Return metadata and checksum without exposing temporary absolute paths."""
    target = Path(path)

    if relative_to is not None:
        stored_path = target.relative_to(Path(relative_to)).as_posix()
    else:
        stored_path = target.name

    return {
        "name": target.name,
        "path": stored_path,
        "size_bytes": target.stat().st_size,
        "sha256": sha256_file(target),
    }


def discover_sites() -> list[str]:
    """Discover Frappe sites from the local sites directory.

    apps.json and asset directories are excluded. The control site
    is identified by the presence of Clinify Tenant records later;
    this function only discovers site directories.
    """
    if not SITES_ROOT.exists():
        return []

    sites: list[str] = []

    for entry in sorted(SITES_ROOT.iterdir()):
        if not entry.is_dir():
            continue

        if entry.name.startswith("."):
            continue

        if entry.name in {"assets"}:
            continue

        if (entry / "site_config.json").exists():
            sites.append(entry.name)

    return sites


def site_config_path(site: str) -> Path:
    """Return a site's configuration path."""
    return SITES_ROOT / site / "site_config.json"


def site_exists(site: str) -> bool:
    """Return whether a valid Frappe site directory exists."""
    return site_config_path(site).exists()


def run_bench_backup(
    site: str,
    backup_path: str | Path,
    *,
    with_files: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run the native Bench backup command for one site.

    The command is executed without shell=True so site names and paths
    are passed as discrete arguments.
    """
    if not site_exists(site):
        raise ValueError(f"Frappe site does not exist: {site}")

    destination = Path(backup_path)
    destination.mkdir(parents=True, exist_ok=True)

    command = [
        "bench",
        "--site",
        site,
        "backup",
        "--backup-path",
        str(destination),
    ]

    if with_files:
        command.append("--with-files")

    return subprocess.run(
        command,
        cwd=BENCH_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def run_tenant_excel_export(
    site: str,
    output_path: str | Path,
) -> dict[str, Any]:
    """Export tenant Excel data inside the target site's Frappe context."""
    if not site_exists(site):
        raise ValueError(f"Frappe site does not exist: {site}")

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "bench",
        "--site",
        site,
        "execute",
        "clinify.saas.backups.excel.export_tenant_excel",
        "--kwargs",
        json.dumps({"output_path": str(destination)}),
    ]

    result = subprocess.run(
        command,
        cwd=BENCH_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Tenant Excel export failed for "
            f"{site}.\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )

    try:
        export_result = json.loads(result.stdout.strip())
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Tenant Excel export returned invalid JSON for "
            f"{site}.\nstdout:\n{result.stdout}"
        ) from exc

    if not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError(
            "Tenant Excel export reported success but the workbook "
            f"is missing or empty: {destination}"
        )

    return export_result


def build_manifest(
    *,
    site: str,
    backup_type: str,
    backup_id: str,
    artifacts: list[dict[str, Any]],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a machine-readable backup manifest."""
    manifest: dict[str, Any] = {
        "format": "clinify-backup-v1",
        "backup_id": backup_id,
        "backup_type": backup_type,
        "created_at_utc": utc_now().isoformat(),
        "site": site,
        "artifacts": artifacts,
    }

    if extra:
        manifest.update(extra)

    return manifest


def write_manifest(
    manifest: dict[str, Any],
    output_path: str | Path,
) -> Path:
    """Write a manifest as deterministic JSON."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    target.write_text(
        json.dumps(
            manifest,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    return target


def git_commit() -> str:
    """Return the current Clinify source commit when available."""
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=APP_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    return result.stdout.strip() if result.returncode == 0 else ""


def runtime_metadata() -> dict[str, Any]:
    """Return non-sensitive runtime metadata useful for manifests."""
    return {
        "git_commit": git_commit(),
        "hostname": os.uname().nodename,
        "python_version": os.sys.version.split()[0],
    }


def get_eligible_tenants() -> list[dict[str, Any]]:
    """Return tenants eligible for automated backups.

    The Clinify Tenant registry is the authoritative source.
    A tenant must have:
      - a site_name
      - enabled = 1
      - clinic_status = Active
      - provisioning_status = Ready

    This function must be called while running against the Clinify
    control site. It does not inspect or modify tenant databases.
    """
    import frappe

    rows = frappe.get_all(
        "Clinify Tenant",
        fields=[
            "name",
            "tenant_id",
            "tenant_name",
            "tenant_code",
            "site_name",
            "domain",
            "provisioning_status",
            "subscription_status",
            "enabled",
            "clinic_status",
        ],
        order_by="name",
        limit_page_length=0,
    )

    eligible: list[dict[str, Any]] = []

    for row in rows:
        if not row.get("site_name"):
            continue

        if int(row.get("enabled") or 0) != 1:
            continue

        if row.get("clinic_status") != "Active":
            continue

        if row.get("provisioning_status") != "Ready":
            continue

        eligible.append(dict(row))

    return eligible


def run_weekly_tenant_backup(
    tenant: dict[str, Any],
    output_root: str | Path,
) -> dict[str, Any]:
    """Generate one complete weekly tenant backup.

    This function performs generation and verification only.
    It does not upload, email, schedule, or delete backups.
    """
    import shutil
    import tempfile

    from clinify.saas.backups.excel import export_tenant_excel

    site = tenant["site_name"]
    backup_id = f"weekly-{site}-{timestamp()}"

    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)

    work_dir = Path(
        tempfile.mkdtemp(
            prefix=f"{backup_id}-",
            dir=root,
        )
    )

    native_dir = work_dir / "native"
    native_dir.mkdir(parents=True, exist_ok=True)

    try:
        # 1. Native Frappe backup.
        native_result = run_bench_backup(
            site,
            native_dir,
            with_files=True,
        )

        if native_result.returncode != 0:
            raise RuntimeError(
                "Native Frappe backup failed.\n"
                f"stdout:\n{native_result.stdout}\n"
                f"stderr:\n{native_result.stderr}"
            )

        # 2. Verify native backup artifacts.
        native_artifacts: list[dict[str, Any]] = []

        for path in sorted(native_dir.iterdir()):
            if not path.is_file():
                continue

            native_artifacts.append(
                file_metadata(
                    path,
                    relative_to=work_dir,
                )
            )

        if not native_artifacts:
            raise RuntimeError("Native backup completed but produced no artifacts.")

        # 3. Human-readable Excel export.
        excel_path = work_dir / f"clinic-data-{site}.xlsx"

        # export_tenant_excel operates against the current Frappe site.
        excel_result = run_tenant_excel_export(
            site=site,
            output_path=excel_path,
        )

        if not excel_path.exists() or excel_path.stat().st_size == 0:
            raise RuntimeError(
                "Excel export reported success but the workbook is missing or empty."
            )

        excel_artifact = file_metadata(
            excel_path,
            relative_to=work_dir,
        )

        # 4. Manifest.
        artifacts = native_artifacts + [excel_artifact]

        manifest = build_manifest(
            site=site,
            backup_type="weekly",
            backup_id=backup_id,
            artifacts=artifacts,
            extra={
                "tenant": {
                    "name": tenant.get("name"),
                    "tenant_id": tenant.get("tenant_id"),
                    "tenant_name": tenant.get("tenant_name"),
                    "tenant_code": tenant.get("tenant_code"),
                    "domain": tenant.get("domain"),
                },
                "runtime": runtime_metadata(),
                "excel": {
                    **excel_result,
                    "output_path": excel_artifact["path"],
                },
                "status": "success",
            },
        )

        manifest_path = work_dir / "manifest.json"
        write_manifest(manifest, manifest_path)

        # 5. Verify manifest itself.
        if not manifest_path.exists() or manifest_path.stat().st_size == 0:
            raise RuntimeError("Manifest was not created.")

        # 6. Create a stable completed directory only after every
        #    required artifact has successfully been generated.
        completed_dir = root / backup_id

        if completed_dir.exists():
            raise RuntimeError(
                f"Backup destination already exists: {completed_dir}"
            )

        work_dir.rename(completed_dir)

        return {
            "status": "success",
            "backup_id": backup_id,
            "site": site,
            "tenant_name": tenant.get("tenant_name"),
            "output_path": str(completed_dir),
            "artifact_count": len(artifacts) + 1,
            "excel": excel_result,
        }

    except Exception:
        # Never leave a partially generated backup presented as successful.
        shutil.rmtree(work_dir, ignore_errors=True)
        raise


def run_weekly_backup_batch(
    output_root: str | Path,
) -> dict[str, Any]:
    """Run weekly backup generation for every eligible tenant.

    This function performs generation and verification only.
    It does not upload, email, schedule, or delete backups.
    Individual tenant failures do not erase successful backups
    from the same batch.
    """
    import traceback

    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)

    tenants = get_eligible_tenants()
    results: list[dict[str, Any]] = []

    for tenant in tenants:
        site = tenant["site_name"]

        try:
            result = run_weekly_tenant_backup(
                tenant=tenant,
                output_root=root,
            )
            results.append(result)

        except Exception as exc:
            results.append(
                {
                    "status": "failed",
                    "site": site,
                    "tenant_name": tenant.get("tenant_name"),
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                }
            )

    successful = [
        result for result in results
        if result.get("status") == "success"
    ]
    failed = [
        result for result in results
        if result.get("status") == "failed"
    ]

    return {
        "status": "success" if not failed else "partial_failure",
        "tenant_count": len(tenants),
        "success_count": len(successful),
        "failure_count": len(failed),
        "results": results,
    }


def run_weekly_backup_cycle(
    output_root: str | Path,
    keep: int = 4,
) -> dict[str, Any]:
    """Run a complete failure-safe weekly backup cycle.

    Retention is applied only when every eligible tenant backup succeeds.
    If even one tenant fails, no retention deletion is performed.
    """

    batch = run_weekly_backup_batch(output_root)

    if batch.get("status") != "success":
        return {
            "status": "failed",
            "batch": batch,
            "retention": {
                "status": "skipped",
                "reason": (
                    "Retention skipped because one or more tenant "
                    "backups failed."
                ),
                "deleted": 0,
                "deleted_paths": [],
            },
        }

    retention = apply_weekly_retention(
        output_root=output_root,
        keep=keep,
    )

    return {
        "status": "success",
        "batch": batch,
        "retention": retention,
    }


def apply_weekly_retention(
    output_root: str | Path,
    keep: int = 4,
) -> dict[str, Any]:
    """Remove successful weekly backups beyond the retention window.

    Backups are grouped by tenant site. Only directories containing a
    successful manifest are eligible for retention. The newest `keep`
    successful backups per tenant are retained.

    This function assumes that the current weekly run has already
    completed successfully. It does not delete incomplete or failed
    backup directories.
    """
    import shutil

    root = Path(output_root)

    if keep < 1:
        raise ValueError("Weekly retention must keep at least one backup.")

    if not root.exists():
        return {
            "status": "success",
            "tenants": 0,
            "retained": 0,
            "deleted": 0,
            "deleted_paths": [],
        }

    successful_by_site: dict[str, list[Path]] = {}

    for package in root.iterdir():
        if not package.is_dir() or not package.name.startswith("weekly-"):
            continue

        manifest_path = package / "manifest.json"
        if not manifest_path.exists():
            continue

        try:
            manifest = json.loads(
                manifest_path.read_text(encoding="utf-8")
            )
        except Exception:
            continue

        if manifest.get("status") != "success":
            continue

        site = manifest.get("site")
        if not site:
            continue

        successful_by_site.setdefault(site, []).append(package)

    deleted_paths: list[str] = []
    retained_count = 0

    for site, packages in successful_by_site.items():
        packages.sort(
            key=lambda path: path.name,
            reverse=True,
        )

        retained = packages[:keep]
        stale = packages[keep:]

        retained_count += len(retained)

        for package in stale:
            shutil.rmtree(package)
            deleted_paths.append(str(package))

    return {
        "status": "success",
        "tenants": len(successful_by_site),
        "retained": retained_count,
        "deleted": len(deleted_paths),
        "deleted_paths": deleted_paths,
    }
