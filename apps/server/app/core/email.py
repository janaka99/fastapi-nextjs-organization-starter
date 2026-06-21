"""
Email sending — STUBBED for now. Every function here just logs what
WOULD be sent, to the console, so you can copy the link out of
`docker compose logs -f server` during local dev instead of needing a
real inbox.

When you're ready for real email (Part E), this is the ONLY file that
needs to change — swap the print() calls for a real provider (Resend,
SES, Postgres, SMTP, whatever) and every route that imports these
functions keeps working unmodified.
"""


def send_verification_email(*, to_email: str, raw_token: str) -> None:
    # In a real app this URL would point at your Next.js frontend, which
    # has its own page that reads the token from the query string and
    # POSTs it to /auth/verify-email. We don't have that page yet (Part D).
    verify_url = f"http://localhost:3000/verify-email?token={raw_token}"
    print(
        f"\n--- [STUB EMAIL] Verification email for {to_email} ---\n"
        f"Verify your email: {verify_url}\n"
        f"--------------------------------------------------------\n"
    )


def send_password_reset_email(*, to_email: str, raw_token: str) -> None:
    reset_url = f"http://localhost:3000/reset-password?token={raw_token}"
    print(
        f"\n--- [STUB EMAIL] Password reset for {to_email} ---\n"
        f"Reset your password: {reset_url}\n"
        f"----------------------------------------------------\n"
    )


def send_invitation_email(*, to_email: str, organization_name: str, raw_token: str) -> None:
    accept_url = f"http://localhost:3000/accept-invite?token={raw_token}"
    print(
        f"\n--- [STUB EMAIL] Invitation for {to_email} ---\n"
        f"You've been invited to join {organization_name}: {accept_url}\n"
        f"------------------------------------------------\n"
    )