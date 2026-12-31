"""Clipper Army: find famous/viral/funny streamer moments (crowd + streamer signals), learn human edit
taste from top clippers, auto-cut Shorts & Reels, post daily."""
__version__ = "1.0.0"


def _no_child_windows() -> None:
    """A process without a console (pythonw: the scheduled factory task, the dashboard) makes Windows open a new
    window, with the keyboard focus, for every ffmpeg/ffprobe/python it starts. Give those children a hidden console
    instead; their own children inherit it. With a console nothing changes: children share it and can print to it."""
    import sys
    if sys.platform != "win32":
        return
    import ctypes
    import subprocess
    if ctypes.windll.kernel32.GetConsoleCP():  # 0 = no console attached
        return
    init = subprocess.Popen.__init__

    def hidden_init(self, *args, **kw):
        kw["creationflags"] = kw.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
        init(self, *args, **kw)
    subprocess.Popen.__init__ = hidden_init


_no_child_windows()
