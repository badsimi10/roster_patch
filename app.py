import os

import yaml
from flask import Flask, render_template, request

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", os.urandom(32).hex()
)

# Limit incoming requests to 64 KB
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

MAX_MEMBERS = 100
MAX_FIELD_LENGTH = 100

EXAMPLES = [
    {"name": "Maya Chen", "role": "shop"},
    {"name": "Jordan Hale", "role": "booth"},
    {"name": "Devon Park", "role": "film"},
]


def roster_error(message, status=400):
    return render_template(
        "home.html",
        examples=EXAMPLES,
        members=None,
        error=message,
        raw=None,
    ), status


@app.errorhandler(413)
def request_too_large(error):
    return roster_error("The submitted roster is too large.", 413)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/")
def home():
    return render_template(
        "home.html",
        examples=EXAMPLES,
        members=None,
        error=None,
        raw=None,
    )


@app.post("/")
def load():
    body = request.form.get("roster") or ""

    if not body.strip():
        return roster_error("Paste a roster.")

    # Secure YAML deserialization
    try:
        loaded = yaml.safe_load(body)
    except (yaml.YAMLError, RecursionError, ValueError):
        return roster_error("That roster could not be read.")

    # Require a non-empty list
    if not isinstance(loaded, list) or not loaded:
        return roster_error("The roster must be a non-empty YAML list.")

    # Limit the number of members
    if len(loaded) > MAX_MEMBERS:
        return roster_error("The roster cannot exceed 100 members.")

    members = []

    for entry in loaded:

        # Each member must be a dictionary
        if not isinstance(entry, dict):
            return roster_error("Each member must contain a name and role.")

        # Reject missing or unexpected fields
        if set(entry.keys()) != {"name", "role"}:
            return roster_error("Only name and role fields are allowed.")

        name = entry["name"]
        role = entry["role"]

        # Require string values
        if not isinstance(name, str) or not isinstance(role, str):
            return roster_error("Name and role must be text.")

        name = name.strip()
        role = role.strip()

        # Reject empty values
        if not name or not role:
            return roster_error("Name and role cannot be empty.")

        # Limit field lengths
        if len(name) > MAX_FIELD_LENGTH or len(role) > MAX_FIELD_LENGTH:
            return roster_error(
                "Name and role cannot exceed 100 characters."
            )

        members.append({
            "name": name,
            "role": role,
        })

    return render_template(
        "home.html",
        examples=EXAMPLES,
        members=members,
        error=None,
        raw=None,
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "3000")),
        debug=False,
    )
