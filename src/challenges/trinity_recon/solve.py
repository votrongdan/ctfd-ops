"""Check the three endpoints displayed for a Trinity Recon instance."""

import argparse
import socket
from http.client import HTTPException
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen


def http_url(value):
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise argparse.ArgumentTypeError("Copy the full HTTP(S) link from Whale.")
    return value


def check_clue(url):
    with urlopen(url, timeout=5) as response:
        if response.status != 200 or b"<title>Trinity Recon</title>" not in response.read(16384):
            raise ValueError("Expected the Trinity Recon clue page.")


def check_archive(url):
    asset = urljoin(url.rstrip("/") + "/", "backup_creds.txt")
    with urlopen(Request(asset, method="HEAD"), timeout=5) as response:
        if (response.status != 200 or
                response.info().get_filename() != "backup_creds.txt" or
                int(response.headers.get("Content-Length", 0)) <= 0):
            raise ValueError("Expected the archive download headers.")


def check_ssh(host, port):
    with socket.create_connection((host, port), timeout=5) as sock:
        with sock.makefile("rb") as stream:
            if not stream.readline(256).startswith(b"SSH-2.0-"):
                raise ValueError("Expected an SSH identification banner.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web-url", required=True, type=http_url, help="Whale link labelled (8080)")
    parser.add_argument("--archive-url", required=True, type=http_url, help="Whale link labelled (8081)")
    parser.add_argument("--ssh-host", required=True)
    parser.add_argument("--ssh-port", type=int, required=True)
    args = parser.parse_args()
    if not 1 <= args.ssh_port <= 65535:
        parser.error("--ssh-port must be between 1 and 65535")

    checks = (
        ("Clue page", check_clue, (args.web_url,)),
        ("Archive download headers", check_archive, (args.archive_url,)),
        ("SSH banner", check_ssh, (args.ssh_host, args.ssh_port)),
    )
    success = True
    for label, check, target in checks:
        try:
            check(*target)
        except (OSError, ValueError, HTTPException) as exc:
            print(f"{label}: failed ({exc})")
            success = False
        else:
            print(f"{label}: OK")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
