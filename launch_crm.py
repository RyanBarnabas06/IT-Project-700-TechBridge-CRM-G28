"""Windowed Windows entry point for the local TechBridge CRM workspace."""
import argparse
import io
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import webbrowser


def default_data_folder():
    return Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'TechBridgeCRMGroup28'


class Workspace:
    def __init__(self, folder, port=8002):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.database = self.folder / 'crm.sqlite3'
        self.port = port
        self.server = None
        self.thread = None
        self.url = None
        self.configured = False
        self.lock = open(self.folder / 'app.lock', 'a+b')
        self.lock.seek(0)
        self.lock.write(b'0')
        self.lock.flush()
        self.lock.seek(0)
        import msvcrt
        try:
            msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            self.lock.close()
            raise RuntimeError('TechBridge CRM is already using this workspace. Open its existing window.') from exc

    def configure(self):
        settings_file = self.folder / 'local-settings.json'
        if not settings_file.exists():
            settings_file.write_text(json.dumps({'secret_key': secrets.token_urlsafe(50)}), encoding='utf-8')
        secret = json.loads(settings_file.read_text(encoding='utf-8'))['secret_key']
        os.environ.update(DJANGO_SETTINGS_MODULE='config.settings', USE_SQLITE='1',
                          SQLITE_PATH=str(self.database), SECRET_KEY=secret, DEBUG='0')
        import django
        django.setup()
        self.configured = True
        from django.core.management import call_command
        from django.db import connections
        from desktop import backup_database
        if self.database.exists():
            backup_database(self.database, self.folder / 'backups')
        output = io.StringIO()
        try:
            call_command('check_data', stdout=output, stderr=output)
            call_command('migrate', interactive=False, verbosity=0, stdout=output, stderr=output)
        finally:
            connections.close_all()

    def has_accounts(self):
        from crm.models import User
        return User.objects.exists()

    def initialise(self, password):
        from django.contrib.auth.password_validation import validate_password
        from django.core.management import call_command
        from django.db import connections, transaction
        from desktop import backup_database
        import regional_data
        validate_password(password)
        output = io.StringIO()
        os.environ['DEMO_PASSWORD'] = password
        try:
            with transaction.atomic():
                call_command('seed_demo', stdout=output, stderr=output)
                regional_data.populate()
                result = regional_data.summary()
        finally:
            os.environ.pop('DEMO_PASSWORD', None)
        (self.folder / 'record-summary.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        (self.folder / 'workspace.json').write_text(json.dumps({'dataset': 'Fictional Durban and Umhlanga records', 'version': 2}), encoding='utf-8')
        connections.close_all()
        pointer = self.folder / 'baseline-backup.txt'
        if not pointer.exists():
            backup = backup_database(self.database, self.folder / 'backups')
            pointer.write_text(backup.relative_to(self.folder).as_posix(), encoding='utf-8')
        return result

    def start(self):
        if self.server:
            return self.url
        from django.core.wsgi import get_wsgi_application
        from waitress import create_server
        try:
            server = create_server(get_wsgi_application(), host='127.0.0.1', port=self.port, threads=4)
        except OSError as exc:
            if getattr(exc, 'winerror', None) != 10048:
                raise
            server = create_server(get_wsgi_application(), host='127.0.0.1', port=0, threads=4)
        self.server = server
        self.url = 'http://127.0.0.1:' + str(server.effective_port)
        self.thread = threading.Thread(target=server.run, name='TechBridgeHTTP', daemon=True)
        self.thread.start()
        return self.url

    def stop(self):
        if self.server:
            from waitress import wasyncore
            self.server.task_dispatcher.shutdown(timeout=5)
            wasyncore.close_all(self.server._map)
            if self.thread:
                self.thread.join(timeout=3)
            self.server = None
            self.thread = None
        if self.configured:
            from django.db import connections
            connections.close_all()

    def backup(self):
        from desktop import backup_database
        self.stop()
        try:
            return backup_database(self.database, self.folder / 'backups')
        finally:
            self.start()

    def restore(self, path):
        from desktop import restore_database
        self.stop()
        previous = None
        try:
            previous = restore_database(path, self.database)
            self.configure()
        except Exception as exc:
            if previous:
                try:
                    restore_database(previous, self.database)
                    self.configure()
                except Exception as recovery_error:
                    raise RuntimeError('Recovery needs attention. The server is stopped. Previous records are saved in '
                                       + str(previous) + '. ' + str(recovery_error)) from exc
            self.start()
            raise RuntimeError('The selected backup could not be applied. Previous records are active. ' + str(exc)) from exc
        self.start()
        return previous

    def close(self):
        try:
            self.stop()
        finally:
            if not self.lock.closed:
                self.lock.close()


class ControlWindow:
    def __init__(self, root, folder, port):
        import tkinter as tk
        from tkinter import ttk
        self.tk = tk
        self.ttk = ttk
        self.root = root
        self.folder = folder
        self.port = port
        self.workspace = None
        root.title('TechBridge CRM')
        root.geometry('600x530')
        root.minsize(560, 500)
        root.configure(bg='#10243D')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#FFFFFF')
        style.configure('TLabel', background='#FFFFFF', foreground='#163047', font=('Segoe UI', 11))
        style.configure('TButton', font=('Segoe UI', 11), padding=(15, 10))
        style.configure('Accent.TButton', background='#087E8B', foreground='#FFFFFF')
        style.map('Accent.TButton', background=[('active', '#066B75')])
        tk.Label(root, text='TechBridge CRM', bg='#10243D', fg='white',
                 font=('Segoe UI', 25, 'bold'), anchor='w').pack(fill='x', padx=28, pady=(24, 4))
        tk.Label(root, text='Customer records and sales follow-up', bg='#10243D', fg='#AFC9DC',
                 font=('Segoe UI', 11), anchor='w').pack(fill='x', padx=28, pady=(0, 22))
        self.body = ttk.Frame(root, padding=24)
        self.body.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        self.status = tk.StringVar(value='Opening your workspace...')
        ttk.Label(self.body, textvariable=self.status, wraplength=480).pack(anchor='w')
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(100, self.prepare)

    def prepare(self):
        from tkinter import messagebox
        try:
            self.workspace = Workspace(self.folder, self.port)
            self.workspace.configure()
            if self.workspace.has_accounts():
                self.show_controls()
            else:
                self.show_setup()
        except Exception as exc:
            messagebox.showerror('TechBridge CRM could not open', str(exc), parent=self.root)
            self.close()

    def clear_body(self):
        for child in self.body.winfo_children():
            child.destroy()

    def show_setup(self):
        self.clear_body()
        ttk = self.ttk
        ttk.Label(self.body, text='Create your local workspace', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
        ttk.Label(self.body, text='Choose a password of at least ten characters for the initial accounts.\nUsernames are admin, manager, rep and rep_north.',
                  wraplength=480).pack(anchor='w', pady=(8, 14))
        ttk.Label(self.body, text='Password').pack(anchor='w')
        self.password = ttk.Entry(self.body, show='•', font=('Segoe UI', 12))
        self.password.pack(fill='x', pady=(3, 9))
        ttk.Label(self.body, text='Confirm password').pack(anchor='w')
        self.confirm = ttk.Entry(self.body, show='•', font=('Segoe UI', 12))
        self.confirm.pack(fill='x', pady=(3, 14))
        self.setup_button = ttk.Button(self.body, text='Create workspace', style='Accent.TButton', command=self.create)
        self.setup_button.pack(anchor='w')
        self.confirm.bind('<Return>', lambda event: self.create())
        self.password.focus_set()

    def create(self):
        from tkinter import messagebox
        if self.password.get() != self.confirm.get():
            messagebox.showerror('Check password', 'The two passwords must match.', parent=self.root)
            return
        self.setup_button.configure(state='disabled')
        self.root.update_idletasks()
        try:
            self.workspace.initialise(self.password.get())
            self.show_controls()
        except Exception as exc:
            self.setup_button.configure(state='normal')
            messagebox.showerror('Workspace setup', str(exc), parent=self.root)

    def show_controls(self):
        from tkinter import messagebox
        try:
            url = self.workspace.start()
        except Exception as exc:
            messagebox.showerror('Local server could not start', str(exc), parent=self.root)
            self.close()
            return
        self.clear_body()
        ttk = self.ttk
        ttk.Label(self.body, text='Your workspace is running', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
        self.address = self.tk.StringVar(value=url)
        ttk.Label(self.body, textvariable=self.address).pack(anchor='w', pady=(8, 14))
        ttk.Button(self.body, text='Open CRM', style='Accent.TButton', command=self.open_browser).pack(fill='x')
        buttons = ttk.Frame(self.body)
        buttons.pack(fill='x', pady=12)
        ttk.Button(buttons, text='Back up records', command=self.backup).pack(side='left', expand=True, fill='x', padx=(0, 6))
        ttk.Button(buttons, text='Restore backup', command=self.restore).pack(side='left', expand=True, fill='x', padx=(6, 0))
        ttk.Label(self.body, text='Keep this window open while using the CRM. Closing it stops the local server.',
                  wraplength=480).pack(anchor='w', pady=(2, 10))
        self.status = self.tk.StringVar(value='Records are saved in ' + str(self.workspace.folder))
        ttk.Label(self.body, textvariable=self.status, wraplength=480, font=('Segoe UI', 9)).pack(anchor='w')
        self.open_browser()

    def open_browser(self):
        webbrowser.open(self.workspace.url + '/login/')

    def backup(self):
        from tkinter import messagebox
        try:
            path = self.workspace.backup()
            self.address.set(self.workspace.url)
            self.status.set('Backup saved to ' + str(path))
            messagebox.showinfo('Backup saved', str(path), parent=self.root)
        except Exception as exc:
            messagebox.showerror('Backup could not finish', str(exc), parent=self.root)

    def restore(self):
        from tkinter import filedialog, messagebox, simpledialog
        path = filedialog.askopenfilename(parent=self.root, title='Choose a TechBridge backup',
                                         initialdir=self.workspace.folder / 'backups',
                                         filetypes=[('SQLite backups', '*.sqlite3'), ('All files', '*.*')])
        if not path:
            return
        confirmation = simpledialog.askstring('Replace current records?',
                                             'Type RESTORE to apply this backup. The current database will be backed up first.',
                                             parent=self.root)
        if confirmation != 'RESTORE':
            return
        try:
            self.workspace.restore(path)
            self.address.set(self.workspace.url)
            self.status.set('Backup restored. Open the CRM and verify the recovered records.')
            self.open_browser()
        except Exception as exc:
            messagebox.showerror('Restore could not finish', str(exc), parent=self.root)

    def close(self):
        try:
            if self.workspace:
                self.workspace.close()
        finally:
            self.root.destroy()


def main():
    if sys.stdout is None:
        sys.stdout = io.StringIO()
    if sys.stderr is None:
        sys.stderr = io.StringIO()
    parser = argparse.ArgumentParser(description='TechBridge CRM Windows workspace')
    parser.add_argument('--data-dir', type=Path, default=default_data_folder())
    parser.add_argument('--port', type=int, default=8002)
    parser.add_argument('--verify-init', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--init-only', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--no-browser', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.verify_init or args.init_only or args.no_browser:
        password = os.environ.get('TECHBRIDGE_SETUP_PASSWORD')
        workspace = Workspace(args.data_dir, args.port)
        try:
            workspace.configure()
            if args.verify_init or args.init_only or not workspace.has_accounts():
                if not password:
                    raise RuntimeError('A private verification password is required for the verification setup.')
                result = workspace.initialise(password)
                (args.data_dir / 'verification-result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            if args.no_browser and not (args.verify_init or args.init_only):
                url = workspace.start()
                (args.data_dir / 'server-status.json').write_text(json.dumps({'url': url, 'pid': os.getpid()}), encoding='utf-8')
                threading.Event().wait()
        finally:
            workspace.close()
        return
    import tkinter as tk
    root = tk.Tk()
    ControlWindow(root, args.data_dir, args.port)
    root.mainloop()


if __name__ == '__main__':
    main()
