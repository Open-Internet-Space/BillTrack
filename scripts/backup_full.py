"""Create a verified, ready-to-extract BillTrack setup and retain three days of full ZIPs."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import uuid
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

from backup import ROOT, check_destination, snapshot_database


DIRECTORIES = ('estate_app', 'estate_project', 'scripts', 'templates', 'frontend', 'frontend_build',
               'staticfiles', 'docs', 'instance', 'media', 'venv', '.venv')
EXCLUDED = {'node_modules', '__pycache__', '.git', '.cache', '.vite', 'reminder-locks', 'dev9000'}
FULL_ZIP = re.compile(
    r'(?:billtrack-full-\d{8}T\d{6}Z-[0-9a-f]{8}|estate_webapp_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})\.zip')


def ordinary(path):
    if path.is_symlink():
        return False
    return not getattr(path.lstat(), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT


def setup_files(root):
    for path in sorted(root.iterdir()):
        if path.name in DIRECTORIES and path.is_dir() and ordinary(path):
            def fail(error):
                raise error

            for base, folders, files in os.walk(path, onerror=fail):
                directory = Path(base)
                folders[:] = [name for name in folders
                              if name not in EXCLUDED and ordinary(directory / name)]
                for name in files:
                    file = directory / name
                    if not name.startswith('.') and not name.lower() == 'desktop.ini' and ordinary(file):
                        yield file
        elif path.is_file() and ordinary(path) and (path.name in ('.env', '.env.example', 'LICENSE')
                or path.suffix.lower() in ('.bat', '.md', '.py', '.txt', '.yml', '.yaml')):
            yield path


def run(root, destination, runtime_requirements=None):
    root = Path(root).resolve()
    destination = check_destination(root, destination)
    if destination == root or root in destination.parents:
        raise ValueError('Choose a full backup folder outside the application.')
    required = ('.env', 'db.sqlite3', 'manage.py', 'estate_project/settings.py',
                'frontend_build/index.html', 'staticfiles/staticfiles.json')
    for name in required:
        file = root / name
        if not file.is_file() or not ordinary(file) or not file.resolve().is_relative_to(root):
            raise FileNotFoundError(f'Missing or linked setup file: {name}')
    if not any((root / name / 'Scripts/python.exe').is_file() for name in ('venv', '.venv')):
        raise FileNotFoundError('The Windows BillTrack virtual environment is missing.')

    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    target = destination / f'billtrack-full-{stamp}-{uuid.uuid4().hex[:8]}.zip'
    with tempfile.TemporaryDirectory(prefix='.billtrack-full-', dir=destination) as folder:
        stage = Path(folder)
        snapshot = stage / 'db.sqlite3'
        snapshot_database(root / 'db.sqlite3', snapshot)
        temporary = stage / 'setup.zip'
        with ZipFile(temporary, 'w', compression=ZIP_DEFLATED, compresslevel=3) as archive:
            archive.write(snapshot, 'db.sqlite3')
            for file in setup_files(root):
                archive.write(file, file.relative_to(root).as_posix())
            if runtime_requirements is not None:
                archive.writestr('backup-runtime-requirements.txt', runtime_requirements)
            archive.writestr('RESTORE-BILLTRACK.txt',
                'Extract all files into an empty private folder. Read docs/BACKUP-RESTORE.md.\r\n'
                'On the same PC with the same base Python, use start_billtrack.bat after stopping\r\n'
                'the running installation. On another PC, rebuild the environment from\r\n'
                'backup-runtime-requirements.txt and review .env and Windows scheduled tasks.\r\n')
        with ZipFile(temporary) as archive:
            contents = set(archive.namelist())
            if (not set(required).issubset(contents)
                    or not contents.intersection({'venv/Scripts/python.exe', '.venv/Scripts/python.exe'})
                    or archive.testzip() is not None):
                raise ValueError('Full ZIP verification failed; previous backups were retained.')
        os.replace(temporary, target)

    oldest = time.time() - 3 * 86400
    removed = []
    for path in sorted(destination.iterdir()):
        if (FULL_ZIP.fullmatch(path.name) and ordinary(path) and path.is_file()
                and path != target and path.stat().st_mtime < oldest):
            path.unlink()
            removed.append(path)
    return target, removed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination', required=True, help='Existing dedicated full backup folder.')
    args = parser.parse_args()
    try:
        pins = subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'])
        archive, removed = run(ROOT, args.destination, pins)
    except (OSError, ValueError, sqlite3.Error, BadZipFile, subprocess.CalledProcessError) as error:
        print(f'FULL BACKUP ERROR: {error}', file=sys.stderr)
        return 1
    print(f'Full backup verified: {archive}')
    for path in removed:
        print(f'Removed expired full backup: {path.name}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
