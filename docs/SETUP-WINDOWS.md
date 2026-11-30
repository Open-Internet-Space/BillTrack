# Set up a new Windows copy

Use this page for a **new copy with an empty database**. If you only want to use the office application, open its usual browser address. To update it, use [Office operation and updates](PRODUCTION-WINDOWS.md).

Choose a new folder on an available drive. Keep it separate from any live BillTrack installation.

## Install with the launcher

1. Install Python **3.11 or 3.12**, a supported Node.js version with npm, and the PDF libraries. Open a new PowerShell window to pick up changes to your PATH. [Check prerequisites](#1-check-what-you-need)
2. From the BillTrack repository, choose **Code → Download ZIP** on `master` and extract the complete archive to a local folder. The folder that contains `manage.py` should also contain `install_billtrack.bat`. If you use the stable release archive and it lacks the launcher, use the manual sequence below. [BillTrack source](https://github.com/Open-Internet-Space/BillTrack)
3. Double-click `install_billtrack.bat`, or run `.\install_billtrack.bat` from PowerShell to keep the output visible. Let the installation finish. Choose your own administrator login and password when prompted. Password characters are hidden while you type.
4. Double-click `start_billtrack.bat`, leave its window open, and open <http://127.0.0.1:8000/>. Sign in and check the dashboard and Django Admin at <http://127.0.0.1:8000/admin/>. Read `logs\server.log` if startup fails. Press **Ctrl+C** in the server window to stop it.

The launcher creates `.venv`, installs the exact application dependency pins, creates a private `.env` if needed, verifies PDF generation, builds the browser interface, collects static assets and initializes `db.sqlite3`. It keeps an existing `.env` and stops if it finds a database. The normal launcher does not register a Windows task. See the operations guide for unattended startup and the backup guide before adding real records. [Windows operation](PRODUCTION-WINDOWS.md) · [Backup and recovery](BACKUP-RESTORE.md)

If you cancel the administrator prompt after the database is created, finish that step with `.\.venv\Scripts\python.exe manage.py createsuperuser` from the application folder. If the destination has no internet connection, prepare the bundle and native prerequisites on a matching connected computer. [Offline installation](SETUP-OFFLINE.md)

## 1. Check what you need

Use Python 3.11 or 3.12 for the launcher, and Node.js 22.22.2+ in the 22 series, 24.15+ in the 24 series, or 26+. Install Node.js with npm. Install MSYS2 if the PDF libraries are missing, then run `pacman -S mingw-w64-ucrt-x86_64-pango` in the **MSYS2 UCRT64** terminal. Standard MSYS2 paths are detected automatically. [Python for Windows](https://www.python.org/downloads/windows/) · [Node.js](https://nodejs.org/en/download) · [MSYS2](https://www.msys2.org/)

Open **PowerShell** from the Start menu and check:

```powershell
python --version
node --version
npm.cmd --version
```

Each command should print a version. If a command is not recognised, install the missing tool and open a new PowerShell window before continuing.

## 2. Open the correct folder

Download the source ZIP for [BillTrack v2.1.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.1.0), or clone the repository and check out that release tag in a new folder. Open the extracted or cloned folder in File Explorer, right-click an empty area, and choose **Open in Terminal**. Use a PowerShell tab.

Run:

```powershell
Get-Location
Test-Path .\manage.py
```

Confirm that the displayed location is your chosen new folder and that the second command returns `True`. Use that folder for the commands below.

## 3. Install the Python packages

A virtual environment keeps this copy's Python packages separate from other applications.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands install the release’s pinned versions, including Django 5.2.19 LTS. Do not upgrade Django independently. If installation ends with an error, resolve it before continuing.

## 4. Create this copy's private settings

Check whether `.env` already exists:

```powershell
Test-Path .env
```

If it shows `False`, create it:

```powershell
Copy-Item .env.example .env
```

If it shows `True`, keep the existing file and review it; do not overwrite its secrets. Open it in Notepad:

```powershell
notepad .env
```

For a new copy, generate its own random key:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

Paste the result after `SECRET_KEY=` in `.env`. Keep it private. Keep `DEBUG=False`, and leave the local-only host settings from `.env.example` for now. Leave optional email and network settings blank until you need them. If WeasyPrint needs a DLL search folder, set `WEASYPRINT_DLL_DIRECTORIES` to the actual library folder on this computer. This setting is commented out in `.env.example`.

If the office application also runs on this computer, add `http://localhost:8001,http://127.0.0.1:8001` to the comma-separated `CSRF_TRUSTED_ORIGINS` list in this development copy's `.env`. Port 8001 keeps the test copy separate from the office application on port 8000.

Save and close Notepad. Do not copy the office `.env`, database or uploads into this copy.

## 5. Create the new database and administrator account

**Run this only for the new copy, using its own database.** The `migrate` command prepares its database tables; it is not an office upgrade procedure.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Follow the prompts to choose your administrator username and password. Nothing appears while you type a password; that is normal. There is no default login or sample business data.

## 6. Prepare the browser files

From the folder containing `manage.py`, run:

```powershell
Set-Location frontend
npm.cmd ci
$env:BUILD_PATH = '../frontend_build'
npm.cmd run build
Remove-Item Env:BUILD_PATH
Set-Location ..
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
.\.venv\Scripts\python.exe manage.py check
```

`npm ci` installs the listed browser packages. The build prepares the pages, and `collectstatic` gathers the files needed to display them. Wait for each command to finish successfully.

## 7. Start the correct type of copy

**Development on a computer already running the office application:**

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001 --noreload
```

Open <http://127.0.0.1:8001>. This temporary test server is only for development. Press **Ctrl+C** in its PowerShell window to stop it. Do not run `scripts/serve.py` or `start_billtrack.bat` for this test copy while the office server uses port 8000.

**A separate new installation, with port 8000 available:**

```powershell
.\.venv\Scripts\python.exe scripts/serve.py
```

Open <http://127.0.0.1:8000>. This uses Waitress, the server intended for daily operation. Keep the window open while using it; **Ctrl+C** stops a manually started server. Server messages are saved in `logs/server.log`.

## 8. Enter your organisation details

Open `/admin/` at the same browser address and sign in with the administrator account you created. Go to **System Settings**, enter your organisation details and upload your logo. An organisation name is required before printing. See [Private settings](PRIVATE-CONFIGURATION.md).

If financial actions require the application's Admin role, set that role in the administrator's user profile. Test with made-up records first, including an invoice PDF.

## 9. Before relying on the new installation

Configure [backups](BACKUP-RESTORE.md). A developer or administrator should set up automatic startup and any office-network access for this copy, following [daily operation](PRODUCTION-WINDOWS.md). These commands do not create a Windows startup task or change firewall rules.

## Archive a complete setup

After the browser assets have been built and collected, use `backup_full.bat --destination "<existing private backup folder>"` for a restorable ZIP of the configured application. It removes recognised full backup ZIPs older than 72 hours only after the new ZIP passes verification. See [full setup backup and restore](BACKUP-RESTORE.md#full-setup-backup-on-windows).

## If something goes wrong

| What you see | What to check |
| --- | --- |
| GitHub shows 404 | Check the repository or tag address and use the stable release link above. |
| A command is not recognised | Check the required tool is installed, then reopen PowerShell. |
| `manage.py` cannot be found | Return to the chosen application folder. |
| PDF library errors | Check the Windows WeasyPrint libraries and the path in `.env`. |
| Port already in use | Keep the office server running; use port 8001 for development. |
| A submitted form is rejected on port 8001 | Check this copy's `CSRF_TRUSTED_ORIGINS` includes its exact port-8001 address, then restart the test server. |
| The server fails to start | Read the error or `logs/server.log`; do not change the live copy to fix a test-copy error. |
