# Security policy

Report vulnerabilities privately to the repository owner. Describe the affected version and omit credentials and real records.

BillTrack **2.2 LTS** is the maintenance line for security and reliability fixes. BillTrack v2.2.2 pins **Django 5.2.19 LTS**. BillTrack v2.0.0 used Django 4.2, which is past its upstream support window. Install the release’s exact pins and do not upgrade Django independently. Rehearse a compatible BillTrack update on a private copy before rollout. [BillTrack 2.2 LTS release and upgrade guide](docs/RELEASE-v2.2.2.md) · [Django support matrix](https://www.djangoproject.com/download/#supported-versions)

## Dependency maintenance and Dependabot

The reviewed package pins include Pillow **13.0.0**, WeasyPrint **70.0**, and Brotli **1.2.1**. The Brotli pin addresses CVE-2026-111497. The Windows compatibility rehearsal used Python **3.11.18**, pip **26.2**, and setuptools **84.1.0**. Update the interpreter and packaging tools at the host level and verify the application in an isolated environment before rollout. [Brotli advisory](https://github.com/advisories/GHSA-9v8h-qqgm-4m35) · [Dependency maintenance and rollback](docs/UPGRADE-V2.1.md#maintain-pillow-and-weasyprint-on-an-existing-installation)

Dependabot uses GitHub's dependency graph. An earlier review on 30 November 2026 recorded 221 alerts against older graph entries. Treat that number as historical. Verify the current graph against the default branch before triaging alerts, and audit installed packages separately when assessing a running service. Keep Dependabot enabled. [GitHub dependency graph troubleshooting](https://docs.github.com/en/code-security/reference/supply-chain-security/troubleshoot-dependabot/dependency-graph-errors)

## Installation security

Run the application in a local or access-controlled private deployment with `DEBUG=False` and a private `SECRET_KEY`. Keep databases, settings, uploads, logs, exports and backups private. The published source contains generic organisation settings. Configure real identities and payment details locally.

Enable SMTP and account recovery features after checking the destination installation. Keep authenticator secrets and the superuser emergency key private.
