# Install BillTrack on a computer without internet access

Prepare the files on a connected computer, then transfer them by USB or an approved file-transfer method. Use a connected computer with the **same operating system, CPU architecture, and Python major/minor version** as the destination. For Linux, use the same distribution release. Use the same BillTrack source archive for both steps.

## 1. Prepare the system prerequisites

On the connected computer, have Python 3.11 or 3.12 and Node.js with npm available. Use Node.js 22.22.2+ in the 22 series, 24.15+ in the 24 series, or 26+. The destination needs the matching Python major/minor version and the native PDF libraries. The prebuilt interface in the bundle lets the destination run without Node.js.

### Windows

1. Obtain the full offline Python 3.11 Windows x64 installer and the full MSYS2 x64 installer from the official download links in the [Windows setup guide](SETUP-WINDOWS.md#2-install-the-three-prerequisites). A Python install-manager bootstrap alone needs connectivity to fetch Python.
2. If Pango is already installed on the destination, skip the package transfer. Otherwise use a connected MSYS2 installation with the same baseline as the destination, before installing Pango there. Open **MSYS2 UCRT64** and download Pango and its missing dependencies into a folder you can transfer. Update both baselines to the same package versions first if the connected installation requires an MSYS2 update.

   ```sh
   mkdir -p /c/BillTrackOffline/pango
   pacman -Sw --cachedir /c/BillTrackOffline/pango mingw-w64-ucrt-x86_64-pango
   ```

3. On the offline computer install Python and MSYS2 from the transferred installers. If you collected the Pango packages, copy the `pango` folder to `C:\BillTrackOffline` and run the following command in **MSYS2 UCRT64**.

   ```sh
   pacman -U /c/BillTrackOffline/pango/*.pkg.tar.zst
   ```

   A missing dependency means the package set was incomplete for the destination's baseline. Collect the missing signed packages on the connected computer and retry. For a non-default MSYS2 path, copy `.env.example` to `.env` only if you also generate and set a private key as described in the manual Windows guide, then set `WEASYPRINT_DLL_DIRECTORIES` to the actual UCRT64 DLL directory. Alternatively, let the first installer attempt generate `.env`, correct the DLL directory there, and rerun.

### Ubuntu 24.04 or Debian 12

If Python, its venv module and the PDF libraries are already installed on the destination, skip this step. Otherwise, use a connected machine or VM with the same distribution, CPU architecture and installed-package baseline as the destination. Use the following commands to download the packages before installing any of the prerequisites on that donor.

```sh
mkdir -p "$PWD/native-debs/partial"
sudo apt-get update
sudo apt-get -o "Dir::Cache::archives=$PWD/native-debs" --download-only install \
  python3 python3-venv libpango-1.0-0 libpangoft2-1.0-0 \
  libharfbuzz0b libharfbuzz-subset0 fonts-dejavu-core fonts-liberation
```

Transfer the `native-debs` folder and run the following command from its parent folder on the offline computer.

```sh
sudo apt-get --no-download install ./native-debs/*.deb
```

The download includes only packages the donor needs. If APT reports a missing dependency, collect it from the same distribution release and retry. For additional platform details, see the [Linux prerequisites](SETUP-LINUX.md#2-install-prerequisites).

## 2. Build the BillTrack offline bundle

Extract a fresh copy of the BillTrack source on the connected computer. Use an archive from `master` that contains both launchers and keep the archive for the destination. Open PowerShell or Terminal in the folder that contains `manage.py`, then run the command for your platform. [BillTrack source](https://github.com/Open-Internet-Space/BillTrack)

| Platform | Command |
| --- | --- |
| Windows PowerShell | `.\install_billtrack.bat --prepare-offline` |
| Linux Terminal | `sh install_billtrack.sh --prepare-offline` |

Wait for **Offline bundle ready**. The `offline-bundle` folder contains Python wheels, the prebuilt browser interface and compatibility information. The bundle uses the Django version pinned in `requirements.txt`. Copy the bundle alongside `manage.py` in the matching fresh source on the offline computer. Keep `.env`, databases, backups, virtual environments and `node_modules` out of the transfer.

Before you leave the connected computer, check for the following items inside `offline-bundle`.

| Item | What to look for |
| --- | --- |
| `wheelhouse/` | Python package files ending in `.whl`, including the pinned Django wheel |
| `frontend_build/` | An `index.html` file and a `static/` directory |
| `bundle.json` | The platform, Python version and requirements checksum |

Transfer Python or native prerequisites separately as needed. Keep the complete source archive and bundle together so you can reinstall the same BillTrack version later.

## 3. Install and open BillTrack offline

Open PowerShell or Terminal in the extracted source folder on the offline computer.

| Platform | Install | Start after installation |
| --- | --- | --- |
| Windows | `.\install_billtrack.bat --offline` | `.\start_billtrack.bat` |
| Linux | `sh install_billtrack.sh --offline` | `sh install_billtrack.sh --start` |

The installer uses the local wheels and the prebuilt interface. It checks PDF generation, creates the database and prompts you to choose an administrator login and password. If the prompt is cancelled after database setup, run Django's `createsuperuser` command with the installed virtual environment as shown in the [Windows guide](SETUP-WINDOWS.md#3-install-billtrack) or [Linux guide](SETUP-LINUX.md#3-install-and-initialize).

With the server running, open [BillTrack on this computer](http://127.0.0.1:8000/), sign in and check that the dashboard loads. Confirm PDF printing before using it for bills. Local billing and printing work offline. Email and remote access depend on the corresponding network connection and configuration.

For automatic startup and backups, continue with the [Windows guide](SETUP-WINDOWS.md) or the [Linux guide](SETUP-LINUX.md).

## Troubleshooting

| Message or symptom | What to check |
| --- | --- |
| The offline bundle is incomplete | Verify that `offline-bundle` is directly beside `manage.py` and has the three items listed above. Extract any ZIP before running the launcher. |
| The offline bundle must match this platform, Python version and requirements | Prepare it again with the destination's architecture, operating system and Python major/minor version. Use the same source archive at both ends. Use the same Linux distribution release. |
| No matching distribution found | Check the wheelhouse and use the complete bundle from a matching connected computer. The offline installer uses only its local wheelhouse. |
| PDF check fails | Install or repair the native PDF libraries. On Windows check the actual directory containing `libpango-1.0-0.dll`. For a custom directory, set `WEASYPRINT_DLL_DIRECTORIES` in the generated `.env` and rerun before the database is created. |
| An existing database was found | Check that you are in the new application folder. If you previously reached the administrator prompt, finish account creation using the command in step 3. See backup and recovery for updating an existing installation. |
| The server cannot bind to port 8000 | Check whether a BillTrack server is already running on this computer. Use its existing address or stop the duplicate manual instance before starting the new copy. |

For a transfer of existing business records or a version update, use the backup and restore procedure for your database history. [Backup and recovery](BACKUP-RESTORE.md)
