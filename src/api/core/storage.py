"""Signing GCS download URLs for exports."""
from __future__ import annotations

from datetime import timedelta
from typing import Protocol

from api.core.errors import DataSourceError


class ExportStorage(Protocol):
    def signed_urls(self, gcs_prefix: str, minutes: int) -> list[str]: ...


class GcsExportStorage:
    def __init__(self, client):
        self._client = client

    def signed_urls(self, gcs_prefix: str, minutes: int) -> list[str]:
        if not gcs_prefix.startswith("gs://"):
            raise ValueError("gcs_prefix must start with gs://")
        bucket_name, _, prefix = gcs_prefix[5:].partition("/")
        try:
            blobs = sorted(self._client.list_blobs(bucket_name, prefix=prefix), key=lambda b: b.name)
            return [b.generate_signed_url(version="v4", expiration=timedelta(minutes=minutes), method="GET")
                    for b in blobs]
        except Exception as exc:
            raise DataSourceError("No se pudo generar la URL de descarga") from exc
