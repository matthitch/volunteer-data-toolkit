"""Generate a fake, messy nonprofit volunteer roster CSV for testing.

All names and emails are made up. Emails use the reserved example.org
and example.com domains, so they can never reach a real inbox.

The data is messy on purpose:
- Some people appear more than once (duplicates).
- Name casing is inconsistent ("ana", "ANA", "Ana").
- Some emails are invalid.
- Signup dates use several formats.
- Some phone numbers are blank.

Usage:
    python -m toolkit.make_sample
    python -m toolkit.make_sample --rows 500 --seed 7 --output data/roster.csv
"""

import argparse
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

DEFAULT_OUTPUT = Path("data") / "volunteer_roster_sample.csv"

FIRST_NAMES = [
    "Ana", "Ben", "Carla", "David", "Elena", "Frank", "Grace", "Hector",
    "Imani", "Jamal", "Kim", "Luis", "Maya", "Noah", "Olivia", "Priya",
    "Quinn", "Rosa", "Sam", "Tara", "Umar", "Vera", "Wes", "Yuki", "Zoe",
]
LAST_NAMES = [
    "Adams", "Brooks", "Chen", "Diaz", "Evans", "Foster", "Garcia", "Hughes",
    "Ito", "Johnson", "Khan", "Lopez", "Morgan", "Nguyen", "Okafor", "Patel",
    "Reyes", "Smith", "Turner", "Walker",
]
ROLES = ["Food Pantry", "Tutoring", "Events", "Outreach", "Warehouse"]
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d %b %Y", "%B %d, %Y"]

# Share of rows that get each kind of mess.
DUPLICATE_RATE = 0.10
BAD_EMAIL_RATE = 0.08
BLANK_PHONE_RATE = 0.15


def random_casing(text: str, rng: random.Random) -> str:
    """Return the text in a randomly chosen casing style."""
    return rng.choice([text, text.lower(), text.upper(), text.title()])


def make_bad_email(email: str, rng: random.Random) -> str:
    """Break a valid email in one of several common ways."""
    user, domain = email.split("@")
    return rng.choice([
        f"{user}{domain}",          # missing @
        f"{user}@",                 # missing domain
        f"{user}@@{domain}",        # double @
        f"{user} @{domain}",        # space inside
        f"{user}@{domain.split('.')[0]}",  # missing .org / .com
    ])


def make_person(rng: random.Random) -> dict[str, str]:
    """Create one clean fake person."""
    first = rng.choice(FIRST_NAMES)
    last = rng.choice(LAST_NAMES)
    number = rng.randint(1, 999)
    domain = rng.choice(["example.org", "example.com"])
    return {
        "first_name": first,
        "last_name": last,
        "email": f"{first.lower()}.{last.lower()}{number}@{domain}",
        "phone": f"555-{rng.randint(100, 999)}-{rng.randint(1000, 9999)}",
        "role": rng.choice(ROLES),
    }


def make_row(person: dict[str, str], rng: random.Random) -> dict[str, str]:
    """Turn a clean person into one messy roster row."""
    signup = date(2023, 1, 1) + timedelta(days=rng.randint(0, 700))
    row = {
        "first_name": random_casing(person["first_name"], rng),
        "last_name": random_casing(person["last_name"], rng),
        "email": person["email"],
        "phone": person["phone"],
        "signup_date": signup.strftime(rng.choice(DATE_FORMATS)),
        "role": person["role"],
        "hours_logged": str(rng.randint(0, 120)),
    }
    if rng.random() < BAD_EMAIL_RATE:
        row["email"] = make_bad_email(row["email"], rng)
    elif rng.random() < 0.3:
        row["email"] = row["email"].upper()
    if rng.random() < BLANK_PHONE_RATE:
        row["phone"] = ""
    return row


def make_roster(rows: int = 200, seed: int = 42) -> pd.DataFrame:
    """Build a messy roster with roughly `rows` rows.

    The same seed always gives the same data, so results are repeatable.
    """
    rng = random.Random(seed)
    unique_count = round(rows * (1 - DUPLICATE_RATE))
    people = [make_person(rng) for _ in range(unique_count)]

    # Pick some people to appear a second time.
    repeats = [rng.choice(people) for _ in range(rows - unique_count)]
    all_people = people + repeats
    rng.shuffle(all_people)

    records = [make_row(person, rng) for person in all_people]
    df = pd.DataFrame(records)
    df.insert(0, "volunteer_id", [f"V{n:04d}" for n in range(1, len(df) + 1)])
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a fake messy volunteer roster CSV.")
    parser.add_argument("--rows", type=int, default=200, help="Number of rows (default 200).")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default 42).")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Where to write the CSV.")
    args = parser.parse_args()

    df = make_roster(rows=args.rows, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"Wrote {len(df)} rows to {args.output}")


if __name__ == "__main__":
    main()
