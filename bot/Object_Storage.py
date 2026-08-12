"""Object storage for generated charts (local default, S3-compatible optional)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from urllib import error, request

from .Scale_Config import ScaleConfig, load_scale_config


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_OBJECT_ROOT = PROJECT_ROOT / "data" / "object_storage"


class ObjectStorageError(RuntimeError):
    """Raised when chart bytes cannot be stored or retrieved."""


def _storage_key(prefix: str, relative_name: str) -> str:
    clean = str(relative_name or "").replace("\\", "/").lstrip("/")
    base = str(prefix or "charts").strip("/")
    return f"{base}/{clean}" if base else clean


class LocalObjectStorage:
    """Filesystem-backed object storage under data/object_storage/."""

    def __init__(self, root: Path | None = None, prefix: str = "charts") -> None:
        self.root = Path(root or LOCAL_OBJECT_ROOT)
        self.prefix = prefix
        self.root.mkdir(parents=True, exist_ok=True)

    def put_file(self, local_path: str | Path, *, key: str | None = None) -> str:
        path = Path(local_path)
        if not path.is_file():
            raise ObjectStorageError(f"missing local file: {path}")
        object_key = key or _storage_key(self.prefix, path.name)
        destination = self.root / object_key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(path.read_bytes())
        return object_key

    def put_bytes(self, payload: bytes, *, key: str, content_type: str = "") -> str:
        del content_type
        object_key = key
        destination = self.root / object_key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(payload)
        return object_key

    def get_bytes(self, key: str) -> bytes:
        path = self.root / key
        if not path.is_file():
            raise ObjectStorageError(f"object not found: {key}")
        return path.read_bytes()

    def open_local_path(self, key: str) -> Path:
        path = self.root / key
        if not path.is_file():
            raise ObjectStorageError(f"object not found: {key}")
        return path

    def exists(self, key: str) -> bool:
        return (self.root / key).is_file()


class S3CompatibleObjectStorage:
    """Minimal S3-compatible PUT/GET via signed-style basic auth or path-style URL.

    Uses HTTP PUT/GET against OBJECT_STORAGE_ENDPOINT/bucket/key. Operators who
    need SigV4 should place a reverse-compatible gateway or use local storage.
    """

    def __init__(self, config: ScaleConfig) -> None:
        if not config.object_storage_bucket:
            raise ObjectStorageError("OBJECT_STORAGE_BUCKET is required for s3 backend")
        endpoint = config.object_storage_endpoint.rstrip("/")
        if not endpoint:
            raise ObjectStorageError("OBJECT_STORAGE_ENDPOINT is required for s3 backend")
        self.endpoint = endpoint
        self.bucket = config.object_storage_bucket
        self.access_key = config.object_storage_access_key
        self.secret_key = config.object_storage_secret_key
        self.prefix = config.object_storage_prefix

    def _url(self, key: str) -> str:
        return f"{self.endpoint}/{self.bucket}/{key.lstrip('/')}"

    def _headers(self, content_type: str = "application/octet-stream") -> dict[str, str]:
        headers = {"Content-Type": content_type or "application/octet-stream"}
        if self.access_key and self.secret_key:
            token = f"{self.access_key}:{self.secret_key}".encode("utf-8")
            import base64

            headers["Authorization"] = "Basic " + base64.b64encode(token).decode("ascii")
        return headers

    def put_file(self, local_path: str | Path, *, key: str | None = None) -> str:
        path = Path(local_path)
        object_key = key or _storage_key(self.prefix, path.name)
        return self.put_bytes(
            path.read_bytes(),
            key=object_key,
            content_type="image/png" if path.suffix.lower() == ".png" else "text/csv",
        )

    def put_bytes(self, payload: bytes, *, key: str, content_type: str = "") -> str:
        req = request.Request(
            self._url(key),
            data=payload,
            method="PUT",
            headers=self._headers(content_type or "application/octet-stream"),
        )
        try:
            with request.urlopen(req, timeout=30) as response:
                if int(getattr(response, "status", 200) or 200) >= 400:
                    raise ObjectStorageError(f"object put failed: HTTP {response.status}")
        except error.HTTPError as exc:
            raise ObjectStorageError(f"object put failed: HTTP {exc.code}") from exc
        except error.URLError as exc:
            raise ObjectStorageError(f"object put failed: {exc.reason}") from exc
        return key

    def get_bytes(self, key: str) -> bytes:
        req = request.Request(self._url(key), method="GET", headers=self._headers())
        try:
            with request.urlopen(req, timeout=30) as response:
                return response.read()
        except error.HTTPError as exc:
            raise ObjectStorageError(f"object get failed: HTTP {exc.code}") from exc
        except error.URLError as exc:
            raise ObjectStorageError(f"object get failed: {exc.reason}") from exc

    def open_local_path(self, key: str) -> Path:
        payload = self.get_bytes(key)
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
        cache_dir = LOCAL_OBJECT_ROOT / "_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        name = Path(key).name or digest
        path = cache_dir / f"{digest}_{name}"
        path.write_bytes(payload)
        return path

    def exists(self, key: str) -> bool:
        try:
            self.get_bytes(key)
            return True
        except ObjectStorageError:
            return False


def get_object_storage(config: ScaleConfig | None = None) -> LocalObjectStorage | S3CompatibleObjectStorage:
    active = config or load_scale_config()
    if active.uses_s3_object_storage:
        return S3CompatibleObjectStorage(active)
    return LocalObjectStorage(prefix=active.object_storage_prefix)


def publish_chart_artifacts(
    *,
    png_path: str | Path,
    csv_path: str | Path | None = None,
    config: ScaleConfig | None = None,
) -> dict[str, str]:
    """Copy chart artifacts into object storage and return storage keys."""
    storage = get_object_storage(config)
    png = Path(png_path)
    png_key = storage.put_file(png)
    result = {
        "png_path": str(png),
        "png_storage_key": png_key,
        "csv_path": str(csv_path or ""),
        "csv_storage_key": "",
    }
    if csv_path and Path(csv_path).is_file():
        result["csv_storage_key"] = storage.put_file(csv_path)
    return result


def resolve_chart_path(
    path_or_key: str,
    *,
    config: ScaleConfig | None = None,
) -> str:
    """Return a readable local filesystem path for a chart path or storage key."""
    candidate = Path(path_or_key)
    if candidate.is_file():
        return str(candidate)
    storage = get_object_storage(config)
    try:
        return str(storage.open_local_path(path_or_key))
    except ObjectStorageError:
        # Try prefix-normalized key when callers pass a basename.
        active = config or load_scale_config()
        key = _storage_key(active.object_storage_prefix, Path(path_or_key).name)
        return str(storage.open_local_path(key))
