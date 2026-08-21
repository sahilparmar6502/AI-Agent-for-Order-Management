from __future__ import annotations

import email
import imaplib
import re
import smtplib
from email.message import EmailMessage, Message
from email.utils import parseaddr
from typing import Any

import mysql.connector

from app.config import Settings


class InventoryService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def find_products(self, query: str) -> list[dict[str, Any]]:
        query = query.strip()
        if not query:
            return []
        connection = mysql.connector.connect(host=self.settings.mysql_host, port=self.settings.mysql_port, database=self.settings.mysql_database, user=self.settings.mysql_user, password=self.settings.mysql_password)
        try:
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute("SELECT sku, name, quantity_in_stock FROM products WHERE sku = %s OR name LIKE %s ORDER BY name LIMIT 10", (query, f"%{query}%"))
                return list(cursor.fetchall())
            finally:
                cursor.close()
        finally:
            connection.close()


class GmailService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def connect(self) -> imaplib.IMAP4_SSL:
        client = imaplib.IMAP4_SSL(self.settings.imap_host, self.settings.imap_port)
        client.login(self.settings.imap_username, self.settings.imap_password)
        status, _ = client.select(self.settings.imap_mailbox)
        if status != "OK":
            client.logout()
            raise RuntimeError(f"Unable to select mailbox {self.settings.imap_mailbox!r}")
        return client

    def unread_messages(self) -> list[dict[str, str]]:
        """Return unread messages using stable IMAP UIDs, without changing flags."""
        client = self.connect()
        try:
            criteria = ["UNSEEN"]
            if self.settings.allowed_sender_email:
                criteria.extend(["FROM", self.settings.allowed_sender_email])
            status, data = client.uid("SEARCH", None, *criteria)
            if status != "OK":
                raise RuntimeError("Unable to search unread messages")
            uids = data[0].split()[-self.settings.max_unread_emails:]
            results: list[dict[str, str]] = []
            for uid in uids:
                status, msg_data = client.uid("FETCH", uid, "(RFC822)")
                if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                results.append({"uid": uid.decode(), **self.parse_email_content(msg_data[0][1])})
            return results
        finally:
            client.logout()

    def mark_processed(self, uid: str) -> None:
        client = self.connect()
        try:
            status, _ = client.uid("STORE", uid, "+FLAGS", "(\\Seen)")
            if status != "OK":
                raise RuntimeError(f"Unable to mark email UID {uid} as processed")
        finally:
            client.logout()

    def parse_email_content(self, raw_email: bytes) -> dict[str, str]:
        message = email.message_from_bytes(raw_email)
        return {"sender": parseaddr(message.get("From", ""))[1], "subject": str(message.get("Subject", "")), "body": self.extract_body(message), "message_id": str(message.get("Message-ID", ""))}

    def extract_body(self, message: Message) -> str:
        parts = message.walk() if message.is_multipart() else [message]
        for part in parts:
            if part.get_content_type() != "text/plain" or part.get_content_disposition() == "attachment":
                continue
            payload = part.get_payload(decode=True)
            if payload:
                return self.clean_text(payload.decode(part.get_content_charset() or "utf-8", errors="replace"))
        return ""

    @staticmethod
    def clean_text(text: str) -> str:
        return re.sub(r"\n+", "\n", re.sub(r"\r\n?", "\n", text)).strip()

    def send_reply(self, recipient: str, subject: str, body: str, message_id: str = "") -> None:
        message = EmailMessage()
        message["From"] = self.settings.mail_from
        message["To"] = recipient
        message["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
        if message_id:
            message["In-Reply-To"] = message_id
            message["References"] = message_id
        message.set_content(body)
        try:
            if self.settings.smtp_port == 465:
                with smtplib.SMTP_SSL(self.settings.smtp_host, self.settings.smtp_port) as smtp:
                    smtp.login(self.settings.smtp_username, self.settings.smtp_password)
                    smtp.send_message(message)
            else:
                with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port) as smtp:
                    smtp.ehlo()
                    smtp.starttls()
                    smtp.ehlo()
                    smtp.login(self.settings.smtp_username, self.settings.smtp_password)
                    smtp.send_message(message)
        except Exception as exc:
            raise RuntimeError(f"Failed to send reply: {exc}") from exc
