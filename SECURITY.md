# Security policy

Report vulnerabilities privately to the repository owner. Describe the affected version and omit credentials and real records.

BillTrack v2.1.0 is the current stable release and pins Django 5.2.19 LTS together with its tested dependencies. BillTrack v2.0.0 used Django 4.2, which is past its upstream support window. Install the selected release’s exact pins. Do not upgrade Django independently. Rehearse a compatible BillTrack update on a private copy before rollout. See the [Django support matrix](https://www.djangoproject.com/download/#supported-versions) and [v2.1 upgrade guide](docs/UPGRADE-V2.1.md).

## Dependency maintenance and Dependabot

The reviewed package pins include Pillow **13.0.0** and WeasyPrint **70.0**. The 30 November 2026 Windows office rollout verified live invoice PDF generation with those versions and Django **5.2.19**. See [dependency maintenance](docs/UPGRADE-V2.1.md#maintain-pillow-and-weasyprint-on-an-existing-installation) for an offline rehearsal and recovery procedure.

Dependabot uses GitHub's dependency graph. The 30 November 2026 audit found 221 open alerts. The graph still listed older versions, including Django 4.2.11, Pillow 10.3.0, WeasyPrint 68.1, and React Scripts 5.0.1. The affected ranges for those alerts were checked against the committed Python pins and npm lockfile. None matched those files. Audit installed packages separately when assessing a running service. Keep Dependabot enabled and verify the graph against the current default branch before triaging these alerts. See [GitHub's troubleshooting guide](https://docs.github.com/en/code-security/reference/supply-chain-security/troubleshoot-dependabot/dependabot-errors).

## Installation security

Run the application in a local or access-controlled private deployment with `DEBUG=False` and a private `SECRET_KEY`. Keep databases, settings, uploads, logs, exports and backups private. The published source contains generic organisation settings. Configure real identities and payment details locally.

Enable SMTP and account recovery features after checking the destination installation. Keep authenticator secrets and the superuser emergency key private.
