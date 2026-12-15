"""Score a free or paid account using first-week successful calls."""
PERSONAL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"}


def business_email(email):
    user, _, domain = email.strip().lower().partition("@")
    return bool(user and "." in domain and "@" not in domain and domain not in PERSONAL)


def score_account(employees, emails, calls, active_users, plan):
    if employees >= 200:
        fit_score = 40
    elif employees >= 20:
        fit_score = 25
    elif employees >= 5:
        fit_score = 10
    else:
        fit_score = 0

    if any(business_email(email) for email in emails):
        fit_score += 10

    usage_score = 0
    if calls >= 100:
        usage_score += 30
    if active_users >= 2:
        usage_score += 10
    if calls >= 300:
        usage_score += 10

    total_score = fit_score + usage_score
    if plan != "free":
        reason = "not on free plan"
    elif calls < 100:
        reason = "below 100 calls"
    elif total_score < 70:
        reason = "below 70 points"
    else:
        reason = "qualified"
    return fit_score, usage_score, total_score, reason


if __name__ == "__main__":
    employees = 150
    email = "rahul@techflow.example"
    calls = 350
    active_users = 3
    plan = "free"
    fit, usage, total, reason = score_account(employees, [email], calls, active_users, plan)
    print("TechFlow Solutions |", employees, "employees |", email)
    print(calls, "successful calls |", active_users, "active users |", plan)
    print("Fit Score:", fit, "/ 50")
    print("Usage Score:", usage, "/ 50")
    print("Total Lead Score:", total, "/ 100")
    print("PQL decision:", reason)
