# TechBridge MSP CRM

Group 28's ITP700 project for a fictional IT support business. The CRM connects
companies, contacts, enquiries, deals and follow-up notes.

## Open the Windows application

Use the `TechBridgeCRM.exe` supplied with the presentation handover. Double-click
it and choose a password on first run. Sign in as `rep`, `rep_north`, `manager` or
`admin` with that password. The administrator can maintain staff accounts.

Keep the TechBridge control window open while using the browser. Its **Open CRM**,
**Back up records** and **Restore backup** buttons manage the local workspace.
Closing that window stops the server. See [Windows instructions](INSTALL_WINDOWS.txt).

The presentation build is one Windows x64 EXE with its runtime and local assets
embedded. Python and Docker are needed only for the separate source workflows.
The application saves SQLite records under `%LOCALAPPDATA%\TechBridgeCRMGroup28`.

## Basic workflow

1. Add a company and a contact at that company.
2. Record a lead and its enquiry source.
3. Convert the eligible lead, then edit the new deal's stage and value.
4. Log an activity against one contact or one deal.
5. Review the dashboard, search lists or export Companies, Leads and Deals to CSV.

Representatives see their assigned or owned records. Managers and administrators
can review business records across staff. Staff administration also requires the
appropriate account permissions. Email activities record notes about emails.

## What changed after Phase 5

The presentation build adds a revised interface, 25-row list pages, fictional
regional starting records and a windowed first-run/backup launcher. The CRM models,
migration sequence, access rules and conversion transaction remain the submitted
foundation. The submitted report remains a record of its original build and tests.
See [presentation build notes](docs/PRESENTATION_BUILD.md) for the change details.

## Run or rebuild from source

Use Python 3.12 x64 and `requirements-lock.txt`. Run `python launch_crm.py` from
the installed source environment to open the windowed SQLite application.
[Developer notes](docs/DEVELOPMENT.md) cover setup, tests and the one-file build.

The original PostgreSQL 16/Docker option remains available. Install Docker Desktop,
copy `.env.example` to `.env`, replace its placeholders and keep `.env` private.
From the source folder run `docker compose up --build`, then open
`http://127.0.0.1:8000`. That option uses `admin`, `manager` and `rep` with the
password chosen in `DEMO_PASSWORD`. It has a separate database from the EXE.
Stop with Ctrl+C and `docker compose down`. Adding `-v` deletes its database volume.

## Data and limits

Initial regional records are fictional and use reserved `.test` email addresses.
Never commit working databases, passwords, backups or local settings. Copy selected
backups to another private device, since a copy on the same laptop cannot cover
loss of that laptop.

Django hashes account passwords. This local application uses loopback HTTP and
ordinary SQLite/backup file storage. A public or shared deployment needs a separate
review of HTTPS, encrypted storage and operational security. This repository does
not claim that a fresh computer or a disconnected network has passed acceptance
unless a separate test record supports that result.
