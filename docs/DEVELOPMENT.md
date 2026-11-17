# Working on TechBridge

The business code is in `crm/`. Models define the database rules, forms validate
input, views enforce access and handle actions, and templates display the result.
`launch_crm.py` supplies the windowed SQLite workspace. `desktop.py` retains the
earlier command-line startup/backup workflow. Neither launcher changes the
business-model definitions.

## Source setup on Windows

Install Python 3.12 x64. From the source folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.venv\Scripts\python.exe launch_crm.py
```

The windowed launcher asks for the first password and stores local records in
`%LOCALAPPDATA%\TechBridgeCRMGroup28`. Keep that folder private. Source dependency
installation requires internet. The build embeds the local runtime and assets.

## Tests

```powershell
$env:USE_SQLITE = '1'
.venv\Scripts\python.exe manage.py test crm --verbosity 2
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

The suite includes pagination checks for ownership, search, stable pages and full
CSV selection. Django creates and destroys its test database. Do not point tests
at someone else's working data. To test PostgreSQL, unset USE_SQLITE and supply
the appropriate POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER and
POSTGRES_PASSWORD for an isolated local test server. Its user needs permission to
create the test database.

## One-file Windows build

```powershell
.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\build_workspace.ps1
```

The helper defaults to `.venv\Scripts\python.exe`. Set `-PythonExecutable` when
using another prepared Python 3.12 x64 environment. The output is the single
`dist/TechBridgeCRM.exe`. Run it in a new folder, create an isolated workspace and
check login, role access, validation, conversion, pagination, CSV and recovery.
Keep the source, dependency licences and test evidence with the project handover.
Do not weaken PowerShell policy to run a script. If policy blocks it, ask the
administrator to use the permitted build workflow.

`build_windows.ps1` and `desktop.py` retain the original console/folder build for
compatibility. That output requires its whole `_internal` folder. It is distinct
from the presentation one-file build.

## PostgreSQL with Docker

Follow README.md and replace the placeholders when copying `.env.example` to `.env`.
Compose starts PostgreSQL and the Django web service, then exposes the application
on `127.0.0.1:8000`. `docker compose down` retains the named data volume. Adding
`-v` removes it. The windowed SQLite workspace does not share that database.

## PostgreSQL backup and separate restore

Use a new dated backup filename and a separate empty restore database. These
commands use the default names from `.env.example`; adjust them to the actual
local configuration. Record the recovery result rather than assuming success.

```powershell
New-Item -ItemType Directory -Force backups
docker compose exec -T db pg_dump -U techbridge -d techbridge_crm -Fc -f /tmp/techbridge.dump
docker compose cp db:/tmp/techbridge.dump ./backups/techbridge.dump
docker compose exec -T db createdb -U techbridge techbridge_restore_check
docker compose cp ./backups/techbridge.dump db:/tmp/restore-check.dump
docker compose exec -T db pg_restore -U techbridge --exit-on-error -d techbridge_restore_check /tmp/restore-check.dump
docker compose exec -T db psql -U techbridge -d techbridge_restore_check -c "SELECT count(*) FROM crm_company;"
```

If the restore-check database exists, choose another empty database. Do not remove
working records automatically. Keep backups private and copy selected backups to
another device.

## Migration history and limits

Preserve migrations 0002 through 0005 and any applied history. Data preflight
rejects invalid older records so they can be backed up and corrected. An unrelated
unpublished migration history needs reconciliation instead of faking migrations.

This is a local academic application. Wider deployment needs separate work on
HTTPS, encrypted storage, abuse protection, auditing and backup operations. SQLite
does not provide PostgreSQL's row-level SELECT FOR UPDATE locking. Check that
concurrency behaviour through the PostgreSQL configuration. Keep secrets, databases,
private member learning notes and correspondence outside the public repository.
