"""Windows: удержание экрана (Power Request + SetThreadExecutionState), нативный трей, один экземпляр через mutex."""
from __future__ import annotations

import ctypes
import queue
import subprocess
import threading
import tkinter as tk
from ctypes import wintypes

from .. import APP_NAME
from ..i18n import t
from ..paths import resource_path
from .base import set_photo_icon

PLATFORM = "win"
IS_WINDOWS = True
IS_MACOS = False
IS_LINUX = False
TRAY_NATIVE = True
CLOSE_HIDES = True
OS_LABEL = "Windows"

# ---------------------------------------------------------------- Win32
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
HANDLE = wintypes.HANDLE
HWND = wintypes.HWND
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

WM_CLOSE, WM_DESTROY, WM_NULL = 0x0010, 0x0002, 0x0000
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
WM_APP = 0x8000
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 0x1, 0x2, 0x4
IMAGE_ICON, LR_LOADFROMFILE = 1, 0x10
MF_STRING, MF_GRAYED, MF_SEPARATOR = 0x0, 0x1, 0x800
TPM_RETURNCMD, TPM_RIGHTBUTTON, TPM_NONOTIFY = 0x100, 0x2, 0x80
SM_CXSMICON, SM_CYSMICON = 49, 50
SM_CXICON, SM_CYICON = 11, 12
WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
APP_USER_MODEL_ID = "TakeCoffee.Desktop"
CMD_OPEN, CMD_STOP, CMD_QUIT = 1001, 1002, 1003
ERROR_ALREADY_EXISTS = 183
TH32CS_SNAPPROCESS = 0x2
CREATE_NO_WINDOW = 0x08000000
ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x1, 0x2
POWER_REQUEST_DISPLAY, POWER_REQUEST_SYSTEM = 0, 1
SHOW_MSG_NAME = "TakeCoffeeShowWindow"


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT), ("style", wintypes.UINT), ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", HANDLE),
        ("hIcon", HANDLE), ("hCursor", HANDLE), ("hbrBackground", HANDLE),
        ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", HANDLE),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("hWnd", HWND), ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT), ("hIcon", HANDLE), ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", HANDLE),
    ]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class REASON_CONTEXT(ctypes.Structure):
    _fields_ = [("Version", wintypes.DWORD), ("Flags", wintypes.DWORD), ("SimpleReasonString", wintypes.LPWSTR)]


user32.DefWindowProcW.argtypes = [HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   HWND, HANDLE, HANDLE, ctypes.c_void_p]
user32.CreateWindowExW.restype = HWND
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.RegisterClassExW.restype = wintypes.ATOM
user32.LoadImageW.argtypes = [HANDLE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.LoadImageW.restype = HANDLE
user32.CreatePopupMenu.restype = HANDLE
user32.AppendMenuW.argtypes = [HANDLE, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.AppendMenuW.restype = wintypes.BOOL
user32.SetMenuDefaultItem.argtypes = [HANDLE, wintypes.UINT, wintypes.UINT]
user32.TrackPopupMenu.argtypes = [HANDLE, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, HWND, ctypes.c_void_p]
user32.TrackPopupMenu.restype = ctypes.c_int
user32.DestroyMenu.argtypes = [HANDLE]
user32.SetForegroundWindow.argtypes = [HWND]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.PostMessageW.argtypes = [HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.restype = LRESULT
user32.DestroyWindow.argtypes = [HWND]
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
user32.RegisterWindowMessageW.restype = wintypes.UINT
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = HWND
user32.GetParent.argtypes = [HWND]
user32.GetParent.restype = HWND
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.MessageBoxW.argtypes = [HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
user32.MessageBoxW.restype = ctypes.c_int
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wintypes.BOOL
shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [wintypes.LPCWSTR]
shell32.SetCurrentProcessExplicitAppUserModelID.restype = ctypes.c_long
user32.SendMessageW.argtypes = [HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = LRESULT
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = HANDLE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = HANDLE
kernel32.CloseHandle.argtypes = [HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.SetThreadExecutionState.argtypes = [wintypes.DWORD]
kernel32.SetThreadExecutionState.restype = wintypes.DWORD
kernel32.PowerCreateRequest.argtypes = [ctypes.POINTER(REASON_CONTEXT)]
kernel32.PowerCreateRequest.restype = HANDLE
kernel32.PowerSetRequest.argtypes = [HANDLE, ctypes.c_int]
kernel32.PowerSetRequest.restype = wintypes.BOOL
kernel32.PowerClearRequest.argtypes = [HANDLE, ctypes.c_int]
kernel32.PowerClearRequest.restype = wintypes.BOOL
kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = HANDLE
kernel32.Process32FirstW.argtypes = [HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL
kernel32.Process32NextW.argtypes = [HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL


# ---------------------------------------------------------------- удержание экрана
class KeepAwake:
    """Держит экран и систему включёнными: Power Request + SetThreadExecutionState."""

    backend = "win32-power-request"

    def __init__(self):
        self.enabled = False
        self.active = False
        self.reason = ""
        self._handle = None
        try:
            ctx = REASON_CONTEXT(0, 1, "Take Coffee keeps the screen awake")
            handle = kernel32.PowerCreateRequest(ctypes.byref(ctx))
            if handle:
                self._handle = handle
        except Exception:
            self._handle = None

    def enable(self):
        if self.enabled:
            return
        self.enabled = True
        self.active = True
        if self._handle:
            kernel32.PowerSetRequest(self._handle, POWER_REQUEST_DISPLAY)
            kernel32.PowerSetRequest(self._handle, POWER_REQUEST_SYSTEM)
        kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)

    def refresh(self):
        if self.enabled:
            kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)

    def disable(self):
        if not self.enabled:
            return
        self.enabled = False
        self.active = False
        if self._handle:
            kernel32.PowerClearRequest(self._handle, POWER_REQUEST_DISPLAY)
            kernel32.PowerClearRequest(self._handle, POWER_REQUEST_SYSTEM)
        kernel32.SetThreadExecutionState(ES_CONTINUOUS)

    def close(self):
        self.disable()
        if self._handle:
            kernel32.CloseHandle(self._handle)
            self._handle = None


# ---------------------------------------------------------------- трей
class TrayIcon(threading.Thread):
    """Значок в системном трее (Shell_NotifyIcon) со своим окном сообщений."""

    CLASS_NAME = "TakeCoffeeTrayWnd"
    WM_TRAY = WM_APP + 1
    WM_TRAY_UPDATE = WM_APP + 2

    def __init__(self, icons: dict, commands: queue.Queue):
        super().__init__(daemon=True, name="TakeCoffeeTray")
        self.icons = icons
        self.commands = commands
        self.ready = threading.Event()
        self.hwnd = None
        self._proc_ref = None
        self._hicons = {}
        self._lock = threading.Lock()
        self._active = False
        self._tip = APP_NAME
        self._show_msg = 0
        self._taskbar_msg = 0
        self._nid = None
        self._stopping = False

    def set_state(self, active: bool, tip: str):
        with self._lock:
            self._active = active
            self._tip = tip
        hwnd = self.hwnd
        if hwnd and not self._stopping:
            user32.PostMessageW(hwnd, self.WM_TRAY_UPDATE, 0, 0)

    def stop(self):
        self._stopping = True
        hwnd = self.hwnd
        if hwnd:
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        if self.is_alive():
            self.join(timeout=2.0)

    def run(self):
        try:
            hinst = kernel32.GetModuleHandleW(None)
            self._proc_ref = WNDPROC(self._wndproc)
            wc = WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
            wc.lpfnWndProc = self._proc_ref
            wc.hInstance = hinst
            wc.lpszClassName = self.CLASS_NAME
            user32.RegisterClassExW(ctypes.byref(wc))
            self._show_msg = user32.RegisterWindowMessageW(SHOW_MSG_NAME)
            self._taskbar_msg = user32.RegisterWindowMessageW("TaskbarCreated")
            hwnd = user32.CreateWindowExW(0, self.CLASS_NAME, APP_NAME, 0, 0, 0, 0, 0, None, None, hinst, None)
            if not hwnd:
                return
            self.hwnd = hwnd
            cx, cy = user32.GetSystemMetrics(SM_CXSMICON), user32.GetSystemMetrics(SM_CYSMICON)
            for key, path in self.icons.items():
                handle = user32.LoadImageW(None, path, IMAGE_ICON, cx, cy, LR_LOADFROMFILE)
                if handle:
                    self._hicons[key] = handle
            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
            nid.hWnd = hwnd
            nid.uID = 1
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
            nid.uCallbackMessage = self.WM_TRAY
            self._nid = nid
            self._apply(hwnd, add=True)
        except Exception:
            pass
        finally:
            self.ready.set()
        if not self.hwnd:
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _icon_for(self, active: bool):
        return self._hicons.get("active" if active else "idle") or next(iter(self._hicons.values()), 0)

    def _apply(self, hwnd, add: bool = False):
        nid = self._nid
        if nid is None:
            return
        with self._lock:
            active, tip = self._active, self._tip
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = self.WM_TRAY
        nid.hIcon = self._icon_for(active)
        nid.szTip = tip[:127]
        shell32.Shell_NotifyIconW(NIM_ADD if add else NIM_MODIFY, ctypes.byref(nid))

    def _popup(self, hwnd):
        menu = user32.CreatePopupMenu()
        if not menu:
            return
        with self._lock:
            active = self._active
        user32.AppendMenuW(menu, MF_STRING, CMD_OPEN, t("tray.menu.open"))
        user32.AppendMenuW(menu, MF_STRING | (0 if active else MF_GRAYED), CMD_STOP, t("tray.menu.stop"))
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING, CMD_QUIT, t("tray.menu.quit"))
        user32.SetMenuDefaultItem(menu, CMD_OPEN, 0)
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        cmd = user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY, pt.x, pt.y, 0, hwnd, None)
        user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(menu)
        if cmd == CMD_OPEN:
            self.commands.put("show")
        elif cmd == CMD_STOP:
            self.commands.put("stop")
        elif cmd == CMD_QUIT:
            self.commands.put("quit")

    def _wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == self.WM_TRAY:
                if lparam in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                    self.commands.put("show")
                elif lparam == WM_RBUTTONUP:
                    self._popup(hwnd)
                return 0
            if msg == self.WM_TRAY_UPDATE:
                self._apply(hwnd)
                return 0
            if msg == self._show_msg:
                self.commands.put("show")
                return 0
            if msg == self._taskbar_msg:
                self._apply(hwnd, add=True)
                return 0
            if msg == WM_CLOSE:
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                if self._nid is not None:
                    shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
                user32.PostQuitMessage(0)
                return 0
        except Exception:
            pass
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def create_tray(commands: queue.Queue):
    """Нативный трей есть только в Windows; на других ОС вернётся None."""
    icons = {"active": resource_path("assets/coffee.ico"), "idle": resource_path("assets/coffee_idle.ico")}
    return TrayIcon(icons, commands)


# ---------------------------------------------------------------- процессы
def process_names() -> list[str]:
    names: list[str] = []
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return names
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            names.append(entry.szExeFile)
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return names


def normalize_process_name(name: str) -> str:
    return name if "." in name else name + ".exe"


# ---------------------------------------------------------------- команды и звук
def spawn_command(cmdline: str) -> subprocess.Popen:
    return subprocess.Popen(
        cmdline, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )


def kill_command(proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass


def play_sound(root) -> None:
    try:
        import winsound
        winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except Exception:
        try:
            root.bell()
        except Exception:
            pass


# ---------------------------------------------------------------- окно
def setup_dpi() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    # Своя личность приложения для панели задач: иначе при запуске из исходников
    # (python.exe / pythonw.exe) Windows может показывать значок Python.
    try:
        shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def apply_window_style(root, retries: int = 0) -> None:
    """Тёмный заголовок окна (Win10 2004+) и его цвет в тон интерфейсу (Win11)."""

    def retry():
        if retries > 0:
            try:
                root.after(150, lambda: apply_window_style(root, retries - 1))
            except tk.TclError:
                pass

    try:
        root.update_idletasks()
        hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()
        dwmapi = ctypes.WinDLL("dwmapi")
        dwmapi.DwmSetWindowAttribute.argtypes = [HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
        flag = ctypes.c_int(1)
        hr = dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(flag), ctypes.sizeof(flag))
        if hr != 0:
            retry()  # окно ещё не готово — попробуем чуть позже
            return
        caption = ctypes.c_uint(0x000A0C0F)  # COLORREF фона #0F0C0A
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption), ctypes.sizeof(caption))
        caption_text = ctypes.c_uint(0x00E6EEF6)  # COLORREF текста #F6EEE6
        dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(caption_text), ctypes.sizeof(caption_text))
    except Exception:
        retry()


def _apply_hicons(root, retries: int = 0) -> None:
    """Ставит большие и малые иконки Take Coffee на настоящее окно (taskbar, Alt+Tab)."""
    ico = resource_path("assets/coffee.ico")

    def retry():
        if retries > 0:
            try:
                root.after(150, lambda: _apply_hicons(root, retries - 1))
            except tk.TclError:
                pass

    try:
        root.update_idletasks()
        hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()
        big = getattr(root, "_tc_hicon_big", None)
        small = getattr(root, "_tc_hicon_small", None)
        if not big:
            big = user32.LoadImageW(None, ico, IMAGE_ICON, user32.GetSystemMetrics(SM_CXICON),
                                    user32.GetSystemMetrics(SM_CYICON), LR_LOADFROMFILE)
            if big:
                root._tc_hicon_big = big
        if not small:
            small = user32.LoadImageW(None, ico, IMAGE_ICON, user32.GetSystemMetrics(SM_CXSMICON),
                                      user32.GetSystemMetrics(SM_CYSMICON), LR_LOADFROMFILE)
            if small:
                root._tc_hicon_small = small
        if big:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
        if small:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)
        if not big or not small:
            retry()
    except Exception:
        retry()


def after_root_ready(root, on_show, on_quit=None) -> None:
    root.after(80, lambda: apply_window_style(root, 12))
    root.after(40, lambda: _apply_hicons(root, 12))


def set_window_icon(root) -> None:
    set_photo_icon(root)
    try:
        root.iconbitmap(resource_path("assets/coffee.ico"))
    except Exception:
        pass
    _apply_hicons(root)


# ---------------------------------------------------------------- один экземпляр
class SingleInstance:
    """Mutex на процесс; второй экземпляр будит окно первого через FindWindow + PostMessage."""

    def __init__(self):
        self._mutex = None

    def acquire(self) -> bool:
        handle = kernel32.CreateMutexW(None, False, "Local\\TakeCoffeeSingleInstance")
        if not handle:
            return True
        self._mutex = handle
        return ctypes.get_last_error() != ERROR_ALREADY_EXISTS

    def notify_existing(self) -> None:
        hwnd = user32.FindWindowW(TrayIcon.CLASS_NAME, None)
        if hwnd:
            user32.PostMessageW(hwnd, user32.RegisterWindowMessageW(SHOW_MSG_NAME), 0, 0)
        else:
            user32.MessageBoxW(None, t("msg.already_running", app=APP_NAME), APP_NAME, 0x40)

    def poll(self, on_show) -> None:
        pass  # показ окна уже приходит через очередь команд трея

    def close(self) -> None:
        if self._mutex:
            kernel32.CloseHandle(self._mutex)
            self._mutex = None
