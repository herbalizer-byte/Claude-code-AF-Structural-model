"""
WENDI Database Seeding Script

Seeds PostgreSQL database with synthetic user data for testing and analysis.

Usage:
    python seed_database.py --users 200 --days 90 --neurotypical-ratio 0.30 --clear

Arguments:
    --users: Number of users to generate (default: 200)
    --days: Number of days of session history to generate (default: 90)
    --neurotypical-ratio: Proportion of neurotypical users 0.0-1.0 (default: 0.30)
    --clear: Clear existing data before seeding (optional flag)
    --db-host: Database host (default: localhost)
    --db-port: Database port (default: 5432)
    --db-name: Database name (default: wendi)
    --db-user: Database user (default: postgres)
    --db-password: Database password (default: postgres)

Examples:
    # Seed with 200 users, 30% neurotypical control group
    python seed_database.py --users 200 --days 90 --neurotypical-ratio 0.30 --clear

    # Seed with 500 users, 10% neurotypical (original default)
    python seed_database.py --users 500 --days 180 --neurotypical-ratio 0.10

    # Seed with 50% neurotypical for balanced study
    python seed_database.py --users 400 --neurotypical-ratio 0.50 --clear
"""

import argparse
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import sys

try:
    import psycopg2
    from psycopg2.extras import execute_values
except ImportError:
    print("ERROR: psycopg2 not installed. Install with: pip install psycopg2-binary")
    sys.exit(1)

from synthetic_users_generator import (
    WENDISyntheticUserGenerator,
    SyntheticUser,
    ADHDType
)


class WENDIDatabaseSeeder:
    """
    Seeds WENDI PostgreSQL database with synthetic user data.

    Handles creation of:
    - Users
    - Sessions
    - Financial profiles
    - Activity logs
    """

    def __init__(self, db_config: Dict[str, Any]):
        """
        Initialize database seeder.

        Args:
            db_config: Database connection configuration
        """
        self.db_config = db_config
        self.conn = None
        self.cursor = None

    def connect(self):
        """Establish database connection."""
        try:
            self.conn = psycopg2.connect(
                host=self.db_config['host'],
                port=self.db_config['port'],
                database=self.db_config['database'],
                user=self.db_config['user'],
                password=self.db_config['password']
            )
            self.cursor = self.conn.cursor()
            print(f"Connected to database: {self.db_config['database']} at {self.db_config['host']}")
        except psycopg2.Error as e:
            print(f"ERROR: Failed to connect to database: {e}")
            sys.exit(1)

    def disconnect(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        print("Database connection closed")

    def clear_data(self):
        """Clear existing synthetic data from database."""
        print("Clearing existing data...")
        tables = ['activity_logs', 'financial_profiles', 'sessions', 'users']

        try:
            for table in tables:
                self.cursor.execute(f"TRUNCATE TABLE {table} CASCADE")
                print(f"  Cleared table: {table}")
            self.conn.commit()
            print("Data cleared successfully")
        except psycopg2.Error as e:
            self.conn.rollback()
            print(f"ERROR: Failed to clear data: {e}")
            sys.exit(1)

    def seed_users(self, users: List[SyntheticUser]):
        """
        Insert synthetic users into database.

        Args:
            users: List of SyntheticUser instances to insert
        """
        print(f"Seeding {len(users)} users...")

        user_data = [
            (
                user.user_id,
                user.adhd_type.value,
                user.age,
                user.created_at,
                user.profile_data.get('symptom_severity', 'none'),
                user.profile_data.get('medication', False)
            )
            for user in users
        ]

        try:
            execute_values(
                self.cursor,
                """
                INSERT INTO users (user_id, adhd_type, age, created_at, symptom_severity, medication)
                VALUES %s
                """,
                user_data
            )
            self.conn.commit()
            print(f"  Inserted {len(users)} users")
        except psycopg2.Error as e:
            self.conn.rollback()
            print(f"ERROR: Failed to seed users: {e}")
            print("Creating users table if it doesn't exist...")
            self._create_tables()
            # Retry insert
            try:
                execute_values(
                    self.cursor,
                    """
                    INSERT INTO users (user_id, adhd_type, age, created_at, symptom_severity, medication)
                    VALUES %s
                    """,
                    user_data
                )
                self.conn.commit()
                print(f"  Inserted {len(users)} users")
            except psycopg2.Error as e2:
                self.conn.rollback()
                print(f"ERROR: Failed to seed users after creating tables: {e2}")

    def seed_sessions(self, users: List[SyntheticUser], days: int):
        """
        Generate and insert session data for users.

        Args:
            users: List of users to generate sessions for
            days: Number of days of history to generate
        """
        print(f"Generating {days} days of session history...")

        session_data = []
        session_id = 1

        for user in users:
            # Number of sessions varies by ADHD type
            if user.adhd_type == ADHDType.NEUROTYPICAL:
                sessions_per_day = random.uniform(0.3, 0.8)
            elif user.adhd_type == ADHDType.INATTENTIVE:
                sessions_per_day = random.uniform(0.5, 1.2)
            else:  # HYPERACTIVE_IMPULSIVE or COMBINED
                sessions_per_day = random.uniform(0.8, 2.0)

            total_sessions = int(days * sessions_per_day)

            for _ in range(total_sessions):
                session_start = user.created_at + timedelta(
                    days=random.randint(0, days),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                )
                duration_minutes = random.randint(5, 180)
                session_end = session_start + timedelta(minutes=duration_minutes)

                session_data.append((
                    f"session_{session_id:08d}",
                    user.user_id,
                    session_start,
                    session_end,
                    duration_minutes,
                    random.randint(0, 50)  # tasks_completed
                ))
                session_id += 1

        try:
            execute_values(
                self.cursor,
                """
                INSERT INTO sessions (session_id, user_id, start_time, end_time, duration_minutes, tasks_completed)
                VALUES %s
                """,
                session_data
            )
            self.conn.commit()
            print(f"  Inserted {len(session_data)} sessions")
        except psycopg2.Error as e:
            self.conn.rollback()
            print(f"ERROR: Failed to seed sessions: {e}")

    def seed_financial_profiles(self, users: List[SyntheticUser]):
        """
        Generate and insert financial profile data.

        Args:
            users: List of users to generate financial profiles for
        """
        print(f"Generating financial profiles...")

        profile_data = []
        for user in users:
            # Financial stress varies by ADHD type
            if user.adhd_type == ADHDType.NEUROTYPICAL:
                financial_stress = random.choice(['low', 'medium'])
            else:
                financial_stress = random.choices(
                    ['low', 'medium', 'high'],
                    weights=[0.2, 0.4, 0.4],
                    k=1
                )[0]

            profile_data.append((
                user.user_id,
                random.randint(20000, 150000),  # annual_income
                financial_stress,
                random.choice([True, False])  # has_budget
            ))

        try:
            execute_values(
                self.cursor,
                """
                INSERT INTO financial_profiles (user_id, annual_income, financial_stress, has_budget)
                VALUES %s
                """,
                profile_data
            )
            self.conn.commit()
            print(f"  Inserted {len(profile_data)} financial profiles")
        except psycopg2.Error as e:
            self.conn.rollback()
            print(f"ERROR: Failed to seed financial profiles: {e}")

    def _create_tables(self):
        """Create database tables if they don't exist."""
        print("Creating database tables...")

        tables = [
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id VARCHAR(50) PRIMARY KEY,
                adhd_type VARCHAR(50) NOT NULL,
                age INTEGER NOT NULL,
                created_at TIMESTAMP NOT NULL,
                symptom_severity VARCHAR(20),
                medication BOOLEAN DEFAULT FALSE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id VARCHAR(50) PRIMARY KEY,
                user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP NOT NULL,
                duration_minutes INTEGER NOT NULL,
                tasks_completed INTEGER DEFAULT 0
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS financial_profiles (
                user_id VARCHAR(50) PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
                annual_income INTEGER,
                financial_stress VARCHAR(20),
                has_budget BOOLEAN DEFAULT FALSE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS activity_logs (
                log_id SERIAL PRIMARY KEY,
                user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
                activity_type VARCHAR(50) NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                details JSONB
            )
            """
        ]

        try:
            for table_sql in tables:
                self.cursor.execute(table_sql)
            self.conn.commit()
            print("Tables created successfully")
        except psycopg2.Error as e:
            self.conn.rollback()
            print(f"ERROR: Failed to create tables: {e}")


def main():
    """CLI interface for database seeding."""
    parser = argparse.ArgumentParser(
        description="Seed WENDI database with synthetic user data for testing and analysis"
    )
    parser.add_argument(
        "--users",
        type=int,
        default=200,
        help="Number of users to generate (default: 200)"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=90,
        help="Number of days of session history to generate (default: 90)"
    )
    parser.add_argument(
        "--neurotypical-ratio",
        type=float,
        default=0.30,
        help="Proportion of neurotypical users, range 0.0 to 1.0 (default: 0.30 for analysis)"
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear existing data before seeding"
    )
    parser.add_argument(
        "--db-host",
        type=str,
        default="localhost",
        help="Database host (default: localhost)"
    )
    parser.add_argument(
        "--db-port",
        type=int,
        default=5432,
        help="Database port (default: 5432)"
    )
    parser.add_argument(
        "--db-name",
        type=str,
        default="wendi",
        help="Database name (default: wendi)"
    )
    parser.add_argument(
        "--db-user",
        type=str,
        default="postgres",
        help="Database user (default: postgres)"
    )
    parser.add_argument(
        "--db-password",
        type=str,
        default="postgres",
        help="Database password (default: postgres)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility (default: None)"
    )

    args = parser.parse_args()

    # Validate neurotypical ratio
    if args.neurotypical_ratio < 0.0 or args.neurotypical_ratio > 1.0:
        print(f"ERROR: --neurotypical-ratio must be between 0.0 and 1.0, got {args.neurotypical_ratio}")
        sys.exit(1)

    print("=" * 70)
    print("WENDI Database Seeding")
    print("=" * 70)
    print(f"Configuration:")
    print(f"  Users to generate: {args.users}")
    print(f"  Days of history: {args.days}")
    print(f"  Neurotypical ratio: {args.neurotypical_ratio:.2%}")
    print(f"  Clear existing data: {args.clear}")
    print(f"  Database: {args.db_name} at {args.db_host}:{args.db_port}")
    print("=" * 70)

    # Create synthetic user generator
    print("\nInitializing synthetic user generator...")
    generator = WENDISyntheticUserGenerator(
        neurotypical_ratio=args.neurotypical_ratio,
        seed=args.seed
    )

    # Generate users
    print(f"Generating {args.users} synthetic users...")
    users = generator.generate_users(args.users)

    # Display statistics
    stats = generator.get_distribution_stats(users)
    print(f"\nUser generation complete!")
    print(f"Distribution:")
    for adhd_type, data in stats['distribution'].items():
        print(f"  {adhd_type:25s}: {data['count']:4d} ({data['percentage']:5.2f}%)")

    # Database configuration
    db_config = {
        'host': args.db_host,
        'port': args.db_port,
        'database': args.db_name,
        'user': args.db_user,
        'password': args.db_password
    }

    # Seed database
    seeder = WENDIDatabaseSeeder(db_config)

    try:
        seeder.connect()

        if args.clear:
            seeder.clear_data()

        seeder.seed_users(users)
        seeder.seed_sessions(users, args.days)
        seeder.seed_financial_profiles(users)

        print("\n" + "=" * 70)
        print("Database seeding complete!")
        print("=" * 70)

    except Exception as e:
        print(f"\nERROR: Seeding failed: {e}")
        sys.exit(1)
    finally:
        seeder.disconnect()


if __name__ == "__main__":
    main()
