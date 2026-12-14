![Northstar Finance IAM Lab architecture](screenshots/architecture.png)

# Northstar Finance — Microsoft Entra ID IAM & Access Lifecycle Lab

**Hands-on identity and access management lab | Microsoft Entra ID · OpenID Connect (OIDC) · Microsoft Graph · Python Flask**

## Business scenario

Northstar Finance is a fictional financial-services organization that needs to control access to an internal Finance Portal. Employees should authenticate with the organization's identity provider, but **successful sign-in alone must not grant access to sensitive Finance resources**. Access should depend on membership in the designated Finance security group.

To validate this requirement, I **built a custom Python Flask Finance Portal**, integrated it with Microsoft Entra ID for authentication, and implemented an authorization check against Microsoft Graph. I also simulated identity lifecycle changes and examined Entra audit evidence for provisioning and access assignments.

> **Scope:** This is a local, educational lab using simulated employees and a demonstration dashboard—not a production banking application, automated HR-driven JML system, or hosted service.

## What I implemented

- Provisioned test employee identities in Microsoft Entra ID and examined user-provisioning audit events.
- Created role-oriented security groups, including `SG-Finance-Employees`, `SG-HR-Employees`, and `SG-IT-Employees`.
- Assigned a test employee to the Finance group and reviewed group-assignment audit evidence.
- Created a custom non-gallery enterprise application and tested individual application assignment and its audit trail.
- Registered a **separate OIDC application** for the Flask portal and configured a localhost redirect URI.
- Developed a Flask application that authenticates employees using **MSAL's authorization-code flow**.
- Called Microsoft Graph's `/me/checkMemberGroups` endpoint to determine whether the authenticated user belongs to the authorized Finance group.
- Enforced access control on `/dashboard`, returning **HTTP 403** to authenticated users without Finance authorization.
- Validated denied, granted, and revoked-on-new-sign-in scenarios.

## Architecture and request flow

1. An employee opens the locally running Northstar Finance Portal and selects **Sign in with Microsoft**.
2. Flask initiates an OIDC authorization-code flow with Microsoft Entra ID using MSAL.
3. After successful sign-in, the application validates the authentication response through MSAL and obtains a Microsoft Graph access token.
4. The application calls `POST https://graph.microsoft.com/v1.0/me/checkMemberGroups` with the configured Finance group ID.
5. If the group is returned, the Finance dashboard is available; otherwise the authenticated user receives **Access Denied (403)**.
6. Identity provisioning, group changes, and enterprise-app assignments can be examined through Microsoft Entra audit records.

**Authentication** proves who the employee is. **Authorization** determines whether that authenticated employee may open the protected Finance dashboard. These are separate decisions.

## Technology stack

| Component | Purpose |
| --- | --- |
| Microsoft Entra ID | Identity directory, employee accounts, groups, and sign-in |
| OIDC + Microsoft Authentication Library (MSAL) | Authorization-code authentication |
| Microsoft Graph API | Signed-in user's Finance security-group membership check |
| Python + Flask | Custom internal Finance Portal and protected routes |
| Flask-Session + CacheLib | Server-side session storage for local testing |
| Python Requests | HTTPS request to Microsoft Graph |
| Python dotenv | Load local configuration from environment variables |
| Entra audit logs | Evidence of identity and access changes |
| GitHub | Version-controlled implementation and lab evidence |

## Implementation evidence

### 1. Provision a test employee and review the audit trail

Created a test employee in Microsoft Entra ID and verified the provisioning activity in the directory audit records.

![Test employee provisioning](screenshots/User%20Provisioning.png)

![Employee provisioning audit evidence](screenshots/User%20Provisioning%20Audit%20Evidence.png)

### 2. Grant Finance group membership

Added the employee to `SG-Finance-Employees`. This group is the **authorization boundary** enforced by the Flask portal. The group-assignment event was also reviewed in Entra audit logs.

![Finance security group membership](screenshots/07-joiner-finance-group-membership.png)

![Finance group assignment audit](screenshots/08-finance-group-assignment-audit.png)

### 3. Explore enterprise application assignment

Created a non-gallery enterprise application named **Northstar Finance Portal**, assigned a test user, and reviewed the application-assignment audit evidence. **This enterprise application assignment is distinct from the OIDC app registration used by the custom Flask code.** Group-based enterprise-app assignment was not used in this free-tier lab.

![Enterprise application user assignment](screenshots/12-joiner-finance-application-assignment.png)

![Enterprise application assignment audit](screenshots/13-finance-application-assignment-audit.png)

### 4. Register the OIDC application and configure credentials

Registered **Northstar-Finance-Portal-OIDC** as a single-tenant application with a **Web** redirect URI of `http://localhost:5000/getAToken`. The local app reads its client ID, tenant ID, and client secret from environment variables; actual credentials are **not** committed to this repository.

The application requests Microsoft Graph delegated scopes `User.Read` and `GroupMember.Read.All`. Appropriate tenant consent must be configured for the permissions used.

![OIDC application registration](screenshots/OIDC%20Application%20Registration.png)

![Client credential configuration](screenshots/Client%20Credential%20Configuration.png)

### 5. Build and run the custom Finance Portal

Implemented the web application in [`app.py`](app.py), including login, authorization callback, protected dashboard, and logout routes. The portal runs locally on port 5000.

![Custom Finance Portal running](screenshots/18-custom-finance-portal-running.png)

![Successful Entra ID authentication](screenshots/Entra%20ID%20authentication%20is%20working.png)

### 6. Validate access-control outcomes

The tests distinguish **successful authentication** from **permission to access Finance resources**.

| Test | Employee's Finance group membership | Expected / observed outcome |
| --- | --- | --- |
| Unauthorized employee | Not a member | Entra sign-in succeeds; Finance dashboard denied (**403**) |
| Authorized employee | Added to `SG-Finance-Employees` | New sign-in succeeds; Finance dashboard granted |
| Access removal | Removed from `SG-Finance-Employees` | On a **new sign-in**, Finance dashboard denied (**403**) |

**Test A — Denied:** The authenticated employee is not in the Finance group.

![Finance access denied](screenshots/02-finance-access-denied.png)

**Test B — Granted:** After adding the employee to the Finance group, a new sign-in allows access.

![Finance access granted](screenshots/05-finance-access-granted.png)

**Test C — Revoked on new sign-in:** After removing the employee from the Finance group, a new sign-in no longer grants Finance dashboard access.

![Employee removal test](screenshots/Testing%20employee%20removal.png)

![Finance access revoked](screenshots/06-finance-access-revoked.png)

## Run locally

### Prerequisites

- Python 3 and Git.
- Access to a Microsoft Entra ID tenant where you can register an application, configure its redirect URI, create a security group, and configure/consent to required Graph permissions.
- A test employee account and its membership in `SG-Finance-Employees` for the granted-access test.
- An OIDC app registration with a **Web** redirect URI of `http://localhost:5000/getAToken`.

### Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/dexter210/northstar-entra-jml-lab.git
   cd northstar-entra-jml-lab
   ```

2. Create and activate a virtual environment:

   **Windows PowerShell:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to a new **local** `.env` file and replace the placeholders:

   ```dotenv
   ENTRA_CLIENT_ID=your-application-client-id
   ENTRA_TENANT_ID=your-directory-tenant-id
   ENTRA_CLIENT_SECRET=your-client-secret
   FLASK_SECRET_KEY=replace-with-a-long-random-secret
   REDIRECT_URI=http://localhost:5000/getAToken
   FINANCE_GROUP_ID=your-finance-security-group-id
   ```

   Keep `.env` private. Generate a random `FLASK_SECRET_KEY`; do not reuse the example value. In the Entra app registration, ensure the configured redirect URI matches **exactly**.

5. Start the application:

   ```bash
   python app.py
   ```

6. Visit `http://localhost:5000` and select **Sign in with Microsoft**.

7. Sign in as a test employee **without** Finance group membership and verify access is denied. Add the employee to `SG-Finance-Employees`, sign out and start a **new browser session**, then verify access is granted. Remove the group membership and start another new session to verify access is denied again.

> Use **localhost**, not `127.0.0.1`, throughout the flow to keep the redirect URI and session cookies consistent.

## Security decisions and limitations

- **Least-privilege access decision:** Only membership in the designated Finance security group grants dashboard access.
- **Fail-closed membership check:** If the Graph request fails or cannot be parsed, `is_finance_employee()` returns `False`, denying Finance authorization.
- **OIDC response handling:** MSAL processes the authorization-code response; the app requires verified identity claims and an access token before performing the group check.
- **Session security:** Flask-Session stores session data server-side; the cookie is HTTP-only with SameSite=Lax. `SESSION_COOKIE_SECURE=False` is **only appropriate for local HTTP testing**.
- **Credential hygiene:** Client secrets belong in a local, git-ignored `.env` file. The committed `.env.example` contains placeholders.
- **Token handling:** The current demonstration stores the Graph access token in the **server-side session**. Production implementations should minimize token retention, use an appropriate secure token cache, and configure secure session storage.
- **Revocation behavior:** Finance membership is checked **during sign-in** and the result is cached in the session. **Removing a user from the Finance group does not immediately revoke an existing authenticated portal session.** The documented revocation test uses a **new sign-in**. Periodic membership revalidation or centralized session invalidation would be needed for stronger ongoing enforcement.
- **JML scope:** Identity creation, group changes, and assignment evidence are **manually simulated**. There is no automated HR source, provisioning connector, approval workflow, or automatic offboarding orchestration.
- **Deployment scope:** The app is a **local demonstration**, not a production deployment. Production use would require HTTPS, secure cookies, hardened session storage, secret management, operational monitoring, and additional security review.

## Cleanup and cost considerations

This lab runs the Flask portal locally and does not require paid application hosting. Microsoft Entra licensing and tenant capabilities vary; check your tenant's available features before configuring assignments or permissions.

When finished:

1. Stop the Flask server.
2. Remove the test users, group memberships, enterprise application, and OIDC app registration **only if they were created exclusively for this lab**.
3. Delete or rotate the lab's client secret.
4. Remove the local `.env` and session-cache directory if no longer needed.
5. Review Entra audit records before removing test resources if you want to preserve evidence.

## Repository structure

```text
northstar-entra-jml-lab/
├── app.py                 # Flask portal, MSAL sign-in, Graph membership authorization
├── requirements.txt       # Python dependencies
├── .env.example           # Safe local configuration template
├── .gitignore             # Excludes secrets, virtual environment, caches, sessions
├── README.md              # Project documentation
└── screenshots/
    ├── architecture.png   # Architecture diagram (shown at top)
    └── ...                # Identity, application, audit, and access-test evidence
```

---

**Project focus:** Identity & Access Management (IAM) · Microsoft Entra ID · OIDC · Microsoft Graph · Group-Based Authorization · Access Lifecycle Testing · Audit Evidence
