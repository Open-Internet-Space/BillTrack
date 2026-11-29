import os
from contextlib import closing
import sqlite3
import time
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import test_backup
from backup_full import run


class FullBackupTests(unittest.TestCase):
    def setUp(self):
        fixture = test_backup.BackupTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root, self.destination = fixture.root, fixture.destination
        for name in ('manage.py', 'frontend_build/index.html', 'staticfiles/staticfiles.json',
                     'venv/Scripts/python.exe', 'estate_project/settings.py',
                     'frontend/node_modules/local.txt', '.ua/development.txt'):
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('fixture')
        self.old = self.destination / 'estate_webapp_2026-01-01_08-00-00.zip'
        self.old.touch()
        old_time = time.time() - 4 * 86400
        os.utime(self.old, (old_time, old_time))
        self.other = self.destination / 'unrelated.zip'
        self.other.touch()
        os.utime(self.other, (old_time, old_time))

    def test_full_backup_includes_setup_and_prunes_only_old_backup(self):
        with closing(sqlite3.connect(self.root / 'db.sqlite3')) as db:
            db.execute('CREATE TABLE receipt (id INTEGER)')
        archive_path, removed = run(self.root, self.destination)
        self.assertEqual(removed, [self.old])
        self.assertTrue(self.other.is_file())
        with ZipFile(archive_path) as archive:
            self.assertIsNone(archive.testzip())
            contents = archive.namelist()
            for name in ('db.sqlite3', '.env', 'manage.py', 'frontend_build/index.html',
                         'staticfiles/staticfiles.json', 'venv/Scripts/python.exe', 'media/example.txt'):
                self.assertIn(name, contents)
            self.assertFalse(any('node_modules' in name or name.startswith('.ua/') for name in contents))

    def test_verification_failure_leaves_old_backup_in_place(self):
        with closing(sqlite3.connect(self.root / 'db.sqlite3')) as db:
            db.execute('CREATE TABLE receipt (id INTEGER)')
        with patch.object(ZipFile, 'testzip', return_value='db.sqlite3'):
            with self.assertRaises(ValueError):
                run(self.root, self.destination)
        self.assertTrue(self.old.is_file())
        self.assertEqual(set(self.destination.iterdir()), {self.old, self.other})
