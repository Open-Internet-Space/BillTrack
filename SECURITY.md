# Security policy

Report vulnerabilities privately to the repository owner. Describe the affected version and omit credentials and real records.

BillTrack v2.1.0 is the current stable release and pins Django 5.2.19 LTS together with its tested dependencies. BillTrack v2.0.0 used Django 4.2, which is past its upstream support window. Install the selected release’s exact pins. Do not upgrade Django independently. Rehearse a compatible BillTrack update on a private copy before rollout. See the [Django support matrix](https://www.djangoproject.com/download/#supported-versions) and [v2.1 upgrade guide](docs/UPGRADE-V2.1.md).

Run the application in a local or access-controlled private deployment with `DEBUG=False` and a private `SECRET_KEY`. Keep databases, settings, uploads, logs, exports and backups private. The published source contains generic organisation settings. Configure real identities and payment details locally.

Enable SMTP and account recovery features after checking the destination installation. Keep authenticator secrets and the superuser emergency key private.
