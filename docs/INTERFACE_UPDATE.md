# Presentation interface update

17 November 2026

We tidied the screens before the group presentation. The menu highlights the
current page and includes Dashboard. Search has Search and Clear controls.
Forms have clearer labels, required markers and errors beside the relevant field.
The dashboard keeps its four totals together and has a Log activity shortcut.
Tables have consistent spacing and scroll within their frame on small screens.

The changes are in Django templates and one local CSS file. The Python logic,
database tables, access rules and calculations match the Phase 5 implementation.
The stylesheet and Bootstrap assets are included locally for offline use.

The SQLite suite passed all 50 tests after this update. The compiled Windows
application passed login, filtered CSV and validation checks. Browser checks
covered desktop layout at 1366 by 768, mobile navigation, Search/Clear and local
stylesheet delivery. Independent installation on another clean PC remains a
separate check. The original submitted Phase 5 report stays as submitted.
