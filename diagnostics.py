"""Read-only capability inspection; availability does not imply safe execution."""
import os
import platform
import shutil
import sqlite3


def capabilities(db):
    return {
        'platform': platform.system(),
        'architecture': platform.machine(),
        'logical_cpus': os.cpu_count(),
        'kvm_device_accessible': os.access('/dev/kvm', os.R_OK | os.W_OK),
        'executables': {name: bool(shutil.which(name)) for name in ('podman', 'qemu-system-x86_64', 'firecracker', 'nft', 'ip')},
        'sqlite_version': sqlite3.sqlite_version,
        'database_integrity': db.execute('PRAGMA quick_check').fetchone()[0],
        'native_execution_enabled': False,
        'mode': 'simulation',
    }
