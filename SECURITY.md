# Security policy

Report vulnerabilities privately to the repository owner. Describe the affected version and omit credentials and real records.

BillTrack v2.0.0 is the stable release. It uses an unsupported Django 4.2 version. The v2.1.0-rc.1 prerelease pins Django 5.2.19 LTS and its tested dependencies. Install the pins for the selected release and rehearse upgrades on a private copy. See the [Django support matrix](https://www.djangoproject.com/download/#supported-versions) and [prerelease upgrade guide](docs/UPGRADE-V2.1.md).

Run the application in a local or access-controlled private deployment with `DEBUG=False` and a private `SECRET_KEY`. Keep databases, settings, uploads, logs, exports and backups private. The published source contains generic organisation settings. Configure real identities and payment details locally.

Enable SMTP and account recovery features after checking the destination installation. Keep authenticator secrets and the superuser emergency key private.
