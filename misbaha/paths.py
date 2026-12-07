"""File locations, logging and crash diagnostics."""

import datetime
import faulthandler
import os
import sys
import threading
import traceback

from misbaha import APP_NAME

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_MAX_BYTES = 512 * 1024


def resource_dir():
    """Folder holding bundled resources (fonts). Works for PyInstaller builds too."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "misbaha")
    return PACKAGE_DIR


def app_dir():
    """Folder of the running program (exe folder when frozen, repository root otherwise)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(PACKAGE_DIR)


def other_users_profile(path):
    """True when `path` is inside a DIFFERENT Windows user's profile (C:\\Users\\<someone else>\\...).

    Misbaha must never keep files open or start programs from another account's profile:
    Windows then can't delete that account cleanly (bug fixed in 1.0.3)."""
    if sys.platform != "win32" or not path:
        return False
    me = os.path.normcase(os.path.abspath(os.environ.get("USERPROFILE", os.path.expanduser("~"))))
    users = os.path.dirname(me)                           # usually C:\Users
    p = os.path.normcase(os.path.abspath(path))
    if not p.startswith(users + os.sep):
        return False                                      # Program Files, D:\Tools, ... are shared: fine
    return not (p == me or p.startswith(me + os.sep))


def _pick_data_dir():
    # 1) explicit override (tests, power users)
    env = os.environ.get("MISBAHA_DATA_DIR")
    if env:
        return env
    # 2) portable mode: a "misbaha-data" folder next to the program
    portable = os.path.join(app_dir(), "misbaha-data")
    if os.path.isdir(portable):
        return portable
    # 3) per-user application data
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, APP_NAME)


DATA_DIR = _pick_data_dir()
os.makedirs(DATA_DIR, exist_ok=True)
STATE_FILE = os.path.join(DATA_DIR, "state.json")
LOG_FILE = os.path.join(DATA_DIR, "error.log")
CRASH_FILE = os.path.join(DATA_DIR, "crash.log")

_log_lock = threading.Lock()


def _rotate(path):
    try:
        if os.path.getsize(path) > LOG_MAX_BYTES:
            os.replace(path, path + ".1")
    except OSError:
        pass


def log(msg):
    """Append one line to error.log. Never raises."""
    try:
        with _log_lock:
            _rotate(LOG_FILE)
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write("[%s] %s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), msg))
    except Exception:
        pass


class _LogStream:
    """Replacement for stdout/stderr when there is no console (pythonw / --noconsole exe)."""

    def write(self, text):
        if text and text.strip():
            log(text.rstrip())
        return len(text or "")

    def flush(self):
        pass

    def isatty(self):
        return False


_crash_fh = None        # only kept open on non-Windows (faulthandler needs a live file)


def install_error_handlers():
    global _crash_fh
    if sys.stdout is None:
        sys.stdout = _LogStream()
    if sys.stderr is None:
        sys.stderr = _LogStream()

    def hook(etype, value, tb):
        log("".join(traceback.format_exception(etype, value, tb)).rstrip())
        try:
            sys.__excepthook__(etype, value, tb)
        except Exception:
            pass

    sys.excepthook = hook

    def thread_hook(args):
        log("thread %s: %s" % (getattr(args.thread, "name", "?"),
                               "".join(traceback.format_exception(args.exc_type, args.exc_value,
                                                                  args.exc_traceback)).rstrip()))

    threading.excepthook = thread_hook
    # crash.log receives thread stacks from the freeze detector. faulthandler.enable() is NOT used on
    # Windows: its exception handler also fires on harmless, handled first-chance exceptions inside Qt/COM
    # (e.g. 0x8001010D) and writes them as "Windows fatal exception" while the app keeps running.
    try:
        _rotate(CRASH_FILE)
        if sys.platform != "win32" or os.environ.get("MISBAHA_FAULTHANDLER"):
            _crash_fh = open(CRASH_FILE, "a", encoding="utf-8")
            faulthandler.enable(file=_crash_fh, all_threads=True)
    except Exception:
        _crash_fh = None


def dump_all_threads(reason):
    """Write the stack of every thread to crash.log (used by the freeze detector)."""
    try:
        with open(CRASH_FILE, "a", encoding="utf-8") as f:      # opened only for the dump, then closed
            f.write("\n[%s] %s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), reason))
            f.flush()
            faulthandler.dump_traceback(file=f, all_threads=True)
    except Exception:
        pass
