from __future__ import annotations

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    ollama_model: str
    ollama_base_url: str
    mysql_host: str
    mysql_port: int
    mysql_database: str
    mysql_user: str
    mysql_password: str
    imap_host: str
    imap_port: int
    imap_username: str
    imap_password: str
    imap_mailbox: str
    allowed_sender_email: str
    max_unread_emails: int
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    mail_from: str

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        required = (
            "MYSQL_HOST", "MYSQL_DATABASE", "MYSQL_USER",
            "MYSQL_PASSWORD", "IMAP_HOST", "IMAP_USERNAME", "IMAP_PASSWORD",
            "SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "MAIL_FROM",
        )
        missing = [name for name in required if not os.getenv(name)]
        if missing:
            raise ValueError("Missing required environment variables: " + ", ".join(missing))
        return cls(
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen3:1.7b"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            mysql_host=os.environ["MYSQL_HOST"], mysql_port=int(os.getenv("MYSQL_PORT", "3306")),
            mysql_database=os.environ["MYSQL_DATABASE"], mysql_user=os.environ["MYSQL_USER"],
            mysql_password=os.environ["MYSQL_PASSWORD"], imap_host=os.environ["IMAP_HOST"],
            imap_port=int(os.getenv("IMAP_PORT", "993")), imap_username=os.environ["IMAP_USERNAME"],
            imap_password=os.environ["IMAP_PASSWORD"], imap_mailbox=os.getenv("IMAP_MAILBOX", "INBOX"),
            allowed_sender_email=os.getenv("ALLOWED_SENDER_EMAIL", "").strip().lower(),
            max_unread_emails=int(os.getenv("MAX_UNREAD_EMAILS", "10")),
            smtp_host=os.environ["SMTP_HOST"], smtp_port=int(os.getenv("SMTP_PORT", "465")),
            smtp_username=os.environ["SMTP_USERNAME"], smtp_password=os.environ["SMTP_PASSWORD"],
            mail_from=os.environ["MAIL_FROM"],
        )
