"""Read the Signature Gen simulation's verification stamp from a Whale URL."""
import argparse
from html.parser import HTMLParser
from urllib.parse import urlencode
from urllib.request import urlopen


class PreviewParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_preview = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre" and dict(attrs).get("id") == "signature-preview":
            self.in_preview = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.in_preview = False

    def handle_data(self, text):
        if self.in_preview:
            self.parts.append(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="HTTP(S) URL shown by Whale for this instance")
    args = parser.parse_args()
    if not args.url.startswith(("http://", "https://")):
        parser.error("expected an HTTP(S) instance URL")

    field = "{{ verification_stamp }}"
    data = urlencode({"signature_text": field}).encode()
    try:
        with urlopen(args.url, data=data, timeout=10) as response:
            html = response.read().decode("utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not read the preview: {error}\n")
    preview = PreviewParser()
    preview.feed(html)
    preview.close()
    stamp = "".join(preview.parts)
    if not stamp or stamp == field:
        parser.exit(1, "The instance did not return a verification stamp.\n")
    print(stamp)


if __name__ == "__main__":
    main()
