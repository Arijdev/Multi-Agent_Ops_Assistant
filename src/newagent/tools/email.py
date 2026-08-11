import email
import imaplib
import json
import smtplib
import time
from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from langchain_core.tools import tool

from newagent.config import settings


def _email_configured() -> bool:
    return bool(settings.email_address and settings.email_password)


def _decode_header_value(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            decoded.append(part)
    return "".join(decoded)


def _connect_imap() -> imaplib.IMAP4_SSL:
    mail = imaplib.IMAP4_SSL(settings.email_imap_host, settings.email_imap_port)
    mail.login(settings.email_address, settings.email_password)
    return mail


def _get_message_bytes(msg_data):
    if not msg_data or msg_data[0] is None or msg_data[0][1] is None:
        return None
    return msg_data[0][1]


@tool
def list_emails(folder: str = "INBOX", limit: int = 10) -> str:
    """List recent emails from a mailbox folder (default INBOX).

    Returns subject, sender, and date for each message.
    """
    if not _email_configured():
        return "Error: EMAIL_ADDRESS and EMAIL_PASSWORD are not configured."

    limit = max(1, min(limit, 25))
    mail = _connect_imap()
    try:
        status, _ = mail.select(folder, readonly=True)
        if status != "OK":
            return f"Error: Could not open folder '{folder}'."

        _, message_numbers = mail.search(None, "ALL")
        ids = message_numbers[0].split()
        recent_ids = ids[-limit:][::-1]

        emails = []
        for msg_id in recent_ids:
            _, msg_data = mail.fetch(msg_id, "(RFC822.HEADER)")
            raw = _get_message_bytes(msg_data)
            if raw is None:
                continue
            raw_bytes = raw if isinstance(raw, (bytes, bytearray)) else bytes(raw)
            msg = email.message_from_bytes(raw_bytes)
            emails.append(
                {
                    "id": msg_id.decode(),
                    "from": _decode_header_value(msg.get("From")),
                    "subject": _decode_header_value(msg.get("Subject")),
                    "date": msg.get("Date", ""),
                }
            )
        return json.dumps(emails, indent=2)
    finally:
        mail.logout()


@tool
def read_email(message_id: str, folder: str = "INBOX") -> str:
    """Read the full content of an email by its message ID from list_emails."""
    if not _email_configured():
        return "Error: EMAIL_ADDRESS and EMAIL_PASSWORD are not configured."

    mail = _connect_imap()
    try:
        status, _ = mail.select(folder, readonly=True)
        if status != "OK":
            return f"Error: Could not open folder '{folder}'."

        _, msg_data = mail.fetch(message_id, "(RFC822)")
        raw = _get_message_bytes(msg_data)
        if raw is None:
            return f"Error: Could not fetch message '{message_id}'."
        raw_bytes = raw if isinstance(raw, (bytes, bytearray)) else bytes(raw)
        msg = email.message_from_bytes(raw_bytes)

        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and not part.get_content_disposition():
                    payload = part.get_payload(decode=True)
                    if isinstance(payload, (bytes, bytearray)):
                        body = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                        break
                    elif isinstance(payload, str):
                        body = payload
                        break
        else:
            payload = msg.get_payload(decode=True)
            if isinstance(payload, (bytes, bytearray)):
                body = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")
            elif isinstance(payload, str):
                body = payload

        return json.dumps(
            {
                "id": message_id,
                "from": _decode_header_value(msg.get("From")),
                "to": _decode_header_value(msg.get("To")),
                "subject": _decode_header_value(msg.get("Subject")),
                "date": msg.get("Date", ""),
                "body": body.strip(),
            },
            indent=2,
        )
    finally:
        mail.logout()


@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email immediately via SMTP.

    Always confirm recipient, subject, and body with the user before sending.
    """
    if not _email_configured():
        return "Error: EMAIL_ADDRESS and EMAIL_PASSWORD are not configured."

    message = MIMEMultipart()
    message["From"] = settings.email_address
    message["To"] = to
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(settings.email_smtp_host, settings.email_smtp_port) as server:
        server.starttls()
        server.login(settings.email_address, settings.email_password)
        server.send_message(message)

    return f"Email sent to {to} with subject '{subject}'."


@tool
def write_email_draft(to: str, subject: str, body: str) -> str:
    """Save an email draft to the Drafts folder without sending it."""
    if not _email_configured():
        return "Error: EMAIL_ADDRESS and EMAIL_PASSWORD are not configured."

    draft = MIMEMultipart()
    draft["From"] = settings.email_address
    draft["To"] = to
    draft["Subject"] = subject
    draft.attach(MIMEText(body, "plain"))

    mail = _connect_imap()
    try:
        for folder in ("Drafts", "[Gmail]/Drafts", "INBOX.Drafts"):
            try:
                status, _ = mail.select(folder)
                if status == "OK":
                    mail.append(
                        folder,
                        "",
                        imaplib.Time2Internaldate(time.time()),
                        draft.as_bytes(),
                    )
                    return f"Draft saved to '{folder}' for {to} with subject '{subject}'."
            except imaplib.IMAP4.error:
                continue
        return "Error: Could not find a Drafts folder on this mail account."
    finally:
        mail.logout()


def get_email_tools():
    return [list_emails, read_email, send_email, write_email_draft]
