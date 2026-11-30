from pathlib import Path

from flask import Flask, send_from_directory

app = Flask(__name__, static_folder=None)
ARCHIVE_DIRECTORY = Path("/srv/trinity-archive")


@app.get("/")
def index():
    return '<h1>Trinity archive</h1><a href="backup_creds.txt">Download backup</a>'


@app.get("/backup_creds.txt")
def backup():
    response = send_from_directory(ARCHIVE_DIRECTORY, "backup_creds.txt", as_attachment=True,
                                   conditional=False, etag=False)
    response.headers["Cache-Control"] = "private, no-store"
    return response
