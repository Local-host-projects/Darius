"""Seed a clearly labelled sample agent with realistic Lagos leads.

The sample is meant for demos, not production data. It creates:

  Sample — Ada Studio   (photographer)
  /c/sample-ada-studio  (live public interview)
  four records           (hot, hot, warm, cold)

The payment link is left empty on purpose. Paste your own Flutterwave link in
Setup before the demo, or pass --payment-link when seeding.

Usage (from the repo root):
    .\\.venv\\Scripts\\python.exe scripts\\seed_sample.py
    .\\.venv\\Scripts\\python.exe scripts\\seed_sample.py --username dan
    .\\.venv\\Scripts\\python.exe scripts\\seed_sample.py --payment-link https://flutterwave.com/pay/...
    .\\.venv\\Scripts\\python.exe scripts\\seed_sample.py --reset
"""
import argparse
import json
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import db  # noqa: E402

SLUG = "sample-ada-studio"
NAME = "Sample — Ada Studio"

FIELDS = [
    {"key": "name", "label": "Name", "type": "text",
     "description": "The person's name, as they introduce themselves", "required": True},
    {"key": "shoot_type", "label": "Shoot type", "type": "text",
     "description": "Family, brand, wedding, headshots, or another kind of shoot", "required": False},
    {"key": "shoot_date", "label": "Date", "type": "text",
     "description": "When they want the shoot, in their own words", "required": False},
    {"key": "location", "label": "Location", "type": "text",
     "description": "Where the shoot will happen", "required": False},
    {"key": "people_or_looks", "label": "People or looks", "type": "number",
     "description": "How many people or looks are involved", "required": False},
    {"key": "budget", "label": "Budget", "type": "number",
     "description": "Their photography budget in naira", "required": False},
    {"key": "whatsapp", "label": "WhatsApp", "type": "text",
     "description": "The best WhatsApp number to reach them", "required": False},
]
SCHEMA = {"fields": FIELDS}
LOGIC = {
    "computed": [{
        "key": "grade",
        "label": "Grade",
        "options": ["hot", "warm", "cold"],
        "rule": "hot if budget is at least 100000 and the shoot is within two weeks; "
                "warm if budget is at least 100000 or the date is within a month; "
                "cold if the budget is below 100000 or they are just asking.",
    }]
}

ROWS = [
    {
        "name": "Ada Okafor",
        "contact": "0803 123 4567",
        "status": "active",
        "grade": "hot",
        "data": {
            "name": "Ada Okafor", "shoot_type": "Family portrait",
            "shoot_date": "This weekend", "location": "Lekki",
            "people_or_looks": 6, "budget": 150000, "whatsapp": "0803 123 4567",
        },
        "messages": [
            ("agent", "Hi! I'm Ada Studio's assistant. What are you planning?"),
            ("user", "A family session this weekend. Budget around 150k."),
            ("agent", "Lovely. What's the best number for WhatsApp?"),
            ("user", "0803 123 4567. We're in Lekki, six of us."),
        ],
    },
    {
        "name": "Tunde Adeyemi",
        "contact": "0706 555 0192",
        "status": "complete",
        "grade": "hot",
        "data": {
            "name": "Tunde Adeyemi", "shoot_type": "Brand shoot",
            "shoot_date": "Next week Friday", "location": "Ikeja",
            "people_or_looks": 3, "budget": 320000, "whatsapp": "0706 555 0192",
        },
        "messages": [
            ("agent", "Hi! What are we shooting?"),
            ("user", "Skincare launch, next week Friday, three looks."),
            ("agent", "Perfect. What budget should I note?"),
            ("user", "320k. Studio is in Ikeja."),
        ],
    },
    {
        "name": "Zainab Musa",
        "contact": "0812 345 6789",
        "status": "active",
        "grade": "warm",
        "data": {
            "name": "Zainab Musa", "shoot_type": "Wedding",
            "shoot_date": "December 12", "location": "Ikoyi",
            "people_or_looks": 2, "budget": 90000, "whatsapp": "0812 345 6789",
        },
        "messages": [
            ("agent", "Hi! Congratulations on the wedding. When is it?"),
            ("user", "December 12, at Ikoyi. Budget is 90k for now."),
            ("agent", "Lovely. Best number to reach you?"),
            ("user", "0812 345 6789."),
        ],
    },
    {
        "name": "Chidi Eze",
        "contact": "0814 777 9032",
        "status": "complete",
        "grade": "cold",
        "data": {
            "name": "Chidi Eze", "shoot_type": "Headshots",
            "shoot_date": "Flexible", "location": "Yaba",
            "people_or_looks": 1, "budget": 60000, "whatsapp": "0814 777 9032",
        },
        "messages": [
            ("agent", "Hi! What are you looking for?"),
            ("user", "Just headshots, flexible date. I'm still comparing prices."),
            ("agent", "No problem. What budget are you working with?"),
            ("user", "Around 60k. WhatsApp is 0814 777 9032."),
        ],
    },
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed the demo sample agent.")
    parser.add_argument("--username", default="salaudeenramadan",
                        help="owner account (default: salaudeenramadan)")
    parser.add_argument("--payment-link", default="",
                        help="optional Flutterwave payment page for the sample agent")
    parser.add_argument("--reset", action="store_true",
                        help="delete and rebuild the existing sample agent")
    args = parser.parse_args()

    db.init_db()
    owner = db.one("SELECT id, username, display_name FROM users WHERE username=?", (args.username,))
    if not owner:
        print(f"No user named {args.username!r}. Pass --username with an existing account.")
        return 2

    existing = db.one("SELECT * FROM agents WHERE slug=?", (SLUG,))
    if existing:
        if existing["owner_id"] != owner["id"] or not existing["name"].startswith("Sample"):
            print(f"Slug {SLUG!r} already belongs to a non-sample agent. Refusing to touch it.")
            return 2
        if not args.reset:
            print(f"Sample agent already exists: id {existing['id']} — {existing['name']}")
            print(f"Public link: /c/{SLUG}")
            print("Pass --reset to rebuild it.")
            return 0
        with db.tx() as conn:
            convs = [r["id"] for r in db.q("SELECT id FROM conversations WHERE agent_id=?",
                                           (existing["id"],))]
            for conv_id in convs:
                conn.execute("DELETE FROM messages WHERE conversation_id=?", (conv_id,))
            conn.execute("DELETE FROM records WHERE agent_id=?", (existing["id"],))
            conn.execute("DELETE FROM conversations WHERE agent_id=?", (existing["id"],))
            conn.execute("DELETE FROM broadcasts WHERE agent_id=?", (existing["id"],))
            conn.execute("DELETE FROM agents WHERE id=?", (existing["id"],))
        print(f"Removed previous sample agent {existing['id']}.")

    now = datetime.now(timezone.utc)
    with db.tx() as conn:
        agent_id = conn.execute(
            """INSERT INTO agents(owner_id, name, slug, brief, personality, opening_message,
               payment_link, disclose_ai, status, schema_json, logic_json, created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (owner["id"], NAME, SLUG,
             "Qualify photography enquiries for a Lagos studio: shoot type, date, location, "
             "people or looks, budget, and WhatsApp.",
             "You are Ada Studio's warm, observant assistant. You speak like a Lagos portrait "
             "photographer who has shot hundreds of family, brand, and wedding sessions. "
             "You are never pushy.",
             "Hi! I'm Ada Studio's assistant. What are you planning?",
             args.payment_link.strip(), 1, "live",
             json.dumps(SCHEMA, ensure_ascii=False), json.dumps(LOGIC, ensure_ascii=False),
             now.strftime("%Y-%m-%d %H:%M:%S")),
        ).lastrowid

        for index, row in enumerate(ROWS):
            stamp = (now - timedelta(minutes=11 * index)).strftime("%Y-%m-%d %H:%M:%S")
            conv_id = conn.execute(
                """INSERT INTO conversations(agent_id, session_token, respondent_name,
                   respondent_contact, status, summary, created_at, last_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (agent_id, secrets.token_urlsafe(24), row["name"], row["contact"],
                 row["status"], "", stamp, stamp),
            ).lastrowid
            for offset, (role, text) in enumerate(row["messages"]):
                conn.execute(
                    """INSERT INTO messages(conversation_id, role, text, created_at)
                       VALUES(?,?,?,?)""",
                    (conv_id, role, text,
                     (now - timedelta(minutes=11 * index,
                                      seconds=25 * (len(row["messages"]) - offset))
                      ).strftime("%Y-%m-%d %H:%M:%S")),
                )
            conn.execute(
                """INSERT INTO records(agent_id, conversation_id, data_json, computed_json,
                   computed_at, updated_at) VALUES(?,?,?,?,?,?)""",
                (agent_id, conv_id, json.dumps(row["data"], ensure_ascii=False),
                 json.dumps({"grade": row["grade"]}), stamp, stamp),
            )

    print(f"Seeded sample agent {agent_id}: {NAME}")
    print(f"Owner: {owner['username']} (id {owner['id']})")
    print(f"Public link: /c/{SLUG}")
    print(f"Payment link: {'set' if args.payment_link.strip() else 'empty — paste one in Setup'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
