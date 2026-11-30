import os
import re

from flask import Flask, render_template, request


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024

# The game expands named mail-merge fields once. Its output is ordinary text.
FIELD = re.compile(r"{{[ \t]*([a-z][a-z0-9_]*)[ \t]*}}")
STAMP_FIELD = "verification_stamp"


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")

    signature = request.form.get("signature_text", "")
    fields = {"display_name": "Guest", "department": "Helpdesk"}
    stamp = os.environ.get("FLAG")
    if stamp:
        fields[STAMP_FIELD] = stamp
    elif any(match[1] == STAMP_FIELD for match in FIELD.finditer(signature)):
        return render_template("index.html", signature=signature,
                               error="The instance verification stamp is unavailable."), 503

    preview = FIELD.sub(lambda match: fields.get(match[1], match[0]), signature)
    return render_template("index.html", signature=signature, preview=preview)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
