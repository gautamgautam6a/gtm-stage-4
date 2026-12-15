import sqlite3

db = sqlite3.connect("fake.db")

result = db.execute("""
    SELECT
        COUNT(*),
        MIN(calls),
        MAX(calls),
        ROUND(AVG(calls), 2)
    FROM calls_7d
""").fetchone()

print("Total customers:", result[0])
print("Minimum API calls:", result[1])
print("Maximum API calls:", result[2])
print("Average API calls:", result[3])

retention = db.execute("""
    SELECT
        COUNT(*),
        SUM(retained_d60),
        COUNT(*) - SUM(retained_d60),
        ROUND(AVG(retained_d60) * 100, 2)
    FROM accounts
""").fetchone()

print("\n--- Customer Retention Analysis ---")

print("Total customers:", retention[0])
print("Retained customers:", retention[1])
print("Inactive customers:", retention[2])
print("Retention rate:", retention[3], "%")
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

print("\n--- Customer Usage and Retention ---")

print("Account ID | API Calls | Retained")

for customer in customers:
    print(customer)

    usage_comparison = db.execute("""
    SELECT
        a.retained_d60,
        COUNT(*),
        ROUND(AVG(c.calls), 2)
    FROM calls_7d c
    JOIN accounts a
        ON c.account_id = a.account_id
    GROUP BY a.retained_d60
    ORDER BY a.retained_d60
""").fetchall()

print("\n--- Usage vs Retention ---")

for row in usage_comparison:
    print(row)
    threshold_analysis = db.execute("""
    SELECT
        CASE
            WHEN c.calls >= 100 THEN 'Reached'
            ELSE 'Missed'
        END AS threshold_status,

        COUNT(*) AS total_customers,

        SUM(a.retained_d60) AS retained_customers,

        ROUND(AVG(a.retained_d60) * 100, 2)
            AS retention_rate

    FROM calls_7d c

    JOIN accounts a
        ON c.account_id = a.account_id

    GROUP BY threshold_status

    ORDER BY threshold_status
""").fetchall()

print("\n--- 100 API Calls Threshold Analysis ---")

for row in threshold_analysis:
    print(row)
    threshold_comparison = db.execute("""
    WITH thresholds(threshold) AS (
        VALUES (10), (25), (50), (100), (150)
    )

    SELECT
        t.threshold,

        SUM(
            CASE
                WHEN c.calls >= t.threshold THEN 1
                ELSE 0
            END
        ) AS reached,

        ROUND(
            100.0 * AVG(
                CASE
                    WHEN c.calls >= t.threshold
                    THEN a.retained_d60
                END
            ), 2
        ) AS retention_reached,

        ROUND(
            100.0 * AVG(
                CASE
                    WHEN c.calls < t.threshold
                    THEN a.retained_d60
                END
            ), 2
        ) AS retention_missed

    FROM thresholds t

    CROSS JOIN calls_7d c

    JOIN accounts a
        ON a.account_id = c.account_id

    GROUP BY t.threshold

    ORDER BY t.threshold

""").fetchall()


print("\n--- Activation Threshold Comparison ---")

print("Threshold | Reached | Retention Reached | Retention Missed")

for row in threshold_comparison:
    print(row)
db.close()