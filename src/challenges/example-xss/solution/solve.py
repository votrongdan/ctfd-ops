"""Submit the documented review to an instance using its regular form."""
import argparse
from html.parser import HTMLParser
from urllib.parse import urlencode
from urllib.request import urlopen


class ReviewResult(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading = False
        self.value = []

    def handle_starttag(self, tag, attrs):
        if tag == "code":
            self.reading = dict(attrs).get("id") == "instance-flag"

    def handle_endtag(self, tag):
        if tag == "code":
            self.reading = False

    def handle_data(self, data):
        if self.reading:
            self.value.append(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://localhost:8080")
    args = parser.parse_args()
    form = urlencode({"line": "3", "fix": "text-content"}).encode()
    with urlopen(args.url.rstrip("/") + "/support", data=form, timeout=10) as response:
        result = ReviewResult()
        result.feed(response.read().decode("utf-8"))
    if not result.value:
        raise SystemExit("The review did not return an instance flag.")
    print("".join(result.value))
