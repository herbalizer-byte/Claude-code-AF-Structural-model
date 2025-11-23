"""
WENDI Synthetic User Data Generator
====================================

Generates realistic test users for WENDI platform testing and training.
Focuses on neurodivergent professional profiles with authentic focus patterns.

Author: Dr Tom Hockley, WENDI Project
Date: November 23, 2025
"""

import random
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum
import uuid


# ============================================================================
# ENUMS AND CONSTANTS
# ============================================================================

class ADHDType(Enum):
    """Focus presentation types (DSM 5 inspired)."""
    HYPERACTIVE_IMPULSIVE = "hyperactive-impulsive"
    INATTENTIVE = "inattentive"
    COMBINED = "combined"
    NEUROTYPICAL = "neurotypical"  # Control group


class WorkPattern(Enum):
    """Common work time preferences."""
    EARLY_BIRD = "early_bird"   # 5am to 1pm peak
    NIGHT_OWL = "night_owl"     # 8pm to 4am peak
    STANDARD = "standard"       # 9am to 5pm
    FRAGMENTED = "fragmented"   # Multiple short bursts


class CareerStage(Enum):
    """Academic or professional stage."""
    UNDERGRAD = "undergraduate"
    MASTERS = "masters"
    PHD = "phd"
    POSTDOC = "postdoc"
    EARLY_CAREER = "early_career"
    MID_CAREER = "mid_career"
    SENIOR = "senior"


class FinancialStyle(Enum):
    """Spending behaviour patterns."""
    CAREFUL = "careful"
    OCCASIONAL = "occasional"
    FREQUENT = "frequent"
    PROTECTION_MODE = "protected"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class ADHDProfile:
    """Cognitive profile characteristics."""
    type: ADHDType
    session_duration_avg: int  # minutes
    context_switches_per_hour: int
    hyperfocus_probability: float
    task_completion_rate: float
    rejection_sensitivity: float  # 0 to 1
    time_blindness_factor: float  # 0 to 1
    working_memory_score: int     # 1 to 10
    executive_function_score: int # 1 to 10


@dataclass
class ResearchProfile:
    """Academic or research characteristics."""
    field: str
    subfield: str
    career_stage: CareerStage
    institution: str
    location: str
    papers_per_year: int
    collaboration_frequency: int  # connections per month
    grant_writing_active: bool


@dataclass
class UsagePattern:
    """Platform usage characteristics."""
    work_pattern: WorkPattern
    avg_daily_sessions: int
    preferred_modules: List[str]
    voice_vs_text_ratio: float  # 0 means all text, 1 means all voice
    ai_interaction_style: str   # "collaborative", "directive", or "exploratory"
    notification_tolerance: str # "high", "medium", or "low"


@dataclass
class FinancialProfile:
    """Spending and budget characteristics."""
    financial_style: FinancialStyle
    monthly_budget: float
    impulsive_threshold: float  # amount that triggers review
    subscription_count: int
    avg_daily_spending: float
    savings_goal: float


@dataclass
class SyntheticUser:
    """Complete synthetic user profile."""
    user_id: str
    email: str
    name: str
    age: int
    timezone: str
    created_at: datetime
    adhd_profile: ADHDProfile
    research_profile: ResearchProfile
    usage_pattern: UsagePattern
    financial_profile: FinancialProfile
    flow_points: int
    achievements: List[str]
    metadata: Dict[str, Any]


# ============================================================================
# GENERATOR CLASS
# ============================================================================

class WENDISyntheticUserGenerator:
    """
    Generates realistic synthetic users for WENDI platform testing.
    """

    def __init__(self, seed: int = 42):
        """
        Initialise generator with consistent seed for reproducibility.

        Args:
            seed: Random seed for consistent generation.
        """
        random.seed(seed)

        # Research fields
        self.research_fields = {
            "Plant Genetics": ["Molecular Breeding", "Crop Resistance", "Gene Editing"],
            "Computational Biology": ["Bioinformatics", "Systems Biology", "Genomics"],
            "Climate Science": ["Atmospheric Physics", "Climate Modeling", "Carbon Cycling"],
            "Neuroscience": ["Cognitive Neuroscience", "Neuroplasticity", "Brain Imaging"],
            "Materials Engineering": ["Nanomaterials", "Biomaterials", "Smart Materials"],
            "Data Science": ["Machine Learning", "Statistical Analysis", "AI Ethics"],
            "Environmental Policy": ["Sustainability", "Conservation", "Climate Policy"],
            "Molecular Biology": ["Cell Biology", "Protein Engineering", "RNA Research"],
            "AI Research": ["Large Language Models", "Reinforcement Learning", "AI Safety"],
        }

        # Institutions
        self.institutions = [
            "University of Western Australia",
            "Australian National University",
            "University of Melbourne",
            "Stanford University",
            "MIT",
            "University of Cambridge",
            "ETH Zurich",
            "University of Tokyo",
            "National University of Singapore",
        ]

        # Locations and timezones
        self.locations = [
            ("Perth", "Australia/Perth"),
            ("Sydney", "Australia/Sydney"),
            ("Melbourne", "Australia/Melbourne"),
            ("Brisbane", "Australia/Brisbane"),
            ("Adelaide", "Australia/Adelaide"),
            ("Canberra", "Australia/Sydney"),
        ]

        # Names
        self.first_names = [
            "Emma", "Liam", "Olivia", "Noah", "Ava", "Ethan", "Sophia", "Mason",
            "Isabella", "James", "Mia", "Alexander", "Charlotte", "Benjamin",
            "Amelia", "Lucas", "Harper", "Henry", "Aria", "Owen", "Zoe", "Jack",
            "Lily", "Sebastian", "Grace", "Aiden", "Maya", "Samuel", "Chloe",
        ]

        self.last_names = [
            "Chen", "Smith", "Williams", "Patel", "Kim", "Garcia", "Rodriguez",
            "Martinez", "Anderson", "Taylor", "Thomas", "Lee", "White", "Harris",
            "Martin", "Thompson", "Moore", "Jackson", "Singh", "Nguyen", "Brown",
        ]

        # WENDI modules
        self.wendi_modules = [
            "Core Vision",
            "Research Network",
            "Cognitive Protocol",
            "Finance Neuro Layer",
            "Wearable Integration",
            "Morpheus",
            "AI Orchestration",
        ]

        # Achievements
        self.achievements = [
            "First Session Complete",
            "Week Streak",
            "Month Streak",
            "Hyperfocus Hero",
            "Paper Published",
            "Budget Master",
            "Early Bird",
            "Night Owl Champion",
            "Collaboration Star",
            "Mindfulness Milestone",
        ]

        # ADHD profile templates
        self.adhd_templates = {
            ADHDType.HYPERACTIVE_IMPULSIVE: ADHDProfile(
                type=ADHDType.HYPERACTIVE_IMPULSIVE,
                session_duration_avg=45,
                context_switches_per_hour=8,
                hyperfocus_probability=0.3,
                task_completion_rate=0.65,
                rejection_sensitivity=0.7,
                time_blindness_factor=0.6,
                working_memory_score=5,
                executive_function_score=4,
            ),
            ADHDType.INATTENTIVE: ADHDProfile(
                type=ADHDType.INATTENTIVE,
                session_duration_avg=90,
                context_switches_per_hour=12,
                hyperfocus_probability=0.5,
                task_completion_rate=0.55,
                rejection_sensitivity=0.8,
                time_blindness_factor=0.8,
                working_memory_score=4,
                executive_function_score=3,
            ),
            ADHDType.COMBINED: ADHDProfile(
                type=ADHDType.COMBINED,
                session_duration_avg=60,
                context_switches_per_hour=10,
                hyperfocus_probability=0.4,
                task_completion_rate=0.60,
                rejection_sensitivity=0.75,
                time_blindness_factor=0.7,
                working_memory_score=4,
                executive_function_score=4,
            ),
            ADHDType.NEUROTYPICAL: ADHDProfile(
                type=ADHDType.NEUROTYPICAL,
                session_duration_avg=120,
                context_switches_per_hour=4,
                hyperfocus_probability=0.15,
                task_completion_rate=0.85,
                rejection_sensitivity=0.3,
                time_blindness_factor=0.2,
                working_memory_score=7,
                executive_function_score=8,
            ),
        }

    def generate_user(self) -> SyntheticUser:
        """Generate a single synthetic user with realistic characteristics."""
        first_name = random.choice(self.first_names)
        last_name = random.choice(self.last_names)
        name = f"{first_name} {last_name}"
        email = f"{first_name.lower()}.{last_name.lower()}@{self._generate_email_domain()}"
        user_id = str(uuid.uuid4())

        career_stage = random.choice(list(CareerStage))
        age = self._generate_age_for_career_stage(career_stage)

        location, timezone = random.choice(self.locations)

        days_ago = random.randint(0, 180)
        created_at = datetime.now() - timedelta(days=days_ago)

        # Focus profile weighted toward neurodivergent users
        adhd_type = random.choices(
            list(ADHDType),
            weights=[0.25, 0.35, 0.30, 0.10],
            k=1,
        )[0]
        adhd_profile = self._generate_adhd_profile(adhd_type)

        field = random.choice(list(self.research_fields.keys()))
        subfield = random.choice(self.research_fields[field])
        institution = random.choice(self.institutions)

        research_profile = ResearchProfile(
            field=field,
            subfield=subfield,
            career_stage=career_stage,
            institution=institution,
            location=location,
            papers_per_year=self._generate_papers_per_year(career_stage),
            collaboration_frequency=random.randint(2, 15),
            grant_writing_active=random.choice([True, False]),
        )

        work_pattern = self._generate_work_pattern(adhd_type)
        preferred_modules = self._generate_preferred_modules(adhd_type, career_stage)

        usage_pattern = UsagePattern(
            work_pattern=work_pattern,
            avg_daily_sessions=random.randint(1, 5),
            preferred_modules=preferred_modules,
            voice_vs_text_ratio=random.uniform(0.3, 0.9),
            ai_interaction_style=random.choice(["collaborative", "directive", "exploratory"]),
            notification_tolerance=self._generate_notification_tolerance(adhd_type),
        )

        financial_style = self._generate_financial_style(adhd_type)
        monthly_budget = random.uniform(500, 5000)

        financial_profile = FinancialProfile(
            financial_style=financial_style,
            monthly_budget=monthly_budget,
            impulsive_threshold=self._generate_impulsive_threshold(financial_style),
            subscription_count=random.randint(3, 20),
            avg_daily_spending=monthly_budget / 30 * random.uniform(0.7, 1.3),
            savings_goal=monthly_budget * random.uniform(0.2, 0.5),
        )

        flow_points = random.randint(0, 10000)
        num_achievements = min(random.randint(1, 8), len(self.achievements))
        achievements = random.sample(self.achievements, num_achievements)

        metadata: Dict[str, Any] = {
            "onboarding_completed": random.choice([True, False]),
            "beta_tester": random.choice([True, False]),
            "referral_source": random.choice(
                ["research_network", "social_media", "word_of_mouth", "conference"]
            ),
            "language": "en",
            "accessibility_needs": self._generate_accessibility_needs(adhd_type),
        }

        return SyntheticUser(
            user_id=user_id,
            email=email,
            name=name,
            age=age,
            timezone=timezone,
            created_at=created_at,
            adhd_profile=adhd_profile,
            research_profile=research_profile,
            usage_pattern=usage_pattern,
            financial_profile=financial_profile,
            flow_points=flow_points,
            achievements=achievements,
            metadata=metadata,
        )

    def generate_batch(self, count: int = 100) -> List[SyntheticUser]:
        """Generate multiple synthetic users."""
        return [self.generate_user() for _ in range(count)]

    # ---------------------------------------------------------------------
    # Helper methods
    # ---------------------------------------------------------------------

    def _generate_email_domain(self) -> str:
        domains = [
            "uwa.edu.au", "research.edu.au", "gmail.com", "outlook.com",
            "protonmail.com", "university.edu", "lab.org",
        ]
        return random.choice(domains)

    def _generate_age_for_career_stage(self, stage: CareerStage) -> int:
        age_ranges = {
            CareerStage.UNDERGRAD: (18, 23),
            CareerStage.MASTERS: (22, 26),
            CareerStage.PHD: (24, 32),
            CareerStage.POSTDOC: (28, 35),
            CareerStage.EARLY_CAREER: (30, 40),
            CareerStage.MID_CAREER: (35, 50),
            CareerStage.SENIOR: (45, 70),
        }
        min_age, max_age = age_ranges[stage]
        return random.randint(min_age, max_age)

    def _generate_adhd_profile(self, adhd_type: ADHDType) -> ADHDProfile:
        template = self.adhd_templates[adhd_type]

        def clamp_01(value: float) -> float:
            return max(0.0, min(1.0, value))

        return ADHDProfile(
            type=adhd_type,
            session_duration_avg=int(template.session_duration_avg * random.uniform(0.8, 1.2)),
            context_switches_per_hour=int(
                template.context_switches_per_hour * random.uniform(0.8, 1.2)
            ),
            hyperfocus_probability=clamp_01(
                template.hyperfocus_probability * random.uniform(0.8, 1.2)
            ),
            task_completion_rate=clamp_01(
                template.task_completion_rate * random.uniform(0.8, 1.2)
            ),
            rejection_sensitivity=clamp_01(
                template.rejection_sensitivity * random.uniform(0.8, 1.2)
            ),
            time_blindness_factor=clamp_01(
                template.time_blindness_factor * random.uniform(0.8, 1.2)
            ),
            working_memory_score=max(
                1, min(10, int(template.working_memory_score * random.uniform(0.8, 1.2)))
            ),
            executive_function_score=max(
                1, min(10, int(template.executive_function_score * random.uniform(0.8, 1.2)))
            ),
        )

    def _generate_papers_per_year(self, career_stage: CareerStage) -> int:
        rates = {
            CareerStage.UNDERGRAD: 0,
            CareerStage.MASTERS: 1,
            CareerStage.PHD: 2,
            CareerStage.POSTDOC: 4,
            CareerStage.EARLY_CAREER: 3,
            CareerStage.MID_CAREER: 5,
            CareerStage.SENIOR: 8,
        }
        base_rate = rates[career_stage]
        return max(0, int(base_rate * random.uniform(0.5, 1.5)))

    def _generate_work_pattern(self, adhd_type: ADHDType) -> WorkPattern:
        if adhd_type == ADHDType.NEUROTYPICAL:
            weights = [0.2, 0.1, 0.6, 0.1]
        else:
            weights = [0.15, 0.35, 0.25, 0.25]
        return random.choices(list(WorkPattern), weights=weights, k=1)[0]

    def _generate_preferred_modules(
        self,
        adhd_type: ADHDType,
        career_stage: CareerStage,
    ) -> List[str]:
        modules = ["Core Vision"]
        available = self.wendi_modules[1:]

        if (
            career_stage
            in [CareerStage.PHD, CareerStage.POSTDOC, CareerStage.EARLY_CAREER]
            and "Research Network" in available
            and random.random() > 0.3
        ):
            modules.append("Research Network")
            available.remove("Research Network")

        if adhd_type != ADHDType.NEUROTYPICAL:
            if "Cognitive Protocol" in available and random.random() > 0.4:
                modules.append("Cognitive Protocol")
                available.remove("Cognitive Protocol")
            if "Finance Neuro Layer" in available and random.random() > 0.5:
                modules.append("Finance Neuro Layer")
                available.remove("Finance Neuro Layer")

        if available:
            num_additional = random.randint(1, min(2, len(available)))
            modules.extend(random.sample(available, num_additional))

        return modules

    def _generate_notification_tolerance(self, adhd_type: ADHDType) -> str:
        if adhd_type == ADHDType.NEUROTYPICAL:
            return random.choice(["medium", "high"])
        return random.choices(
            ["low", "medium", "high"],
            weights=[0.6, 0.3, 0.1],
            k=1,
        )[0]

    def _generate_financial_style(self, adhd_type: ADHDType) -> FinancialStyle:
        if adhd_type == ADHDType.HYPERACTIVE_IMPULSIVE:
            weights = [0.1, 0.3, 0.4, 0.2]
        elif adhd_type == ADHDType.COMBINED:
            weights = [0.15, 0.35, 0.35, 0.15]
        elif adhd_type == ADHDType.INATTENTIVE:
            weights = [0.2, 0.4, 0.3, 0.1]
        else:
            weights = [0.5, 0.3, 0.15, 0.05]
        return random.choices(list(FinancialStyle), weights=weights, k=1)[0]

    def _generate_impulsive_threshold(self, style: FinancialStyle) -> float:
        thresholds = {
            FinancialStyle.CAREFUL: random.uniform(100, 200),
            FinancialStyle.OCCASIONAL: random.uniform(50, 100),
            FinancialStyle.FREQUENT: random.uniform(20, 50),
            FinancialStyle.PROTECTION_MODE: random.uniform(10, 30),
        }
        return thresholds[style]

    def _generate_accessibility_needs(self, adhd_type: ADHDType) -> List[str]:
        if adhd_type == ADHDType.NEUROTYPICAL:
            return []
        possible_needs = [
            "reduced_motion",
            "high_contrast",
            "focus_mode",
            "break_reminders",
            "deadline_alerts",
            "dopamine_rewards",
        ]
        num_needs = random.randint(1, 3)
        return random.sample(possible_needs, num_needs)


# ============================================================================
# SESSION DATA GENERATOR
# ============================================================================

class SessionDataGenerator:
    """
    Generates realistic session and usage data for synthetic users.
    """

    def __init__(self, user: SyntheticUser):
        self.user = user
        random.seed(hash(user.user_id))

    def generate_sessions(self, days_of_history: int = 90) -> List[Dict[str, Any]]:
        sessions: List[Dict[str, Any]] = []

        end_date = datetime.now()
        start_date = max(
            self.user.created_at.replace(hour=0, minute=0, second=0, microsecond=0),
            end_date - timedelta(days=days_of_history),
        )

        current_date = start_date
        while current_date <= end_date:
            if random.random() < self._daily_session_probability():
                num_sessions = self._sessions_per_day()
                for _ in range(num_sessions):
                    sessions.append(self._generate_single_session(current_date))
            current_date += timedelta(days=1)

        return sessions

    def _daily_session_probability(self) -> float:
        base_prob = 0.7
        if self.user.flow_points > 5000:
            base_prob = 0.9
        elif self.user.flow_points > 2000:
            base_prob = 0.8
        return base_prob

    def _sessions_per_day(self) -> int:
        pattern = self.user.usage_pattern.work_pattern
        if pattern == WorkPattern.FRAGMENTED:
            return random.randint(3, 6)
        if pattern == WorkPattern.NIGHT_OWL:
            return random.randint(1, 3)
        return random.randint(1, 2)

    def _generate_single_session(self, date: datetime) -> Dict[str, Any]:
        start_time = self._generate_start_time(date)
        base_duration = self._generate_duration()
        duration = base_duration

        hyperfocus = random.random() < self.user.adhd_profile.hyperfocus_probability
        if hyperfocus:
            duration = int(duration * random.uniform(1.5, 3.0))

        end_time = start_time + timedelta(minutes=duration)
        activities = self._generate_activities(duration)

        num_switches = int(
            (duration / 60.0) * self.user.adhd_profile.context_switches_per_hour
        )

        base_completion = self.user.adhd_profile.task_completion_rate
        completion_rate = random.uniform(base_completion - 0.1, base_completion + 0.1)
        completion_rate = max(0.0, min(1.0, completion_rate))

        return {
            "session_id": str(uuid.uuid4()),
            "user_id": self.user.user_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_minutes": duration,
            "hyperfocus": hyperfocus,
            "context_switches": num_switches,
            "activities": activities,
            "completion_rate": completion_rate,
            "flow_points_earned": random.randint(10, 100),
            "voice_interactions": int(
                duration * self.user.usage_pattern.voice_vs_text_ratio / 10.0
            ),
        }

    def _generate_start_time(self, date: datetime) -> datetime:
        pattern = self.user.usage_pattern.work_pattern
        if pattern == WorkPattern.EARLY_BIRD:
            hour = random.randint(5, 9)
        elif pattern == WorkPattern.NIGHT_OWL:
            hour = random.randint(20, 23)
        elif pattern == WorkPattern.STANDARD:
            hour = random.randint(9, 17)
        else:
            hour = random.randint(6, 22)
        minute = random.randint(0, 59)
        return date.replace(hour=hour, minute=minute, second=0, microsecond=0)

    def _generate_duration(self) -> int:
        avg = self.user.adhd_profile.session_duration_avg
        return max(5, int(random.gauss(avg, avg * 0.3)))

    def _generate_activities(self, duration: int) -> List[str]:
        possible_activities = [
            "research_reading",
            "writing",
            "data_analysis",
            "email",
            "collaboration",
            "planning",
            "brainstorming",
            "coding",
            "literature_review",
        ]
        num_activities = max(1, duration // 20)
        return random.sample(possible_activities, min(num_activities, len(possible_activities)))


# ============================================================================
# EXPORT UTILITIES
# ============================================================================

def export_to_json(users: List[SyntheticUser], filename: str = "synthetic_users.json") -> None:
    users_data = []
    for user in users:
        user_dict = asdict(user)
        user_dict["adhd_profile"]["type"] = user.adhd_profile.type.value
        user_dict["research_profile"]["career_stage"] = user.research_profile.career_stage.value
        user_dict["usage_pattern"]["work_pattern"] = user.usage_pattern.work_pattern.value
        user_dict["financial_profile"]["financial_style"] = (
            user.financial_profile.financial_style.value
        )
        user_dict["created_at"] = user.created_at.isoformat()
        users_data.append(user_dict)

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(users_data, f, indent=2)

    print(f"Exported {len(users)} users to {filename}")


def export_to_csv(users: List[SyntheticUser], filename: str = "synthetic_users.csv") -> None:
    import csv

    if not users:
        print("No users to export")
        return

    rows: List[Dict[str, Any]] = []
    for user in users:
        rows.append(
            {
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email,
                "age": user.age,
                "timezone": user.timezone,
                "created_at": user.created_at.isoformat(),
                "adhd_type": user.adhd_profile.type.value,
                "career_stage": user.research_profile.career_stage.value,
                "field": user.research_profile.field,
                "institution": user.research_profile.institution,
                "work_pattern": user.usage_pattern.work_pattern.value,
                "financial_style": user.financial_profile.financial_style.value,
                "flow_points": user.flow_points,
                "num_achievements": len(user.achievements),
            }
        )

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Exported {len(users)} users to {filename}")


def generate_sql_inserts(users: List[SyntheticUser], filename: str = "synthetic_users.sql") -> None:
    with open(filename, "w", encoding="utf-8") as f:
        f.write("-- WENDI Synthetic Users SQL Insert Statements\n")
        f.write("-- Generated: " + datetime.now().isoformat() + "\n\n")

        for user in users:
            f.write(
                "INSERT INTO users (\n"
                "    user_id, email, name, age, timezone, created_at,\n"
                "    adhd_type, career_stage, research_field, institution,\n"
                "    flow_points\n"
                ") VALUES (\n"
                f"    '{user.user_id}',\n"
                f"    '{user.email}',\n"
                f"    '{user.name}',\n"
                f"    {user.age},\n"
                f"    '{user.timezone}',\n"
                f"    '{user.created_at.isoformat()}',\n"
                f"    '{user.adhd_profile.type.value}',\n"
                f"    '{user.research_profile.career_stage.value}',\n"
                f"    '{user.research_profile.field}',\n"
                f"    '{user.research_profile.institution}',\n"
                f"    {user.flow_points}\n"
                ");\n\n"
            )

    print(f"Generated SQL inserts in {filename}")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("WENDI Synthetic User Generator")
    print("=" * 60)

    generator = WENDISyntheticUserGenerator(seed=42)
    users = generator.generate_batch(count=100)

    print(f"\nGenerated {len(users)} synthetic users\n")

    sample = users[0]
    print("Sample User Profile:")
    print(f"Name: {sample.name}")
    print(f"Email: {sample.email}")
    print(f"Age: {sample.age}")
    print(f"Focus Type: {sample.adhd_profile.type.value}")
    print(f"Research Field: {sample.research_profile.field}")
    print(f"Career Stage: {sample.research_profile.career_stage.value}")
    print(f"Work Pattern: {sample.usage_pattern.work_pattern.value}")
    print(f"Flow Points: {sample.flow_points}")
    print(f"Achievements: {len(sample.achievements)}")

    print("\nExporting data...")
    export_to_json(users, "synthetic_users.json")
    export_to_csv(users, "synthetic_users.csv")
    generate_sql_inserts(users, "synthetic_users.sql")

    print("\nGenerating session history for first 10 users...")
    all_sessions: List[Dict[str, Any]] = []
    for user in users[:10]:
        session_gen = SessionDataGenerator(user)
        sessions = session_gen.generate_sessions(days_of_history=90)
        all_sessions.extend(sessions)

    with open("synthetic_sessions.json", "w", encoding="utf-8") as f:
        json.dump(all_sessions, f, indent=2)

    print(f"Generated {len(all_sessions)} session records")

    print("\nData generation complete")
    print("\nGenerated files:")
    print("  synthetic_users.json (full user data)")
    print("  synthetic_users.csv (flattened user data)")
    print("  synthetic_users.sql (database insert statements)")
    print("  synthetic_sessions.json (session history for 10 users)")
    print("\n" + "=" * 60)
