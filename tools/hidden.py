"""pythonw tools\\hidden.py <program or .bat> [args]: run it with no window (scheduled tasks that need a .bat)."""
import subprocess
import sys

sys.exit(subprocess.call(sys.argv[1:], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
