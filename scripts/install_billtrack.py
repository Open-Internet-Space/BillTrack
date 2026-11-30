"""Install a fresh BillTrack copy or prepare its offline dependencies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQUIREMENTS = ROOT / "requirements.txt"
FRONTEND = ROOT / "frontend_build"
BUNDLE = ROOT / "offline-bundle"
DATABASE = ROOT / "db.sqlite3"


def run(*command, cwd=ROOT, env=None):
    subprocess.run(command, cwd=cwd, env=env, check=True)


def pip_install(python, *options):
    run(python, "-m", "pip", "--disable-pip-version-check", "install",
        *options, "-r", REQUIREMENTS)


def build_frontend(destination):
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not shutil.which("node") or not npm:
        raise ValueError("Install a supported Node.js version with npm first. See docs/SETUP-WINDOWS.md or docs/SETUP-LINUX.md.")
    run(npm, "ci", "--engine-strict", cwd=ROOT / "frontend")
    run(npm, "run", "build", cwd=ROOT / "frontend",
        env={**os.environ, "BUILD_PATH": str(destination)})


def bundle_metadata():
    return {
        "platform": sysconfig.get_platform(),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "requirements_sha256": hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest(),
    }


def prepare_bundle():
    if BUNDLE.exists():
        raise ValueError("Move the existing offline-bundle folder aside before preparing a new one.")
    with TemporaryDirectory(prefix="billtrack-bundle-", dir=ROOT) as temporary:
        staging = Path(temporary) / BUNDLE.name
        wheels = staging / "wheelhouse"
        wheels.mkdir(parents=True)
        run(sys.executable, "-m", "pip", "--disable-pip-version-check", "download",
            "--only-binary=:all:", "--dest", wheels, "-r", REQUIREMENTS)
        build_frontend(staging / FRONTEND.name)
        (staging / "bundle.json").write_text(json.dumps(bundle_metadata(), indent=2), encoding="utf-8")
        staging.rename(BUNDLE)
    print("Offline bundle ready. Copy offline-bundle and the matching BillTrack source to the offline computer.")


def validate_bundle():
    metadata = BUNDLE / "bundle.json"
    build = BUNDLE / FRONTEND.name
    if not metadata.is_file() or not (BUNDLE / "wheelhouse").is_dir() or not (build / "index.html").is_file() or not (build / "static").is_dir():
        raise ValueError("The offline bundle is incomplete. Follow docs/SETUP-OFFLINE.md to prepare it.")
    if json.loads(metadata.read_text(encoding="utf-8")) != bundle_metadata():
        raise ValueError("The offline bundle must match this platform, Python version and requirements.txt.")


def create_configuration():
    config = ROOT / ".env"
    if config.exists():
        return
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    contents = template.replace("\nSECRET_KEY=\n", f"\nSECRET_KEY={secrets.token_urlsafe(50)}\n", 1)
    with os.fdopen(os.open(config, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
        handle.write(contents)


def install(offline, no_admin):
    if DATABASE.exists():
        raise ValueError("An existing database was found. For updates or restores, follow docs/BACKUP-RESTORE.md.")
    if offline:
        validate_bundle()
    run(sys.executable, "-m", "venv", VENV)
    if offline:
        pip_install(PYTHON, "--no-index", "--only-binary=:all:", "--find-links", BUNDLE / "wheelhouse")
    else:
        pip_install(PYTHON)
    create_configuration()
    print("Checking PDF generation...", flush=True)
    run(PYTHON, "-c", "from dotenv import load_dotenv; load_dotenv('.env'); "
        "from weasyprint import HTML; HTML(string='<p>BillTrack PDF check</p>').write_pdf()")
    if offline:
        shutil.copytree(BUNDLE / FRONTEND.name, FRONTEND, dirs_exist_ok=True)
    else:
        build_frontend(FRONTEND)
    run(PYTHON, "manage.py", "check")
    run(PYTHON, "manage.py", "collectstatic", "--noinput")
    run(PYTHON, "manage.py", "migrate", "--noinput")
    if not no_admin:
        print("Create your administrator login. Password typing is hidden.", flush=True)
        run(PYTHON, "manage.py", "createsuperuser")
    print("Setup complete. Start BillTrack with the command below, then open http://127.0.0.1:8000/.")
    print("start_billtrack.bat" if os.name == "nt" else "sh install_billtrack.sh --start")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="install from the local offline-bundle folder")
    mode.add_argument("--prepare-offline", action="store_true", help="download wheels and build assets into offline-bundle")
    mode.add_argument("--start", action="store_true", help="start an installed copy at 127.0.0.1:8000")
    parser.add_argument("--no-admin", action="store_true", help="skip the interactive administrator prompt")
    args = parser.parse_args()
    try:
        if args.start:
            if not PYTHON.is_file() or not DATABASE.is_file():
                raise ValueError("Install BillTrack first.")
            run(PYTHON, "-m", "waitress", "--listen=127.0.0.1:8000", "estate_project.wsgi:application")
        else:
            if sys.version_info[:2] not in {(3, 11), (3, 12)}:
                raise ValueError("Use Python 3.11 or 3.12. Python 3.11 is preferred on Windows.")
            if args.prepare_offline:
                if DATABASE.exists():
                    raise ValueError("Prepare the bundle from a fresh extraction of the source.")
                prepare_bundle()
            else:
                install(args.offline, args.no_admin)
    except subprocess.CalledProcessError as error:
        print(f"BillTrack stopped because a setup command failed (exit {error.returncode}). "
              "See the command output above and the platform setup guide.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"BillTrack: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
