"""Phase 5: migrate old passwords, create backups and restore to a test database."""
import argparse
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

from db import DB_CONFIG, transaction
from security import hash_password


def migrate():
    count = 0
    with transaction() as cur:
        cur.execute("SELECT UserID, Password FROM users FOR UPDATE")
        for user in cur.fetchall():
            old = user['Password']
            if old.startswith('pbkdf2:sha256:600000$'):
                continue
            if re.fullmatch(r'[0-9a-fA-F]{64}', old):
                print(f"User {user['UserID']}: reset required (old SHA-256 hash).")
                continue
            cur.execute('UPDATE users SET Password = %s WHERE UserID = %s',
                        (hash_password(old), user['UserID']))
            count += 1
    print(f'Migrated {count} accounts.')


def mysql_args(program):
    return [program, '--host', DB_CONFIG['host'], '--port', str(DB_CONFIG['port']),
            '--user', DB_CONFIG['user']]


def run(args, **kwargs):
    env = os.environ.copy()
    env['MYSQL_PWD'] = DB_CONFIG['password']
    subprocess.run(args, env=env, check=True, **kwargs)


def backup():
    folder = Path('backups')
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / ('university_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.sql')
    try:
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as f:
            run(mysql_args('mysqldump') + ['--single-transaction', '--no-tablespaces', DB_CONFIG['database']], stdout=f)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    print(f'Backup created: {path}')


def restore(path):
    name = DB_CONFIG['database'] + '_recovery_' + datetime.now().strftime('%Y%m%d%H%M%S')
    if not re.fullmatch(r'[A-Za-z0-9_]{1,64}', name):
        raise ValueError('Invalid recovery database name')
    # Only restore a trusted dump created by the backup command.
    run(mysql_args('mysql') + ['-e', f'CREATE DATABASE `{name}`'])
    with open(path, 'rb') as f:
        run(mysql_args('mysql') + [name], stdin=f)
    run(mysql_args('mysql') + [name, '-e', 'SHOW TABLES; SELECT COUNT(*) AS Users FROM users; SELECT COUNT(*) AS Students FROM student;'])
    print(f'Restored to {name}. Original database unchanged.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['migrate', 'backup', 'restore'])
    parser.add_argument('file', nargs='?')
    args = parser.parse_args()
    if args.action == 'migrate':
        migrate()
    elif args.action == 'backup':
        backup()
    elif args.file:
        restore(args.file)
    else:
        parser.error('restore requires a backup file')
