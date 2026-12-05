"""Final check: written after the main tuning and first run unchanged (72.7% right fact). Small general synonym and
filler-word fixes were made after that run, so only the first-run score counts as unseen."""
from __future__ import annotations

from .my_questions import q


def questions(v: dict) -> list[dict]:
    covered = [
        q("final", "When do core hours finish?", "2.1", v["core_end"]),
        q("final", "What happens if I am late too often?", "2.3", v["late_count"]),
        q("final", "What allowance do night shift workers receive?", "2.5", v["night_allowance"]),
        q("final", "Within how many days should my manager respond to a leave request?", "3.2", "two"),
        q("final", "What if I fall sick during my earned leave?", "3.4", "sick leave"),
        q("final", "How many casual leaves can I take in one go?", "4.1", v["casual_run"]),
        q("final", "Do unused sick days get paid out?", "4.3", "never"),
        q("final", "My grandmother died. How much leave is there?", "4.6", "one day"),
        q("final", "Can I take earned leave while serving notice?", "4.9", "cannot"),
        q("final", "Which day is everyone expected in the office?", "5.1", v["anchor"].lower()),
        q("final", "For how many weeks can I work remotely during a family emergency?", "5.2", v["remote_weeks"]),
        q("final", "Can I work from outside India for a month?", "5.4", "not allowed"),
        q("final", "Which train class can I book?", "6.4", "ac 2-tier"),
        q("final", "After how long are approved expense claims paid?", "7.1", v["reimb_days"]),
        q("final", "Is alcohol reimbursed at client dinners?", "7.3", "not reimbursed"),
        q("final", "How soon is the full and final settlement paid?", "8.3", v["fnf_days"]),
        q("final", "What must I return on my last day?", "8.4", "laptop"),
        q("final", "Can I use my personal laptop for client work?", "9.4", "never"),
        q("final", "Can I purchase my old laptop, and at what price?", "9.5", v["buyback_pct"]),
        q("final", "How many sick days a year do interns and staff get?", "4.3", v["sick"]),
        q("final", "Am I allowed to accept gift cards?", "12.1", "never"),
        q("final", "Where do I report sexual harassment?", "12.3", "internal committee"),
        q("final", "Can probation be extended?", "13.1", v["prob_ext"]),
        q("final", "When is the referral reward paid?", "13.3", v["referral_months"]),
        q("final", "How many fire drills happen each year?", "14.1", v["fire_drills"]),
        q("final", "When are payslips available?", "17.1", "second working day"),
        q("final", "By when do I submit investment proofs?", "17.4", "31 january"),
        q("final", "What does it cost to replace a lost ID card?", "19.1", v["card_fee"]),
        q("final", "What time does the office building close?", "19.3", "22:00"),
        q("final", "How long do I have to update my address after moving?", "23.1", "seven days"),
        q("final", "What is the daily allowance for grade G4?", "6.2", v["da_g4"]),
        q("final", "What would a two-wheeler trip of 40 km pay me?", "6.5", 40 * v["bike_rate"]),
    ]
    not_covered = [
        "Do we get meal vouchers?",
        "What is the work visa sponsorship process for moving to the US office?",
        "Is there a nap room?",
        "How much is the bonus for working on a client project in another country?",
        "Can I get a loan against my provident fund from the company?",
        "What is the policy on dating a colleague?",
        "Are tattoos permitted?",
        "How many days of leave do I get to vote?",
        "Does the company match charity donations?",
        "What is the salary for a G2 employee?",
    ]
    return covered + [q("final-not-covered", text, None) for text in not_covered]
