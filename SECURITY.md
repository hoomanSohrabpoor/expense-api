# Security Policy

## Supported versions

Only the latest release receives security fixes.

| Version | Supported |
|---|---|
| 1.1.x | Yes |
| < 1.1 | No |

## Reporting a vulnerability

Please do not open a public issue for security problems.

Report it privately through GitHub: open the **Security** tab of this repository and choose **Report a vulnerability**. Include the steps to reproduce it and the affected version.

You will get a reply within 7 days. Once a fix is released, the report can be disclosed.

## Security measures in this project

- Passwords are hashed with bcrypt.
- JWT tokens are stored in `HttpOnly`, `Secure`, `SameSite=lax` cookies, refresh tokens are rotated, and logout revokes every earlier token.
- Production refuses to start with a weak `SECRET_KEY`.
- Security headers and HSTS on every response; Sentry never receives personal data.
- Dependabot alerts, secret scanning with push protection, and CodeQL code scanning are enabled.
