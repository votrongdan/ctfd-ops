"""Play the upload simulation on an instance launched through CTFd Whale."""
import argparse
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance_url", help="HTTP(S) address shown by CTFd after launch")
    base = parser.parse_args().instance_url.rstrip("/")
    if not base.startswith(("http://", "https://")):
        parser.error("Expected an HTTP(S) instance URL")

    boundary = "ctfd-upload-document"
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="resume"; filename="layout.txt"\r\n'
        "Content-Type: text/plain\r\n\r\n"
        f"APPROVED\n\r\n--{boundary}--\r\n"
    ).encode("ascii")
    submission = Request(base + "/", data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
    try:
        with urlopen(submission, timeout=15) as response:
            response.read()
        with urlopen(base + "/preview", timeout=15) as response:
            status, _, flag = response.read().decode().partition("\n")
    except (URLError, TimeoutError, ValueError) as error:
        sys.exit(f"Instance request failed: {error}")
    if status != "Approved" or not flag.strip():
        sys.exit("The instance did not approve the layout.")
    print(flag.strip())


if __name__ == "__main__":
    main()
