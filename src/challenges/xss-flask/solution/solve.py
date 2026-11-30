"""Submit a completed greeting review to the player's own instance."""
import argparse
from html.parser import HTMLParser
from urllib.parse import urlencode
from urllib.request import urlopen


class FlagParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading_flag = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "code" and dict(attrs).get("id") == "instance-flag":
            self.reading_flag = True

    def handle_data(self, data):
        if self.reading_flag:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "code":
            self.reading_flag = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="HTTP(S) base URL of your Whale instance")
    args = parser.parse_args()
    if not args.url.startswith(("http://", "https://")):
        parser.error("expected an HTTP(S) instance URL")
    fields = {"source": "query-name", "rendering": "autoescape"}
    try:
        with urlopen(args.url.rstrip("/") + "/report", data=urlencode(fields).encode(), timeout=10) as response:
            page = response.read().decode("utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not submit the review: {error}\n")
    result = FlagParser()
    result.feed(page)
    result.close()
    if not result.parts:
        parser.exit(1, "The review did not return an instance flag.\n")
    print("".join(result.parts))


if __name__ == "__main__":
    main()
