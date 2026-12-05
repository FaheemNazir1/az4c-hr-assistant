"""Held-out questions, written after the first version scored 100% on my_questions.py, to find what it cannot do.
RESEARCH.md reports the score of the FIRST run on this set, and the score after general fixes.
"""
from __future__ import annotations

from .my_questions import q


def questions(v: dict) -> list[dict]:
    covered = [
        q("holdout", "What are the weekly working hours?", "2.1", v["weekly_hours"]),
        q("holdout", "I forgot to mark attendance. How long do I have to fix it myself?", "2.2", v["att_fix"]),
        q("holdout", "If I work on a Sunday, how soon must I use the comp off?", "2.4", v["compoff_days"]),
        q("holdout", "How early should I apply for a long planned vacation?", "3.2", v["leave_notice"]),
        q("holdout", "Can casual leave and earned leave be clubbed together?", "3.3", "cannot be combined"),
        q("holdout", "How many weeks of maternity leave will I get for my first child?", "4.4", v["maternity"]),
        q("holdout", "For how long can I work from another city in a year?", "5.4", v["other_city_days"]),
        q("holdout", "Will the company reimburse a chair for my home office?", "5.5", v["chair"]),
        q("holdout", "How far in advance should flights and hotels be booked?", "6.1", v["travel_notice"]),
        q("holdout", "What is the per diem when I travel abroad?", "6.3", v["intl_da"]),
        q("holdout", "What do I get per kilometre for using my bike?", "6.5", v["bike_rate"]),
        q("holdout", "Below what amount do I not need a receipt?", "7.2", v["receipt_min"]),
        q("holdout", "What can I spend per head when taking a client to dinner?", "7.3", v["meal_limit"]),
        q("holdout", "Is there a budget for certification exams?", "7.5", v["learning"]),
        q("holdout", "What is the budget for team outings?", "7.6", v["team_event"]),
        q("holdout", "Can I buy out my notice period?", "8.2", "basic salary"),
        q("holdout", "How much RAM does a standard laptop have?", "9.1", v["ram"]),
        q("holdout", "How often must I change my password?", "9.6", v["pwd_days"]),
        q("holdout", "At what age is the health check-up free?", "11.5", v["checkup_age"]),
        q("holdout", "How many free counselling sessions are there?", "11.6", v["eap_sessions"]),
        q("holdout", "Can I do freelance work on weekends?", "12.2", "approval"),
        q("holdout", "Are jeans allowed in the office?", "12.4", "fridays"),
        q("holdout", "In which month are appraisals done?", "13.2", v["appraisal_month"].lower()),
        q("holdout", "What date is salary credited?", "17.1", "last working day"),
        q("holdout", "What percentage of fixed pay is basic salary?", "17.2", v["basic_pct"]),
        q("holdout", "How much PF does the company contribute?", "17.3", v["pf_pct"]),
        q("holdout", "How many hours of training should I complete every year?", "18.1", v["training_hours"]),
        q("holdout", "When can I apply for an internal transfer?", "18.3", v["ijp_months"]),
        q("holdout", "I need a salary certificate. How long does HR take?", "23.3", v["letter_days"]),
        q("holdout", "Do I have to pay back the joining bonus if I leave early?", "22.4", v["join_bonus_months"]),
        q("holdout", "How long do client site postings need to be for the deputation allowance?", "21.1",
          v["deputation_days"]),
        q("holdout", "What is the hotel limit for grade G4 in Bengaluru?", "6.2",
          v["hotel_g4"] * (100 + v["city_uplift"]) // 100),
        q("holdout", "If my laptop repair costs ₹8,000 and it was my carelessness, what is my share?", "9.3",
          8000 * v["damage_pct"] // 100),
        q("holdout", "How much notice for a floating holiday, and how many can I pick?", "10.2",
          v["float_notice"], v["floating"]),
        q("holdout", "What is the sick leave balance per year and when is a certificate needed?", "4.3",
          v["sick"], v["sick_cert"]),
    ]
    not_covered = [
        "What is the policy on working from a coworking space paid by the company?",
        "Do we get free shuttle service?",
        "How many days of study leave can I take?",
        "Does the company reimburse my children's school fees?",
        "Is there a retention bonus?",
        "Can I smoke in the office?",
        "What is the dental cover?",
        "Will the company sponsor my MBA?",
        "How much is the overtime pay per hour?",
        "Can I encash my casual leave for a vacation to Goa?",
        "What is the policy on moonlighting for a competitor's salary?",
        "Who is the CEO of the company?",
    ]
    # casual leave encashment IS answered by 4.1 ("cannot be carried forward or encashed")
    covered.append(q("holdout", not_covered.pop(9), "4.1", "cannot be carried forward or encashed"))
    not_covered.remove("What is the policy on moonlighting for a competitor's salary?")  # 12.2 partly covers it
    return covered + [q("holdout-not-covered", text, None) for text in not_covered]
