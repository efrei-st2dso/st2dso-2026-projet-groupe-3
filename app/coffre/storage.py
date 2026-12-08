"""Stockage par conteneur : Azure Blob Storage (identité managée) ou disque local pour les tests."""
from pathlib import Path

from . import settings

DOSSIERS = "dossiers"
JETONS = "jetons"
DOCUMENTS = "documents"


def _client():
    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import BlobServiceClient

    return BlobServiceClient(settings.STORAGE_ACCOUNT_URL, credential=DefaultAzureCredential())


def _chemin(container: str, name: str) -> Path:
    base = (Path(settings.DATA_DIR) / container).resolve()
    chemin = (base / name).resolve()
    if base != chemin and base not in chemin.parents:
        raise ValueError("nom de blob invalide")
    return chemin


def put(container: str, name: str, data: bytes) -> None:
    if settings.STORAGE_ACCOUNT_URL:
        _client().get_blob_client(container, name).upload_blob(data, overwrite=True)
        return
    chemin = _chemin(container, name)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(data)


def get(container: str, name: str) -> bytes | None:
    if settings.STORAGE_ACCOUNT_URL:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            return _client().get_blob_client(container, name).download_blob().readall()
        except ResourceNotFoundError:
            return None
    chemin = _chemin(container, name)
    return chemin.read_bytes() if chemin.is_file() else None


def delete(container: str, name: str) -> None:
    if settings.STORAGE_ACCOUNT_URL:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            _client().get_blob_client(container, name).delete_blob()
        except ResourceNotFoundError:
            pass
        return
    chemin = _chemin(container, name)
    if chemin.is_file():
        chemin.unlink()


def names(container: str, prefix: str = "") -> list[str]:
    if settings.STORAGE_ACCOUNT_URL:
        return [b.name for b in _client().get_container_client(container).list_blobs(name_starts_with=prefix)]
    base = Path(settings.DATA_DIR) / container
    if not base.is_dir():
        return []
    noms = [p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()]
    return sorted(n for n in noms if n.startswith(prefix))
