"""Auto Shutdown installer: copies the app, creates shortcuts, registers uninstall.

Build with build_installer.bat (PyInstaller onefile, bundles AutoShutdown.exe).
Normal run: small tkinter wizard. `--silent` installs without UI.
"""

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import winreg

APP_NAME = "Auto Shutdown"
EXE_NAME = "AutoShutdown.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\AutoShutdown"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

try:
    from version import APP_VERSION
except ImportError:
    APP_VERSION = "2.2.0"


def resource_path(name):
    """Path to a file bundled inside the onefile installer (or repo for dev)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, name)
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.exists(os.path.join(base, name)):
        return os.path.join(base, name)
    return os.path.join(base, "dist", name)


def default_install_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "AutoShutdown")


def _known_folder(csidl):
    buf = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf)
    return buf.value


def desktop_dir():
    return _known_folder(0x0010)  # CSIDL_DESKTOPDIRECTORY


def start_menu_dir():
    return _known_folder(0x0002)  # CSIDL_PROGRAMS


def shortcut_paths(desktop=True, start_menu=True):
    paths = []
    if desktop:
        paths.append(os.path.join(desktop_dir(), f"{APP_NAME}.lnk"))
    if start_menu:
        paths.append(os.path.join(start_menu_dir(), f"{APP_NAME}.lnk"))
    return paths


def is_app_running():
    result = subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {EXE_NAME}"],
        capture_output=True,
        text=True,
        creationflags=CREATE_NO_WINDOW,
    )
    return EXE_NAME.lower() in (result.stdout or "").lower()


def create_shortcut(lnk_path, target, working_dir, icon):
    os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
    ps = (
        "$ws = New-Object -ComObject WScript.Shell\n"
        "$s = $ws.CreateShortcut($env:AD_LNK)\n"
        "$s.TargetPath = $env:AD_TARGET\n"
        "$s.WorkingDirectory = $env:AD_WORKDIR\n"
        "$s.IconLocation = $env:AD_ICON\n"
        "$s.Description = $env:AD_DESC\n"
        "$s.Save()\n"
    )
    env = dict(os.environ)
    env.update(
        AD_LNK=lnk_path,
        AD_TARGET=target,
        AD_WORKDIR=working_dir,
        AD_ICON=icon,
        AD_DESC=APP_NAME,
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        env=env,
        check=True,
        creationflags=CREATE_NO_WINDOW,
    )


def _write_uninstaller(install_dir, shortcuts):
    script = os.path.join(install_dir, "Uninstall.cmd")
    lines = ["@echo off", f'taskkill /f /im "{EXE_NAME}" >nul 2>&1']
    for lnk in shortcuts:
        lines.append(f'del /f /q "{lnk}" >nul 2>&1')
    lines.append(f'reg delete "HKCU\\{UNINSTALL_KEY}" /f >nul 2>&1')
    ps_dir = install_dir.replace("'", "''")
    ps = (
        "Start-Sleep -Milliseconds 1200; "
        f"Remove-Item -LiteralPath '{ps_dir}' -Recurse -Force -ErrorAction SilentlyContinue"
    )
    lines.append(
        'start "" /min powershell -NoProfile -WindowStyle Hidden -Command "'
        + ps
        + '"'
    )
    lines.append("exit /b 0")
    with open(script, "w", encoding="utf-8", newline="\r\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return script


def _register_uninstall(install_dir, exe_path, uninstall_cmd):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
        values = [
            ("DisplayName", APP_NAME),
            ("DisplayVersion", APP_VERSION),
            ("Publisher", "iamhieuxz"),
            ("InstallLocation", install_dir),
            ("DisplayIcon", exe_path + ",0"),
            ("UninstallString", f'"{uninstall_cmd}"'),
        ]
        for name, value in values:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
        size_kb = os.path.getsize(exe_path) // 1024
        winreg.SetValueEx(key, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)


def install(install_dir=None, desktop=True, start_menu=True, launch=False):
    install_dir = install_dir or default_install_dir()
    if is_app_running():
        raise RuntimeError(
            "Auto Shutdown đang chạy. Hãy thoát ứng dụng từ menu khay hệ thống "
            "rồi chạy lại bộ cài."
        )
    src_exe = resource_path(EXE_NAME)
    if not os.path.exists(src_exe):
        raise RuntimeError(f"Không tìm thấy {EXE_NAME} trong bộ cài.")
    os.makedirs(install_dir, exist_ok=True)

    dst_exe = os.path.join(install_dir, EXE_NAME)
    temp_exe = dst_exe + ".new"
    shutil.copy2(src_exe, temp_exe)
    os.replace(temp_exe, dst_exe)

    dst_icon = os.path.join(install_dir, "icon.ico")
    src_icon = resource_path("icon.ico")
    if os.path.exists(src_icon):
        shutil.copy2(src_icon, dst_icon)

    shortcuts = shortcut_paths(desktop, start_menu)
    for lnk in shortcuts:
        create_shortcut(lnk, dst_exe, install_dir, dst_exe + ",0")

    uninstall_cmd = _write_uninstaller(install_dir, shortcuts)
    _register_uninstall(install_dir, dst_exe, uninstall_cmd)

    if launch:
        subprocess.Popen([dst_exe], cwd=install_dir)
    return dst_exe, shortcuts


def uninstall(install_dir=None):
    install_dir = install_dir or default_install_dir()
    if is_app_running():
        subprocess.run(
            ["taskkill", "/f", "/im", EXE_NAME],
            capture_output=True,
            creationflags=CREATE_NO_WINDOW,
        )
    for lnk in shortcut_paths(True, True):
        try:
            os.remove(lnk)
        except OSError:
            pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass
    if os.path.isdir(install_dir):
        shutil.rmtree(install_dir, ignore_errors=True)


# -- GUI ---------------------------------------------------------------------
def run_gui():
    import tkinter as tk
    from tkinter import messagebox

    BG = "#1A1714"
    CARD = "#241E17"
    BORDER = "#3A3229"
    TEXT = "#FFF8F0"
    MUTED = "#B3A18C"
    ACCENT = "#F0A05A"
    ON_ACCENT = "#2B1606"

    root = tk.Tk()
    root.title(f"Cài đặt {APP_NAME} v{APP_VERSION}")
    root.configure(bg=BG)
    root.resizable(False, False)
    root.geometry("480x420")
    try:
        root.iconphoto(True, tk.PhotoImage(file=resource_path("icon64.png")))
    except Exception:
        pass

    head = tk.Frame(root, bg=BG)
    head.pack(fill="x", padx=24, pady=(22, 8))
    try:
        logo = tk.PhotoImage(file=resource_path("icon64.png"))
        tk.Label(head, image=logo, bg=BG).pack(side="left", padx=(0, 14))
        head.image = logo
    except Exception:
        pass
    titles = tk.Frame(head, bg=BG)
    titles.pack(side="left", fill="x")
    tk.Label(
        titles, text=APP_NAME, font=("Segoe UI", 20, "bold"), fg=TEXT, bg=BG
    ).pack(anchor="w")
    tk.Label(
        titles,
        text=f"Phiên bản {APP_VERSION}",
        font=("Segoe UI", 10),
        fg=MUTED,
        bg=BG,
    ).pack(anchor="w")

    card = tk.Frame(
        root, bg=CARD, highlightbackground=BORDER, highlightthickness=1
    )
    card.pack(fill="x", padx=24, pady=12)
    tk.Label(
        card,
        text="Bộ cài sẽ sao chép Auto Shutdown và tạo lối tắt tiện dụng.",
        font=("Segoe UI", 10),
        fg=TEXT,
        bg=CARD,
        wraplength=400,
        justify="left",
    ).pack(anchor="w", padx=16, pady=(14, 6))
    tk.Label(
        card,
        text="Thư mục cài đặt:\n" + default_install_dir(),
        font=("Segoe UI", 9),
        fg=MUTED,
        bg=CARD,
        wraplength=400,
        justify="left",
    ).pack(anchor="w", padx=16, pady=(0, 14))

    desktop_var = tk.BooleanVar(value=True)
    start_var = tk.BooleanVar(value=True)
    launch_var = tk.BooleanVar(value=True)
    for text, var in (
        ("Tạo lối tắt ra Desktop", desktop_var),
        ("Tạo lối tắt trong Start Menu", start_var),
        ("Mở Auto Shutdown sau khi cài đặt", launch_var),
    ):
        tk.Checkbutton(
            root,
            text=text,
            variable=var,
            font=("Segoe UI", 10),
            fg=TEXT,
            bg=BG,
            activebackground=BG,
            activeforeground=TEXT,
            selectcolor=CARD,
            highlightthickness=0,
            bd=0,
        ).pack(anchor="w", padx=28, pady=2)

    status = tk.Label(root, text="", font=("Segoe UI", 9), fg=MUTED, bg=BG)
    status.pack(fill="x", padx=24, pady=(10, 4))

    buttons = tk.Frame(root, bg=BG)
    buttons.pack(fill="x", padx=24, pady=(4, 20))

    def on_install():
        install_btn.config(state="disabled")
        status.config(text="Đang cài đặt...")
        root.update_idletasks()
        try:
            _, shortcuts = install(
                desktop=desktop_var.get(),
                start_menu=start_var.get(),
                launch=launch_var.get(),
            )
        except Exception as exc:  # noqa: BLE001 - show installer error to user
            messagebox.showerror("Không cài đặt được", str(exc), parent=root)
            status.config(text="Cài đặt chưa hoàn tất.")
            install_btn.config(state="normal")
            return
        where = "Desktop" if desktop_var.get() else "thư mục cài đặt"
        status.config(
            text=f"Đã cài đặt xong! Lối tắt đã được tạo trên {where}."
        )
        install_btn.config(text="Đóng", state="normal", command=root.destroy)
        cancel_btn.config(state="disabled")

    install_btn = tk.Button(
        buttons,
        text="Cài đặt",
        font=("Segoe UI", 11, "bold"),
        bg=ACCENT,
        fg=ON_ACCENT,
        activebackground="#FFB877",
        activeforeground=ON_ACCENT,
        relief="flat",
        cursor="hand2",
        padx=28,
        pady=9,
        command=on_install,
    )
    install_btn.pack(side="right")
    cancel_btn = tk.Button(
        buttons,
        text="Hủy",
        font=("Segoe UI", 11),
        bg=CARD,
        fg=TEXT,
        activebackground=BORDER,
        activeforeground=TEXT,
        relief="flat",
        cursor="hand2",
        padx=24,
        pady=9,
        command=root.destroy,
    )
    cancel_btn.pack(side="right", padx=(0, 10))

    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=f"{APP_NAME} installer")
    parser.add_argument("--silent", action="store_true", help="no UI")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--dir", dest="install_dir", default=None)
    parser.add_argument("--no-desktop", action="store_true")
    parser.add_argument("--no-startmenu", action="store_true")
    parser.add_argument("--launch", action="store_true")
    args = parser.parse_args()

    if args.uninstall:
        uninstall(args.install_dir)
        if not args.silent:
            print("Đã gỡ cài đặt Auto Shutdown.")
        return 0

    if args.silent:
        exe, shortcuts = install(
            args.install_dir,
            desktop=not args.no_desktop,
            start_menu=not args.no_startmenu,
            launch=args.launch,
        )
        print(f"Cài đặt xong: {exe}")
        for lnk in shortcuts:
            print(f"Lối tắt: {lnk}")
        return 0

    run_gui()
    return 0


if __name__ == "__main__":
    sys.exit(main())
