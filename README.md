# Depop Sender

[Русская версия](README.ru.md)

Automated message sender for the Depop marketplace. Uses AdsPower anti-detect browser to manage multiple browser profiles and send messages to listing sellers via cookie-based authentication.

## Features

- Multi-profile browser management through AdsPower API
- Cookie-based Depop account authentication
- Three message templates per sending session
- Concurrent message sending across multiple browser profiles
- Profile name customization before sending
- Persistent API key storage (SQLite)

## Project Structure

```
depop_sender/
├── main.py             # Tkinter GUI — profile management, message input, sending controls
├── ads_power.py        # AdsPower API integration — profile listing, browser driver setup
├── depop_sender.py     # Selenium automation — cookie injection, message sending on Depop
├── db.py               # SQLite wrapper — API key persistence
├── requirements.txt
├── .gitignore
├── README.md
└── README.ru.md
```

## Installation

```bash
git clone <repository-url>
cd depop_sender
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

1. Launch [AdsPower](https://www.adspower.com/) and create browser profiles
2. Run the application:
   ```bash
   python main.py
   ```
3. Enter your AdsPower API token and click **Confirm**
4. Select/deselect browser profiles using checkboxes
5. Load account cookies (folder) and ad URLs (text file)
6. Fill in three message templates and set the username
7. Set the number of accounts per browser profile
8. Click **Send**

## Configuration

| Field | Description |
|---|---|
| API token | AdsPower API bearer token |
| Username | Depop profile name (FirstName or FirstName LastName) |
| Accounts per browser | Number of cookie accounts to process per browser profile |
| Accounts | Folder with text files, each containing a JSON cookie string |
| Ads | Text file with Depop listing URLs separated by spaces |
| Messages (3 fields) | Message templates — one per ad listing, supports placeholders |

## Message placeholders

Message templates support dynamic substitution from the listing page:

| Placeholder | Value |
|---|---|
| `{title}` | Listing title |
| `{price}` | Listing price |
| `{photo}` | Listing photo URL |

Example:
```
Hi! I saw your listing "{title}" for {price} — is it still available?
```

Only fields whose placeholders appear in the template are fetched from the page.
