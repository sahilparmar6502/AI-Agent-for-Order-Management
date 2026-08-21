# Gmail AI Agent — Order Management

A command-line AI Agent that handles product-inquiry emails from Gmail. It reads an unread email, checks product inventory in MySQL, drafts an availability reply, and sends the reply only when you explicitly ask it to do so.

## Features

- Reads unread messages from a Gmail inbox through IMAP.
- Searches product inventory in MySQL Database.
- Generates a concise, stock-aware customer reply using a local Ollama model.
- Sends replies through Gmail SMTP and marks the original message read only after sending succeeds.

## Requirements

- Python 3.10 or later
- MySQL 8.0 or later
- A Gmail account with 2-Step Verification enabled and a Gmail App Password
- [Ollama](https://ollama.com/) installed and running locally

## 1. Create and activate a virtual environment

From the project directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate it with `.venv\Scripts\Activate.ps1`.

## 2. Configure Ollama

Start Ollama and download the default model:

```bash
ollama pull qwen3:1.7b
```

The default local Ollama URL is `http://localhost:11434`. Change `OLLAMA_MODEL` or `OLLAMA_BASE_URL` in `.env` if required.

## 3. Set up the database

Start MySQL, then create the `order_management` database, the `products` table, and sample inventory:

```bash
mysql -u root -p < database/schema.sql
```

Create a MySQL account for the application (replace the password):

```sql
CREATE USER 'order_agent'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
GRANT SELECT ON order_management.products TO 'order_agent'@'localhost';
FLUSH PRIVILEGES;
```

To add inventory:

```sql
INSERT INTO products (sku, name, quantity_in_stock)
VALUES ('SKU-100', 'Example Product', 10);
```

## 4. Configure Gmail and environment variables

Create your local configuration:

```bash
cp .env.example .env
```

Edit `.env` with your database and Gmail values:

```dotenv
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=order_management
MYSQL_USER=order_agent
MYSQL_PASSWORD=choose-a-strong-password

IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USERNAME=your-address@gmail.com
IMAP_PASSWORD=your-gmail-app-password
IMAP_MAILBOX=INBOX

SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USERNAME=your-address@gmail.com
SMTP_PASSWORD=your-gmail-app-password
MAIL_FROM=your-address@gmail.com
```

Enable 2-Step Verification in Gmail, create a Gmail App Password, and use that App Password for both `IMAP_PASSWORD` and `SMTP_PASSWORD`. Do not use your normal Gmail password.

Optional settings:

- `ALLOWED_SENDER_EMAIL`: restrict processing to unread messages from one sender; leave blank for all senders.
- `MAX_UNREAD_EMAILS`: maximum unread messages to retrieve; default `10`.
- `OLLAMA_MODEL`: local model name; default `qwen3:1.7b`.
- `OLLAMA_BASE_URL`: Ollama server URL; default `http://localhost:11434`.

Never commit `.env`, since it contains passwords.

## 5. Run the agent

Ensure MySQL and Ollama are running, activate the virtual environment, then run:

```bash
python main.py
```

The package entry point also works:

```bash
python -m app.main
```

Example session:

```text
Gmail Order Agent ready. Type 'exit' or 'quit' to leave.
You: Check unread emails
Agent: I found 1 unread email and selected it for this workflow.

You: Check inventory for the requested product
Agent: Wireless Mouse is in stock.

You: Generate a reply
Agent: Hello, ...

You: Send the reply
Agent: Reply sent and email UID 42 marked as processed.
```

`Check unread emails` only reads and reports the selected email. It does not check inventory, generate a draft, or send mail. Sending happens only after an explicit instruction to send.

## Project layout

- `main.py` — convenience command-line entry point
- `app/main.py` — CLI loop
- `app/agent.py` — agent tools and workflow state
- `app/services.py` — Gmail and MySQL integrations
- `app/config.py` — environment validation and settings
- `app/prompts.py` — agent and reply prompts
- `database/schema.sql` — database schema and sample products
- `.env.example` — configuration template

## Safety notes

- Use a non-production Gmail mailbox while testing.
- A message is marked read only after the SMTP send succeeds.
- The agent processes one selected unread email at a time.
- Use a MySQL account with only the `SELECT` permission required by the agent.
