# Greeting template review

1. Open the greeting service and follow **Review the earlier implementation**.
2. The Flask view reads the visitor’s name from the query string. The template filename and the fallback value are constants.
3. The name appears in the text of an HTML paragraph. Removing the safe filter lets Jinja escape the HTML-sensitive characters in the name.
4. Select **The name read from the query string** and **Remove the safe filter and use HTML autoescaping**. Submit the review and copy the instance flag into CTFd.

The sample command sends these same two choices to the review form of your running instance.

```sh
python3 solution/solve.py http://localhost:8080
```
