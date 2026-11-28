"""Monthly full disaster-recovery backup engine.

This module creates a self-contained point-in-time backup for one tenant.
It deliberately performs generation and local verification only.

R2 upload, notification, scheduling, and retention are handled separately.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any

from .weekly import (
    build_manifest,
    file_metadata,
    git_commit,
    run_bench_backup,
    run_tenant_excel_export,
    runtime_metadata,
    timestamp,
    write_manifest,
)


def build_monthly_manifest(
    *,
    site: str,
    backup_id: str,
    artifacts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a complete monthly point-in-time snapshot manifest."""
    return build_manifest(
        site=site,
        backup_type="monthly_full",
        backup_id=backup_id,
        artifacts=artifacts,
        extra={
            "scope": "complete_point_in_time_snapshot",
            "includes_uploaded_files": True,
            "source_git_commit": git_commit(),
            "runtime": runtime_metadata(),
            "status": "success",
        },
    )


def get_eligible_tenants() -> list[dict[str, Any]]:
    """Return tenants eligible for automated monthly backups.

    The Clinify Tenant registry is the authoritative source.
    This function is intended to run against the Clinify control site.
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


def run_monthly_backup_batch(
    output_root: str | Path,
) -> dict[str, Any]:
    """Run monthly backup generation for every eligible tenant.

    Generation is isolated per tenant. A failed tenant does not remove
    successful packages produced for other tenants in the same batch.

    This function does not upload, email, schedule, or delete backups.
    """
    import traceback

    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)

    tenants = get_eligible_tenants()
    results: list[dict[str, Any]] = []

    for tenant in tenants:
        site = tenant["site_name"]

        try:
            result = create_monthly_site_backup(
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
        result
        for result in results
        if result.get("status") == "success"
    ]

    failed = [
        result
        for result in results
        if result.get("status") == "failed"
    ]

    return {
        "status": "success" if not failed else "partial_failure",
        "tenant_count": len(tenants),
        "success_count": len(successful),
        "failure_count": len(failed),
        "results": results,
    }


def apply_monthly_retention(
    output_root: str | Path,
    keep: int = 2,
) -> dict[str, Any]:
    """Remove successful monthly backups beyond the retention window.

    Backups are grouped by tenant site. Only directories containing a
    successful monthly manifest are eligible for retention. The newest
    `keep` successful backups per tenant are retained.

    Incomplete or failed packages are never deleted by this function.
    """

    import json

    root = Path(output_root)

    if keep < 1:
        raise ValueError("Monthly retention must keep at least one backup.")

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
        if not package.is_dir() or not package.name.startswith("monthly-"):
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

        if manifest.get("backup_type") != "monthly_full":
            continue

        site = manifest.get("site")

        if not site:
            continue

        successful_by_site.setdefault(site, []).append(package)

    deleted_paths: list[str] = []
    retained_count = 0

    for site, packages in successful_by_site.items():
        packages.sort(
            key=lambda package: package.name,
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


def run_monthly_backup_cycle(
    output_root: str | Path,
    keep: int = 2,
) -> dict[str, Any]:
    """Run a complete failure-safe monthly backup cycle.

    Retention is applied only when every eligible tenant backup succeeds.
    If even one tenant fails, no retention deletion is performed.
    """

    batch = run_monthly_backup_batch(output_root)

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

    retention = apply_monthly_retention(
        output_root=output_root,
        keep=keep,
    )

    return {
        "status": "success",
        "batch": batch,
        "retention": retention,
    }


def create_monthly_site_backup(
    tenant: dict[str, Any],
    output_root: str | Path,
) -> dict[str, Any]:
    """Create and verify one complete monthly tenant snapshot.

    The resulting directory contains:
      - database backup
      - public files archive
      - private files archive
      - protected site configuration backup
      - human-readable Excel export
      - manifest with SHA-256 checksums

    No upload, email, scheduling, or retention is performed here.
    """

    site = tenant["site_name"]
    backup_id = f"monthly-{site}-{timestamp()}"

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
            raise RuntimeError(
                "Native backup completed but produced no artifacts."
            )

        excel_path = work_dir / f"clinic-data-{site}.xlsx"

        excel_result = run_tenant_excel_export(
            site=site,
            output_path=excel_path,
        )

        if not excel_path.exists() or excel_path.stat().st_size == 0:
            raise RuntimeError(
                "Excel export reported success but the workbook "
                "is missing or empty."
            )

        excel_artifact = file_metadata(
            excel_path,
            relative_to=work_dir,
        )

        artifacts = native_artifacts + [excel_artifact]

        manifest = build_monthly_manifest(
            site=site,
            backup_id=backup_id,
            artifacts=artifacts,
        )

        manifest_path = work_dir / "manifest.json"
        write_manifest(manifest, manifest_path)

        if not manifest_path.exists() or manifest_path.stat().st_size == 0:
            raise RuntimeError("Monthly manifest was not created.")

        completed_dir = root / backup_id

        if completed_dir.exists():
            raise RuntimeError(
                f"Backup destination already exists: {completed_dir}"
            )

        work_dir.rename(completed_dir)

        return {
            "status": "success",
            "site": site,
            "tenant_name": tenant.get("tenant_name"),
            "backup_id": backup_id,
            "output_path": str(completed_dir),
            "artifact_count": len(artifacts) + 1,
            "excel": {
                **excel_result,
                "output_path": excel_artifact["path"],
            },
        }

    except Exception:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise
