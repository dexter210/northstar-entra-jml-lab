import os
from functools import wraps
import requests
import msal
from dotenv import load_dotenv
from flask import Flask, redirect, request, session, url_for
from flask_session import Session
from cachelib.file import FileSystemCache

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# Server-side session storage for local development
app.config.update(
    SESSION_TYPE="cachelib",
    SESSION_CACHELIB=FileSystemCache(
        cache_dir=".flask_session",
        threshold=100,
    ),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,  # Local HTTP development only
    SESSION_PERMANENT=False,
)

Session(app)

CLIENT_ID = os.environ["ENTRA_CLIENT_ID"]
CLIENT_SECRET = os.environ["ENTRA_CLIENT_SECRET"]
TENANT_ID = os.environ["ENTRA_TENANT_ID"]
REDIRECT_URI = os.environ["REDIRECT_URI"]

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = [
    "User.Read",
    "GroupMember.Read.All",
]
FINANCE_GROUP_ID = os.environ["FINANCE_GROUP_ID"]
GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"

def create_msal_app():
    return msal.ConfidentialClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        client_credential=CLIENT_SECRET,
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def is_finance_employee(access_token):
    """
    Verify whether the signed-in employee belongs
    to the authorized Finance security group.
    """

    endpoint = (
        f"{GRAPH_BASE_URL}/me/checkMemberGroups"
    )

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "groupIds": [FINANCE_GROUP_ID]
    }

    try:
        response = requests.post(
            endpoint,
            headers=headers,
            json=payload,
            timeout=10,
        )

        response.raise_for_status()

        group_ids = response.json().get("value", [])

        return FINANCE_GROUP_ID.lower() in {
            group_id.lower() for group_id in group_ids
        }

    except (requests.RequestException, ValueError, TypeError, AttributeError):
        return False

@app.route("/")
def home():
    if "user" in session:
        return redirect(url_for("dashboard"))

    return """
    <h1>Northstar Finance Portal</h1>
    <p>Internal Employee Access Management Lab</p>
    <p>Authentication: Microsoft Entra ID</p>
    <a href="/login">Sign in with Microsoft</a>
    """


@app.route("/login")
def login():
    flow = create_msal_app().initiate_auth_code_flow(
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
    )

    session["auth_flow"] = flow
    return redirect(flow["auth_uri"])


@app.route("/getAToken")
def authorized():
    flow = session.pop("auth_flow", None)

    if not flow:
        return "Authentication session missing. Please try again.", 400

    try:
        result = create_msal_app().acquire_token_by_auth_code_flow(
            flow,
            request.args,
        )
    except ValueError:
        return "Authentication validation failed.", 400

    if "error" in result:
        return "Microsoft Entra authentication failed.", 401

    claims = result.get("id_token_claims")

    if not claims:
        return "No verified identity returned.", 401

    access_token = result.get("access_token")

    if not access_token:
        return "Microsoft Graph access token missing.", 401

    finance_authorized = is_finance_employee(access_token)

    session.clear()

    session["user"] = {
        "name": claims.get("name", "Employee"),
        "username": claims.get("preferred_username", ""),
        "oid": claims.get("oid", ""),
    }

    session["finance_authorized"] = finance_authorized
    session["graph_access_token"] = access_token

    return redirect(url_for("dashboard"))


@app.route("/dashboard")
@login_required
def dashboard():
    from markupsafe import escape

    user = session["user"]

    if not session.get("finance_authorized", False):
        return f"""
        <h1>Northstar Finance Portal</h1>
        <h2>Access Denied</h2>

        <p>Employee: {escape(user['name'])}</p>

        <p>Microsoft Entra authentication: Successful</p>
        <p>Finance authorization: DENIED</p>

        <p>
        Your account is not authorized to access
        Finance resources.
        </p>

        <a href="/logout">Sign out</a>
        """, 403

    return f"""
    <h1>Northstar Finance Portal</h1>

    <h2>Welcome, {escape(user['name'])}</h2>

    <p>Microsoft Entra authentication: Successful</p>

    <p>Finance authorization: GRANTED</p>

    <p>Security group membership: Verified</p>

    <p>Protected Finance Dashboard</p>

    <a href="/logout">Sign out</a>
    """


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="localhost", port=5000, debug=False)