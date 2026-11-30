import os

from flask import Flask, make_response, render_template, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8192


@app.get("/")
def index():
    ticket_id = request.args.get("ticket_id", "TKT-001")
    return render_template("index.html", ticket_id=ticket_id)


@app.route("/support", methods=["GET", "POST"])
def support():
    message = None
    flag = None
    status = 200
    if request.method == "POST":
        line = request.form.get("line")
        fix = request.form.get("fix")
        if not line or not fix:
            message = "Choose a line and a replacement to submit the review."
            status = 400
        elif line != "3" or fix != "text-content":
            message = "Review how the value is written to the page. The ticket ID should appear as literal text."
        else:
            flag = os.environ.get("FLAG")
            if flag:
                message = "Review accepted. The ticket ID will display as text."
            else:
                message = "The instance flag is unavailable. Start a fresh instance and try again."
                status = 503
    response = make_response(render_template("support.html", message=message, flag=flag), status)
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
