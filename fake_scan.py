import random
import sqlite3

# Make the simulated data reproducible
random.seed(7)

# Connect to our database
db = sqlite3.connect("fake.db")

# Create our tables
db.executescript("""
CREATE TABLE IF NOT EXISTS calls_7d (
    account_id INTEGER PRIMARY KEY,
    calls INTEGER
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id INTEGER PRIMARY KEY,
    retained_d60 INTEGER
);
""")

# Clear previous simulated records before regenerating
db.execute("DELETE FROM calls_7d")
db.execute("DELETE FROM accounts")

# Generate 2,000 fake customer accounts
for acct in range(2000):

    # Generate successful API calls
    calls = int(random.expovariate(1 / 45))

    # Calculate retention probability
    p_retain = min(0.10 + 0.007 * calls, 0.70)

    # Determine whether the customer stayed
    retained = 1 if random.random() < p_retain else 0

    # Store API usage
    db.execute(
        "INSERT INTO calls_7d VALUES (?, ?)",
        (acct, calls)
    )

    # Store retention information
    db.execute(
        "INSERT INTO accounts VALUES (?, ?)",
        (acct, retained)
    )

# Save all changes
db.commit()

print("2,000 fake customer accounts generated successfully!")

# Verify the number of records
total_calls = db.execute(
    "SELECT COUNT(*) FROM calls_7d"
).fetchone()[0]

total_accounts = db.execute(
    "SELECT COUNT(*) FROM accounts"
).fetchone()[0]

print("Usage records:", total_calls)
print("Account records:", total_accounts)

# Display the first 10 customers
customers = db.execute("""
    SELECT
        c.account_id,
        c.calls,
        a.retained_d60
    FROM calls_7d c
    JOIN accounts a
    ON c.account_id = a.account_id
    ORDER BY c.account_id
    LIMIT 10
""").fetchall()

print("\nFirst 10 customers:")
print("Account ID | API Calls | Retained")

for customer in customers:
    print(customer)

db.close()