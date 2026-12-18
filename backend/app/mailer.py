"""Sends account emails (password reset, password changed) through any
normal email service that offers SMTP: Brevo, Resend, Mailgun, Gmail and others.
Settings come from .env (SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD,
SMTP_FROM). Without them nothing is sent, and in development the reset link is
printed in the server window instead, so it can still be tested."""
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid

from .config import settings

log = logging.getLogger("caresphere.mail")


def is_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_from)


def site_address() -> str:
    """The public address of the website, used inside links in emails."""
    return (settings.public_site_url or settings.frontend_origin.split(",")[0]).strip().rstrip("/")


def _send(to: str, subject: str, text: str, html_body: str) -> bool:
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, settings.smtp_from, to
    msg["Message-ID"] = make_msgid(domain=settings.smtp_from.rsplit("@", 1)[-1].strip("> ") or None)
    msg.set_content(text)
    msg.add_alternative(html_body, subtype="html")
    context = ssl.create_default_context()
    try:
        if settings.smtp_port == 465:  # the connection is encrypted from the start
            server = smtplib.SMTP_SSL(settings.smtp_host, 465, timeout=15, context=context)
        else:  # usually 587: start plain, then switch to encryption before logging in
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
            server.starttls(context=context)
        with server:
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:  # never show the address, the link or the password in the log
        log.warning("Email could not be sent: %s", type(exc).__name__)
        return False


def _layout(title: str, lines: list[str], button: tuple[str, str] | None = None) -> str:
    body = "".join(f'<p style="margin:0 0 14px;line-height:1.55">{html.escape(line)}</p>' for line in lines)
    if button:
        label, url = button
        body += (f'<p style="margin:22px 0"><a href="{html.escape(url, quote=True)}" style="background:#2563eb;color:#fff;'
                 f'padding:12px 22px;border-radius:10px;text-decoration:none;font-weight:700;display:inline-block">'
                 f'{html.escape(label)}</a></p>'
                 f'<p style="margin:0 0 14px;font-size:13px;color:#555">If the button does not work, copy this address into '
                 f'your browser:<br><span style="word-break:break-all">{html.escape(url)}</span></p>')
    return (f'<!doctype html><html><body style="margin:0;background:#f1f5f9;font-family:Arial,sans-serif;color:#0f172a">'
            f'<div style="max-width:520px;margin:0 auto;padding:28px 18px"><div style="background:#fff;border-radius:16px;padding:26px">'
            f'<p style="margin:0 0 18px;font-weight:800;color:#1d4ed8">CareSphere AI</p>'
            f'<h1 style="font-size:20px;margin:0 0 16px">{html.escape(title)}</h1>{body}</div>'
            f'<p style="font-size:12px;color:#64748b;text-align:center;margin-top:14px">This email was sent because of an '
            f'action on your CareSphere AI account. Please do not reply to it.</p></div></body></html>')


def send_reset_link(to: str, token: str, minutes: int) -> bool:
    # The code is after "#", so it never reaches any server log or other website.
    url = f"{site_address()}/reset-password#token={token}"
    if not is_configured():
        if settings.is_development:
            log.warning("Email is not set up. Development only, the reset link is: %s", url)
        else:
            log.warning("Email is not set up (SMTP_HOST), so a password reset email could not be sent.")
        return False
    lines = ["Someone asked to reset the password of your CareSphere AI account. If it was you, choose a new password here.",
             f"The link works once and only for {minutes} minutes.",
             "If you did not ask for this, ignore this email: your password stays the same."]
    text = "\n\n".join([lines[0], url, *lines[1:]])
    return _send(to, "Reset your CareSphere AI password", text, _layout("Reset your password", lines, ("Choose a new password", url)))


def send_password_changed(to: str) -> bool:
    if not is_configured():
        return False
    lines = ["The password of your CareSphere AI account was just changed, and other devices were signed out.",
             "If this was you, there is nothing to do.",
             "If it was not you, reset your password now with \"Forgot password\" on the sign-in page."]
    return _send(to, "Your CareSphere AI password was changed", "\n\n".join(lines + [site_address() + "/login"]),
                 _layout("Your password was changed", lines, ("Go to sign in", site_address() + "/login")))
