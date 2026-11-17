# Presentation build changes

These changes follow the submitted Phase 5 implementation. They prepare the same
CRM for the group presentation. They do not change the submitted report or turn
planned acceptance checks into completed results.

## Application interface

The existing menu links now sit in a fixed desktop sidebar, with an account header
above the workspace. Smaller screens use a collapsible menu. The dashboard gives
the open pipeline value more space and retains the existing counts and activity
list. Tables have a shared search/action toolbar. Forms retain the single-column
layout, required markers, Save/Cancel controls and field-level errors from the
design. New styling and navigation icons are local assets.

List pages show up to 25 records. Search and ownership filtering run before
pagination. CSV export still receives every permitted search match, rather than
only the visible page. The pagination tests cover access, ordering, navigation and
export behaviour.

## Windowed Windows application

`launch_crm.py` starts the local Django application through Waitress. Its first-run
form collects the initial password. The control window opens the browser and
provides checked SQLite backup/restore controls. The default data folder is
`%LOCALAPPDATA%\TechBridgeCRMGroup28`, separate from the original Phase 5 folder.

`regional_data.py` prepares fictional Durban and Umhlanga starting records for a
new workspace. The starting set contains 80 Companies, 160 Contacts, 240 Leads,
120 Deals and 240 Activities. The four initial usernames are `admin`, `manager`,
`rep` and `rep_north`. Their initial password comes from the setup form.
No working database, local secret or password belongs in the source repository.

## Design foundation retained

The six CRM models and existing migration history remain in place. Form validation,
server ownership checks, password hashing, CSRF protection and the protected
lead-to-deal conversion stay in the application. SQLite remains the local Windows
option. PostgreSQL/Docker remains the separate source configuration.

## Rebuilding

Use Windows x64, Python 3.12 x64, `requirements-lock.txt` and PyInstaller 6.22.3.
`build_workspace.ps1` checks the environment, collects local assets and invokes
PyInstaller with `--onefile --windowed` against `launch_crm.py`. Its output is
`dist/TechBridgeCRM.exe`. The script uses paths relative to the source directory.
It does not bundle an existing workspace database or account password.

See [developer notes](DEVELOPMENT.md) for setup and validation commands. The original
`build_windows.ps1` targets the earlier console/folder distribution through
`desktop.py` and remains for that older workflow.

## Verification boundaries

Run the automated suite and inspect the compiled application after rebuilding.
Record the source revision, environment, expected result, actual result and
evidence for each acceptance check. A completed source or local build check does
not establish that installation on another computer or disconnected-network use
has passed. The database and backup files have no application-level encryption,
and this local build uses loopback HTTP.
