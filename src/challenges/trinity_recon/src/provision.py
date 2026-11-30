import os
import re
import secrets
import subprocess
import tempfile
from pathlib import Path


def provision(handoff):
    try:
        existing = handoff.read_text(encoding="ascii")
    except FileNotFoundError:
        password = secrets.token_urlsafe(32)
    else:
        match = re.fullmatch(r"SSH_USER=trinity\nSSH_PASS=([A-Za-z0-9_-]{43})\n", existing)
        if not match:
            raise ValueError("Invalid instance handoff")
        password = match.group(1)

    # Set the account before publishing the matching handoff or starting SSH.
    subprocess.run(["/usr/sbin/chpasswd"], input=f"trinity:{password}\n",
                   text=True, check=True)
    if handoff.exists():
        return

    # The root-owned setgid archive directory gives this file its reader group.
    with tempfile.NamedTemporaryFile(dir=handoff.parent, delete=False, mode="w",
                                     encoding="ascii") as output:
        pending = Path(output.name)
        try:
            output.write(f"SSH_USER=trinity\nSSH_PASS={password}\n")
            output.flush()
            os.fchmod(output.fileno(), 0o440)
            pending.replace(handoff)
        finally:
            pending.unlink(missing_ok=True)


if __name__ == "__main__":
    provision(Path("/srv/trinity-archive/backup_creds.txt"))
