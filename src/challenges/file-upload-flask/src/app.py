import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, Response, render_template, request


app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = Path(app.root_path, "uploads")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
APPROVED = b"APPROVED"


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")

    document = request.files.get("file")
    if document is None or not document.filename:
        return render_template("index.html", msg="Please choose a file."), 400

    name = document.filename
    if len(name.encode("utf-8")) > 255 or not re.fullmatch(r"\w[\w .-]{0,119}", name):
        return render_template("index.html", msg="Use a plain filename of up to 120 characters."), 400

    folder = Path(app.config["UPLOAD_FOLDER"])
    try:
        folder.mkdir(mode=0o700, exist_ok=True)
        # Publish a complete document to the shared instance store in one rename.
        with TemporaryDirectory(prefix=".upload-", dir=folder) as staging:
            pending = Path(staging, "document")
            document.save(pending)
            pending.replace(folder / name)
    except OSError:
        app.logger.exception("Could not save upload")
        return render_template("index.html", msg="The file could not be saved."), 500
    return render_template("index.html", msg=f"File {name} successfully uploaded!")


@app.get("/preview")
def preview():
    layout = Path(app.config["UPLOAD_FOLDER"], "layout.txt")
    try:
        with layout.open("rb") as document:
            marker = document.read(len(APPROVED) + 3)
    except FileNotFoundError:
        marker = b""
    except OSError:
        app.logger.exception("Could not read the layout")
        return "Preview unavailable.\n", 500

    if marker in (APPROVED, APPROVED + b"\n", APPROVED + b"\r\n"):
        flag = os.environ.get("FLAG")
        if not flag:
            return "Instance flag unavailable.\n", 503
        body = f"Approved\n{flag}\n"
    else:
        body = "Draft\n"
    return Response(body, mimetype="text/plain", headers={"Cache-Control": "no-store"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
