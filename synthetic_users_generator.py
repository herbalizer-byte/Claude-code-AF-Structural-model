"""
WENDI Synthetic User Generator

Generates synthetic user profiles for the WENDI system with configurable ADHD type distributions.
The generator supports configurable neurotypical ratio via neurotypical_ratio parameter or
CLI flag --neurotypical-ratio.

ADHD Types:
- Hyperactive-Impulsive
- Inattentive
- Combined
- Neurotypical (control group)

Usage:
    python synthetic_users_generator.py --users 100 --neurotypical-ratio 0.10
"""

import random
import argparse
from enum import Enum
from typing import Dict, List, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta


class ADHDType(Enum):
    """ADHD type classification for synthetic users."""
    HYPERACTIVE_IMPULSIVE = "hyperactive_impulsive"
    INATTENTIVE = "inattentive"
    COMBINED = "combined"
    NEUROTYPICAL = "neurotypical"


@dataclass
class SyntheticUser:
    """Represents a synthetic user profile."""
    user_id: str
    adhd_type: ADHDType
    age: int
    created_at: datetime
    profile_data: Dict[str, Any] = field(default_factory=dict)


class WENDISyntheticUserGenerator:
    """
    Generator for creating synthetic WENDI user profiles with configurable ADHD type distributions.

    The generator maintains relative proportions among ADHD subtypes while allowing the overall
    neurotypical (control group) ratio to be configured.

    Args:
        neurotypical_ratio: Proportion of neurotypical users (0.0 to 1.0), default 0.10
        seed: Random seed for reproducibility, default None

    Base ADHD proportions (when neurotypical_ratio = 0.10):
        - Hyperactive-Impulsive: 0.25
        - Inattentive: 0.35
        - Combined: 0.30
        - Neurotypical: 0.10
    """

    def __init__(self, neurotypical_ratio: float = 0.10, seed: int = None):
        """
        Initialize the synthetic user generator.

        Args:
            neurotypical_ratio: Proportion of neurotypical users (0.0 to 1.0)
            seed: Random seed for reproducibility

        Raises:
            ValueError: If neurotypical_ratio is not between 0.0 and 1.0
        """
        if neurotypical_ratio < 0.0 or neurotypical_ratio > 1.0:
            raise ValueError(
                f"neurotypical_ratio must be between 0.0 and 1.0, got {neurotypical_ratio}"
            )

        self.neurotypical_ratio = neurotypical_ratio
        self.seed = seed
        if seed is not None:
            random.seed(seed)

        self.users_generated = 0

    def _get_adhd_type_weights(self) -> List[float]:
        """
        Calculate ADHD type weights based on configured neurotypical ratio.

        Preserves relative proportions among ADHD subtypes while scaling the total
        ADHD proportion to (1 - neurotypical_ratio).

        Base ADHD proportions:
            - Hyperactive-Impulsive: 0.25
            - Inattentive: 0.35
            - Combined: 0.30

        Returns:
            List of weights [hyperactive, inattentive, combined, neurotypical]
        """
        neuro = self.neurotypical_ratio
        adhd_total = max(0.0, min(1.0, 1.0 - neuro))

        # Base proportions for ADHD subtypes
        base = [0.25, 0.35, 0.30]
        base_sum = sum(base)

        # Scale ADHD proportions to fill (1 - neurotypical_ratio)
        scaled = [adhd_total * (b / base_sum) for b in base]

        return [scaled[0], scaled[1], scaled[2], neuro]

    def generate_user(self) -> SyntheticUser:
        """
        Generate a single synthetic user with randomized ADHD type and profile.

        Returns:
            SyntheticUser instance with populated fields
        """
        # Select ADHD type based on configured weights
        adhd_types = [
            ADHDType.HYPERACTIVE_IMPULSIVE,
            ADHDType.INATTENTIVE,
            ADHDType.COMBINED,
            ADHDType.NEUROTYPICAL
        ]
        weights = self._get_adhd_type_weights()
        adhd_type = random.choices(adhd_types, weights=weights, k=1)[0]

        # Generate user profile
        self.users_generated += 1
        user_id = f"user_{self.users_generated:06d}"
        age = random.randint(18, 65)
        created_at = datetime.now() - timedelta(days=random.randint(0, 365))

        # Create profile data based on ADHD type
        profile_data = {
            "adhd_type": adhd_type.value,
            "age": age,
            "symptom_severity": self._generate_symptom_severity(adhd_type),
            "medication": random.choice([True, False]) if adhd_type != ADHDType.NEUROTYPICAL else False,
        }

        return SyntheticUser(
            user_id=user_id,
            adhd_type=adhd_type,
            age=age,
            created_at=created_at,
            profile_data=profile_data
        )

    def _generate_symptom_severity(self, adhd_type: ADHDType) -> str:
        """Generate symptom severity based on ADHD type."""
        if adhd_type == ADHDType.NEUROTYPICAL:
            return "none"

        severities = ["mild", "moderate", "severe"]
        weights = [0.3, 0.5, 0.2]
        return random.choices(severities, weights=weights, k=1)[0]

    def generate_users(self, count: int) -> List[SyntheticUser]:
        """
        Generate multiple synthetic users.

        Args:
            count: Number of users to generate

        Returns:
            List of SyntheticUser instances
        """
        return [self.generate_user() for _ in range(count)]

    def get_distribution_stats(self, users: List[SyntheticUser]) -> Dict[str, Any]:
        """
        Calculate distribution statistics for generated users.

        Args:
            users: List of generated users

        Returns:
            Dictionary with distribution statistics
        """
        total = len(users)
        if total == 0:
            return {}

        type_counts = {adhd_type: 0 for adhd_type in ADHDType}
        for user in users:
            type_counts[user.adhd_type] += 1

        return {
            "total_users": total,
            "distribution": {
                adhd_type.value: {
                    "count": count,
                    "percentage": (count / total) * 100
                }
                for adhd_type, count in type_counts.items()
            },
            "configured_neurotypical_ratio": self.neurotypical_ratio,
            "actual_neurotypical_ratio": type_counts[ADHDType.NEUROTYPICAL] / total
        }


def main():
    """CLI interface for generating synthetic users."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic WENDI user profiles with configurable ADHD type distributions"
    )
    parser.add_argument(
        "--users",
        type=int,
        default=100,
        help="Number of users to generate (default: 100)"
    )
    parser.add_argument(
        "--neurotypical-ratio",
        type=float,
        default=0.10,
        help="Proportion of neurotypical users, range 0.0 to 1.0 (default: 0.10)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility (default: None)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed statistics"
    )

    args = parser.parse_args()

    # Validate neurotypical ratio
    if args.neurotypical_ratio < 0.0 or args.neurotypical_ratio > 1.0:
        raise ValueError(
            f"--neurotypical-ratio must be between 0.0 and 1.0, got {args.neurotypical_ratio}"
        )

    # Create generator
    generator = WENDISyntheticUserGenerator(
        neurotypical_ratio=args.neurotypical_ratio,
        seed=args.seed
    )

    # Generate users
    print(f"Generating {args.users} synthetic users with neurotypical ratio {args.neurotypical_ratio}...")
    users = generator.generate_users(args.users)

    # Display statistics
    stats = generator.get_distribution_stats(users)
    print(f"\nGeneration complete!")
    print(f"Total users: {stats['total_users']}")
    print(f"Configured neurotypical ratio: {stats['configured_neurotypical_ratio']:.2%}")
    print(f"Actual neurotypical ratio: {stats['actual_neurotypical_ratio']:.2%}")
    print("\nDistribution:")
    for adhd_type, data in stats['distribution'].items():
        print(f"  {adhd_type:25s}: {data['count']:4d} ({data['percentage']:5.2f}%)")

    if args.verbose:
        print("\nSample users:")
        for user in users[:5]:
            print(f"  {user.user_id}: {user.adhd_type.value}, age {user.age}")


if __name__ == "__main__":
    main()
