"""Google Cloud Storage (GCS) synchronization backends.

Supports:
1. `sdk` — Official `google-cloud-storage` Python client library.
2. `gcloud` — `gcloud storage cp` / `gcloud storage rm` CLI fallback.
3. `dry-run` — Non-destructive planning mode (no network or credentials needed).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
from typing import Any, Protocol


class GcsBackendError(RuntimeError):
    """Raised when a GCS backend cannot be initialized or an operation fails."""


@dataclass(frozen=True)
class SyncObject:
    """A local Markdown file mapped to its target GCS object."""

    local_path: Path
    relative_path: str
    bucket: str
    object_name: str
    sha256: str
    size_bytes: int
    content_type: str
    cache_control: str
    metadata: dict[str, str]

    @property
    def gcs_uri(self) -> str:
        return f"gs://{self.bucket}/{self.object_name}"


class GcsBackend(Protocol):
    """Protocol implemented by all GCS sync backends."""

    name: str

    def upload(self, obj: SyncObject) -> dict[str, Any]:
        """Upload a single Markdown object to GCS."""
        ...

    def delete(self, bucket: str, object_name: str) -> dict[str, Any]:
        """Delete a remote object from GCS."""
        ...


class DryRunGcsBackend:
    """No-op GCS backend used for `--dry-run` planning and offline testing."""

    name = "dry-run"

    def upload(self, obj: SyncObject) -> dict[str, Any]:
        return {
            "backend": self.name,
            "action": "dry-run-upload",
            "gcs_uri": obj.gcs_uri,
            "sha256": obj.sha256,
            "size_bytes": obj.size_bytes,
            "metadata": obj.metadata,
        }

    def delete(self, bucket: str, object_name: str) -> dict[str, Any]:
        return {
            "backend": self.name,
            "action": "dry-run-delete",
            "gcs_uri": f"gs://{bucket}/{object_name}",
        }


class GcsSdkBackend:
    """Google Cloud Storage Python SDK backend (`google-cloud-storage`)."""

    name = "sdk"

    def __init__(self, client: Any | None = None) -> None:
        if client is not None:
            self._client = client
            return
        try:
            from google.cloud import storage  # type: ignore[import-not-found]
        except ImportError as exc:
            raise GcsBackendError(
                "Python package 'google-cloud-storage' is not installed. "
                "Install it with `pip install -r requirements-sync.txt` or use "
                "`--backend gcloud` / `--dry-run`."
            ) from exc
        self._client = storage.Client()

    def upload(self, obj: SyncObject) -> dict[str, Any]:
        bucket = self._client.bucket(obj.bucket)
        blob = bucket.blob(obj.object_name)
        blob.cache_control = obj.cache_control
        blob.metadata = dict(obj.metadata)
        blob.upload_from_filename(
            str(obj.local_path),
            content_type=obj.content_type,
        )
        return {
            "backend": self.name,
            "action": "uploaded",
            "gcs_uri": obj.gcs_uri,
            "sha256": obj.sha256,
            "generation": getattr(blob, "generation", None),
        }

    def delete(self, bucket: str, object_name: str) -> dict[str, Any]:
        gcs_bucket = self._client.bucket(bucket)
        blob = gcs_bucket.blob(object_name)
        blob.delete()
        return {
            "backend": self.name,
            "action": "deleted",
            "gcs_uri": f"gs://{bucket}/{object_name}",
        }


class GcloudCliBackend:
    """Google Cloud CLI (`gcloud storage`) backend."""

    name = "gcloud"

    def __init__(self, gcloud_bin: str | None = None) -> None:
        resolved = gcloud_bin or shutil.which("gcloud")
        if not resolved:
            raise GcsBackendError(
                "`gcloud` CLI was not found on PATH. Install Google Cloud SDK "
                "or `google-cloud-storage` Python SDK, or run with `--dry-run`."
            )
        self._gcloud = resolved

    def _run(self, args: list[str]) -> str:
        cmd = [self._gcloud, *args]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise GcsBackendError(
                f"gcloud command failed ({proc.returncode}): {' '.join(cmd)}\n"
                f"{proc.stderr.strip()}"
            )
        return proc.stdout.strip()

    def upload(self, obj: SyncObject) -> dict[str, Any]:
        meta_pairs = ",".join(f"{k}={v}" for k, v in sorted(obj.metadata.items()))
        args = [
            "storage",
            "cp",
            str(obj.local_path),
            obj.gcs_uri,
            f"--content-type={obj.content_type}",
            f"--cache-control={obj.cache_control}",
        ]
        if meta_pairs:
            args.append(f"--custom-metadata={meta_pairs}")
        self._run(args)
        return {
            "backend": self.name,
            "action": "uploaded",
            "gcs_uri": obj.gcs_uri,
            "sha256": obj.sha256,
        }

    def delete(self, bucket: str, object_name: str) -> dict[str, Any]:
        gcs_uri = f"gs://{bucket}/{object_name}"
        self._run(["storage", "rm", gcs_uri])
        return {
            "backend": self.name,
            "action": "deleted",
            "gcs_uri": gcs_uri,
        }


def resolve_gcs_backend(backend_mode: str = "auto", *, dry_run: bool = False) -> GcsBackend:
    """Select the appropriate GCS backend based on configuration and environment."""
    if dry_run:
        return DryRunGcsBackend()

    mode = backend_mode.lower().strip()
    if mode == "sdk":
        return GcsSdkBackend()
    if mode == "gcloud":
        return GcloudCliBackend()
    if mode != "auto":
        raise GcsBackendError(
            f"Unsupported GCS backend mode {backend_mode!r}. "
            "Expected 'auto', 'sdk', or 'gcloud'."
        )

    # Auto mode: prefer Python SDK, fall back to gcloud CLI
    try:
        return GcsSdkBackend()
    except GcsBackendError:
        pass

    try:
        return GcloudCliBackend()
    except GcsBackendError as exc:
        raise GcsBackendError(
            "No live GCS backend is available. Neither `google-cloud-storage` "
            "Python SDK nor `gcloud` CLI was detected. Install dependencies via "
            "`pip install -r requirements-sync.txt` or run with `--dry-run`."
        ) from exc
