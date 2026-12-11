"""Persistent vault key storage for a trusted, private POSIX directory."""
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

from .secret_vault import SecretVault


class KeyStoreError(RuntimeError):
    pass


def load_or_create_key(directory: Path, *, allow_create: bool = False) -> bytes:
    if os.name != 'posix':
        raise KeyStoreError('Private key storage requires POSIX permissions')
    directory = Path(directory)
    if allow_create:
        directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise KeyStoreError('Key directory must be private and owned by the service user')
    target = directory / 'vault.key'
    if allow_create and not target.exists():
        temporary = None
        try:
            with NamedTemporaryFile(dir=directory, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(SecretVault.generate_key())
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary, target)
            except FileExistsError:
                pass
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    try:
        fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        raise KeyStoreError('Vault key unavailable') from exc
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise KeyStoreError('Vault key must be a private regular file')
        key = stream.read(33)
    if len(key) != 32:
        raise KeyStoreError('Vault key has invalid length')
    return key
