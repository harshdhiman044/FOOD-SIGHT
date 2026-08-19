"""
Seed command — creates realistic synthetic data for Food-Sight demo.
Run: python manage.py seed
Creates/resets all establishments, reviews, inspections, violations, and
a default inspector user (admin / inspector123).
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import random

from dashboard.models import Establishment, Review, InspectionReport, Violation
from dashboard.analysis import analyze_review_complaints, compute_inspection_risk


ESTABLISHMENTS = [
    # (name, location, registration, base_review_risk, base_insp_risk, days_since_insp)
    ("The Salty Spitoon",      "Downtown",         "Registered",   82, 78, 15),
    ("Krabby Patty Diner",     "Ocean Ave",        "Registered",   18, 22, 45),
    ("Chum Bucket",            "Industrial Park",  "Unregistered", 95, 90, 400),
    ("Central Perk",           "West Village",     "Registered",   25, 30, 90),
    ("Los Pollos Hermanos",    "South Valley",     "Registered",   10, 12, 30),
    ("Mac's Tavern",           "South Philly",     "Pending",      72, 68, 220),
    ("Monk's Diner",           "Upper West Side",  "Registered",   45, 42, 110),
    ("Luigi's Pizza Palace",   "Little Italy",     "Registered",   52, 65, 75),
    ("Taco Town Express",      "East Side",        "Pending",      63, 58, 190),
    ("Burger Joint",           "Midtown",          "Registered",   28, 18, 60),
    ("Sushi Spot",             "Downtown",         "Registered",    8, 5,  20),
    ("Vegan Bites",            "Uptown",           "Registered",    5, 3,  14),
    ("Steakhouse 54",          "Financial District","Registered",  22, 28, 85),
    ("Noodle Bar",             "Chinatown",        "Unregistered", 85, 88, 350),
    ("Cafe Mocha",             "University Area",  "Registered",   15, 18, 55),
    ("Greasy Spoon",           "Route 66",         "Registered",   75, 82, 160),
    ("Pancake House",          "Suburbs",          "Pending",      44, 40, 200),
    ("BBQ Pit Masters",        "South Side",       "Registered",   58, 62, 95),
    ("Salad Station",          "Business Park",    "Registered",    8, 10, 40),
    ("Seafood Shack",          "Pier 39",          "Unregistered", 92, 87, 500),
]

# Review templates per risk level
NEGATIVE_REVIEWS = [
    "Found cockroaches near the counter. Never coming back.",
    "Got food poisoning after eating here. Stomach issues for two days.",
    "The kitchen was visibly dirty. Staff not wearing gloves.",
    "Noticed pest traps everywhere — that says it all.",
    "The food smelled stale and tasted off. I think it was expired.",
    "There were flies hovering over the food. Absolutely disgusting.",
    "Reported a rat sighting near the back. Staff didn't even care.",
    "My burger had a foreign object in it. Definitely a contamination issue.",
    "The restrooms were filthy — no soap in the dispenser.",
    "Observed mold on the bread they served me.",
]
NEUTRAL_REVIEWS = [
    "Average food, nothing special. The place was okay I guess.",
    "Service was slow but the food was edible. Slightly concerned about hygiene.",
    "It was alright but I noticed the surfaces weren't very clean.",
    "Decent prices but food quality could be better.",
    "The food was lukewarm when served — temperature issues perhaps.",
]
POSITIVE_REVIEWS = [
    "Amazing food and impeccable hygiene standards. Very clean kitchen visible from the counter.",
    "Best meal I've had this month. The staff were friendly and professional.",
    "Spotlessly clean, fresh food, highly recommend!",
    "Fast service and everything tasted fresh. Will definitely return.",
    "Five stars! Great experience — clearly takes food safety seriously.",
]

# Violation templates per severity
CRITICAL_VIOLATIONS = [
    "Evidence of rodent activity observed — droppings found in dry goods storage area.",
    "Live cockroach infestation detected in kitchen and food preparation zone.",
    "Severe cross-contamination risk: raw poultry stored above ready-to-eat foods.",
    "Mold growth detected on food contact surfaces including cutting boards.",
    "Food poisoning illness reports linked to this establishment in the past 30 days.",
    "Sewage backup detected near food preparation area — health hazard.",
]
MAJOR_VIOLATIONS = [
    "Multiple food items found past their use-by date in the refrigerator.",
    "Refrigeration unit not maintaining safe temperature — recorded at 12°C (should be ≤4°C).",
    "Hot-holding equipment failing — food held below safe 60°C minimum.",
    "Staff observed not washing hands between handling raw and cooked food.",
    "No valid operating permit displayed on premises.",
    "Inadequate handwashing station — no soap available.",
    "Raw meat stored without proper covering in walk-in cooler.",
]
MINOR_VIOLATIONS = [
    "Food storage containers not properly labeled with contents and date.",
    "Minor surface damage on kitchen countertop — potential bacterial harborage.",
    "Pest control log not up to date — last entry over 90 days ago.",
    "Cleaning schedule records incomplete for the past month.",
    "Grease buildup observed on hood filters — requires cleaning.",
    "Improper storage of cleaning chemicals near food preparation area.",
]

INSPECTORS = [
    "Dr. Sarah Chen",
    "Inspector James Okafor",
    "Priya Nair, EHO",
    "Thomas Barker",
    "Maria Santos, PhD",
]


class Command(BaseCommand):
    help = 'Seeds the database with realistic Food-Sight demo data.'

    def handle(self, *args, **kwargs):
        self.stdout.write("Clearing existing data...")
        Establishment.objects.all().delete()

        # Create/update inspector user
        user, created = User.objects.get_or_create(username='admin')
        user.set_password('inspector123')
        user.first_name = 'Food Safety'
        user.last_name = 'Inspector'
        user.is_staff = True
        user.save()
        if created:
            self.stdout.write(self.style.SUCCESS("Created inspector user: admin / inspector123"))
        else:
            self.stdout.write("Updated inspector user: admin / inspector123")

        today = timezone.now().date()

        for name, loc, reg, rev_risk, insp_risk, days_ago in ESTABLISHMENTS:
            last_insp_date = today - timedelta(days=days_ago)

            est = Establishment(
                name=name,
                location=loc,
                registration_status=reg,
                review_risk_score=rev_risk,
                inspection_risk_score=insp_risk,
                last_inspection_date=last_insp_date,
            )

            # Compute priority score using the model method
            est.priority_score = est.compute_priority_score()
            est.save()

            # --- Create Reviews ---
            num_reviews = random.randint(4, 10)
            for i in range(num_reviews):
                if rev_risk >= 70:
                    content = random.choice(NEGATIVE_REVIEWS)
                    sentiment = 'Negative'
                elif rev_risk >= 40:
                    r = random.random()
                    if r < 0.5:
                        content = random.choice(NEGATIVE_REVIEWS)
                        sentiment = 'Negative'
                    elif r < 0.75:
                        content = random.choice(NEUTRAL_REVIEWS)
                        sentiment = 'Neutral'
                    else:
                        content = random.choice(POSITIVE_REVIEWS)
                        sentiment = 'Positive'
                else:
                    if random.random() < 0.15:
                        content = random.choice(NEUTRAL_REVIEWS)
                        sentiment = 'Neutral'
                    else:
                        content = random.choice(POSITIVE_REVIEWS)
                        sentiment = 'Positive'

                complaints = analyze_review_complaints(content)
                Review.objects.create(
                    establishment=est,
                    date=today - timedelta(days=random.randint(1, 90)),
                    sentiment=sentiment,
                    content=content,
                    complaints_detected=', '.join(complaints),
                )

            # --- Create Inspection Reports ---
            num_reports = random.randint(1, 3)
            for j in range(num_reports):
                report_date = last_insp_date - timedelta(days=j * random.randint(90, 200))
                report = InspectionReport.objects.create(
                    establishment=est,
                    date=report_date,
                    inspector_name=random.choice(INSPECTORS),
                    notes="",
                )

                # Create violations based on risk level
                if insp_risk >= 70:
                    n_crit = random.randint(1, 3)
                    n_maj  = random.randint(1, 3)
                    n_min  = random.randint(0, 2)
                elif insp_risk >= 40:
                    n_crit = random.randint(0, 1)
                    n_maj  = random.randint(1, 3)
                    n_min  = random.randint(1, 3)
                else:
                    n_crit = 0
                    n_maj  = random.randint(0, 1)
                    n_min  = random.randint(0, 2)

                for _ in range(n_crit):
                    Violation.objects.create(
                        report=report, severity='Critical',
                        description=random.choice(CRITICAL_VIOLATIONS)
                    )
                for _ in range(n_maj):
                    Violation.objects.create(
                        report=report, severity='Major',
                        description=random.choice(MAJOR_VIOLATIONS)
                    )
                for _ in range(n_min):
                    Violation.objects.create(
                        report=report, severity='Minor',
                        description=random.choice(MINOR_VIOLATIONS)
                    )

            self.stdout.write(f"  [OK] {name} -- Priority {est.priority_score} ({est.get_risk_level()})")

        self.stdout.write(self.style.SUCCESS(
            f"\nSeeded {len(ESTABLISHMENTS)} establishments.\n"
            f"Login at /login/ with: admin / inspector123"
        ))
