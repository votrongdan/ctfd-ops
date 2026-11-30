import os

from flask import Flask, make_response, render_template, request


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8192


@app.get("/")
def index():
    return render_template("index.html", name=request.args.get("name", "Guest"))


@app.route("/report", methods=["GET", "POST"])
def report():
    if request.method == "GET":
        return render_template("report.html")

    source = request.form.get("source")
    rendering = request.form.get("rendering")
    feedback = []
    if source != "query-name":
        feedback.append("Which value can a visitor change by editing the query string?")
    if rendering != "autoescape":
        feedback.append("The greeting inserts a name between HTML tags. How should those characters be displayed?")
    if feedback:
        return render_template("report.html", feedback=feedback, source=source, rendering=rendering)

    flag = os.environ.get("FLAG")
    if not flag:
        return render_template("report.html", error="The instance flag is unavailable. Please contact the organizer."), 503
    response = make_response(render_template("report.html", flag=flag))
    response.cache_control.no_store = True
    return response


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
