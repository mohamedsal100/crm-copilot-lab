"""Create data/crm.db with fake customers, deals and interactions.

Dates are relative to today, so "follow-ups due today" always has results.
Run:  python data/seed_db.py
"""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "crm.db"
random.seed(7)
TODAY = date.today()


def d(offset_days: int) -> str:
    return (TODAY + timedelta(days=offset_days)).isoformat()


# All companies and people are fictional.
CUSTOMERS = [
    # company, contact, phone, industry, city, stage, owner, last_contact, next_followup, notes
    ("Nile Bites Foods", "Karim Adel", "01001234501", "FMCG", "Cairo", "negotiation", "Mohamed", d(-6), d(0), "Asked for 15% discount on annual plan"),
    ("Delta Pharma", "Mona Samir", "01001234502", "Pharma", "Mansoura", "proposal", "Sara", d(-3), d(0), "Waiting for IT approval"),
    ("Sakkara Logistics", "Hany Fawzy", "01001234503", "Logistics", "Giza", "lead", "Mohamed", d(-12), d(-2), "Came from Facebook ad"),
    ("Alex Marine Supplies", "Rania Lotfy", "01001234504", "Trading", "Alexandria", "won", "Omar", d(-20), d(30), "Renewal due next quarter"),
    ("Cairo Smart Clinics", "Dr. Tarek Nabil", "01001234505", "Healthcare", "Cairo", "negotiation", "Sara", d(-2), d(1), "Needs Arabic UI and WhatsApp integration"),
    ("Red Sea Resorts Group", "Nadia Kamal", "01001234506", "Hospitality", "Hurghada", "proposal", "Omar", d(-8), d(0), "Comparing us with a competitor"),
    ("Giza Steel Works", "Ashraf Hamdy", "01001234507", "Manufacturing", "6th of October", "lead", "Mohamed", d(-1), d(3), "Interested in sales-rep tracking app"),
    ("Upper Egypt Agro", "Mahmoud Saleh", "01001234508", "Agriculture", "Assiut", "lost", "Omar", d(-40), None, "Chose cheaper local vendor"),
    ("Zamalek Fashion House", "Yasmine Fathy", "01001234509", "Retail", "Cairo", "won", "Sara", d(-15), d(45), "Uses e-shop + CRM"),
    ("Suez Petro Services", "Waleed Mostafa", "01001234510", "Energy", "Suez", "proposal", "Mohamed", d(-4), d(-1), "Needs on-premise deployment"),
    ("Maadi Learning Center", "Heba Ramzy", "01001234511", "Education", "Cairo", "lead", "Sara", d(-9), d(0), "Asked about payment in installments"),
    ("Port Said Freight", "Sherif Gamal", "01001234512", "Logistics", "Port Said", "negotiation", "Omar", d(-5), d(2), "Wants 3-month free trial"),
    ("Heliopolis Dental", "Dr. Amira Zaki", "01001234513", "Healthcare", "Cairo", "won", "Mohamed", d(-30), d(60), "Happy customer, possible referral"),
    ("Tanta Textiles", "Ibrahim Shawky", "01001234514", "Manufacturing", "Tanta", "lead", "Omar", d(-3), d(4), "Owner prefers phone calls"),
    ("New Capital Realty", "Laila Mansour", "01001234515", "Real Estate", "New Capital", "proposal", "Sara", d(-7), d(0), "Big team, 40 sales reps"),
    ("Ismailia Fresh Market", "Ayman Saad", "01001234516", "Retail", "Ismailia", "negotiation", "Mohamed", d(-10), d(-3), "Follow-up overdue"),
    ("Fayoum Solar", "Dina Hosny", "01001234517", "Energy", "Fayoum", "lead", "Omar", d(-2), d(5), "Startup, small budget"),
    ("Luxor Heritage Tours", "Khaled Ezz", "01001234518", "Tourism", "Luxor", "lost", "Sara", d(-50), None, "Project postponed"),
    ("Damietta Furniture Co", "Samy Ragab", "01001234519", "Manufacturing", "Damietta", "proposal", "Mohamed", d(-6), d(1), "Needs inventory module too"),
    ("Sheikh Zayed Gyms", "Noha Farouk", "01001234520", "Fitness", "Sheikh Zayed", "won", "Omar", d(-25), d(20), "Asked for loyalty points feature"),
]

DEAL_TITLES = ["CRM annual license", "Sales-rep tracking app", "E-shop setup", "CRM + WhatsApp integration", "Custom reports module"]
CHANNELS = ["call", "whatsapp", "email", "meeting"]
STAGE_TO_DEAL = {"lead": "lead", "proposal": "proposal", "negotiation": "negotiation", "won": "won", "lost": "lost"}


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY, company TEXT, contact_name TEXT, phone TEXT,
            industry TEXT, city TEXT, stage TEXT, owner TEXT,
            last_contact TEXT, next_followup TEXT, notes TEXT
        );
        CREATE TABLE deals (
            id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
            title TEXT, value_egp REAL, stage TEXT, expected_close TEXT
        );
        CREATE TABLE interactions (
            id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
            date TEXT, channel TEXT, summary TEXT
        );
        """
    )
    cur.executemany(
        "INSERT INTO customers (company, contact_name, phone, industry, city, stage, owner, "
        "last_contact, next_followup, notes) VALUES (?,?,?,?,?,?,?,?,?,?)",
        CUSTOMERS,
    )

    deals, interactions = [], []
    for cid, c in enumerate(CUSTOMERS, start=1):
        for _ in range(random.choice([1, 1, 2])):
            value = random.choice([45_000, 80_000, 120_000, 180_000, 250_000, 400_000])
            close = d(random.randint(5, 60)) if c[5] not in ("won", "lost") else c[7]
            deals.append((cid, random.choice(DEAL_TITLES), value, STAGE_TO_DEAL[c[5]], close))
        for k in range(random.randint(2, 4)):
            when = (date.fromisoformat(c[7]) - timedelta(days=7 * k)).isoformat()
            text = c[9] if k == 0 else random.choice([
                "Intro call, explained the product",
                "Sent demo video and price list",
                "Asked about onboarding time",
                "Discussed number of users and licenses",
            ])
            interactions.append((cid, when, random.choice(CHANNELS), text))

    cur.executemany("INSERT INTO deals (customer_id, title, value_egp, stage, expected_close) VALUES (?,?,?,?,?)", deals)
    cur.executemany("INSERT INTO interactions (customer_id, date, channel, summary) VALUES (?,?,?,?)", interactions)
    con.commit()
    con.close()
    print(f"Created {DB_PATH} with {len(CUSTOMERS)} customers, {len(deals)} deals, {len(interactions)} interactions")


if __name__ == "__main__":
    main()
