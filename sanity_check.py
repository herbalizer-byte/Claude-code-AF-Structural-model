"""
Sanity check for WENDI Synthetic User Generator

Demonstrates:
1. Updated signatures for WENDISyntheticUserGenerator
2. _get_adhd_type_weights method behavior
3. Weight calculations for different neurotypical ratios
"""

from synthetic_users_generator import WENDISyntheticUserGenerator, ADHDType
import inspect


def print_signatures():
    """Display method signatures."""
    print("=" * 80)
    print("METHOD SIGNATURES")
    print("=" * 80)

    # WENDISyntheticUserGenerator.__init__ signature
    init_sig = inspect.signature(WENDISyntheticUserGenerator.__init__)
    print(f"\nWENDISyntheticUserGenerator.__init__{init_sig}")
    print("  Parameters:")
    for param_name, param in init_sig.parameters.items():
        if param_name != 'self':
            default = f" = {param.default}" if param.default != inspect.Parameter.empty else ""
            print(f"    - {param_name}: {param.annotation.__name__ if param.annotation != inspect.Parameter.empty else 'Any'}{default}")

    # _get_adhd_type_weights signature
    weights_sig = inspect.signature(WENDISyntheticUserGenerator._get_adhd_type_weights)
    print(f"\n_get_adhd_type_weights{weights_sig}")
    print("  Returns: List[float] - [hyperactive, inattentive, combined, neurotypical]")


def demonstrate_weights():
    """Show weight calculations for different neurotypical ratios."""
    print("\n" + "=" * 80)
    print("WEIGHT CALCULATIONS")
    print("=" * 80)

    test_ratios = [0.10, 0.30, 0.50]

    for ratio in test_ratios:
        print(f"\n{'─' * 80}")
        print(f"Neurotypical Ratio: {ratio:.2f} ({ratio:.0%})")
        print(f"{'─' * 80}")

        generator = WENDISyntheticUserGenerator(neurotypical_ratio=ratio)
        weights = generator._get_adhd_type_weights()

        adhd_types = [
            "Hyperactive-Impulsive",
            "Inattentive",
            "Combined",
            "Neurotypical"
        ]

        print("\nWeights:")
        for i, (adhd_type, weight) in enumerate(zip(adhd_types, weights)):
            print(f"  {adhd_type:25s}: {weight:.4f} ({weight:.2%})")

        # Verify weights sum to 1.0
        total = sum(weights)
        print(f"\nTotal: {total:.6f} (should be 1.0)")

        # Calculate ADHD subtypes sum
        adhd_sum = sum(weights[:3])
        print(f"ADHD subtypes sum: {adhd_sum:.4f} ({adhd_sum:.2%})")
        print(f"Neurotypical: {weights[3]:.4f} ({weights[3]:.2%})")

        # Verify relative proportions are maintained
        if adhd_sum > 0:
            base_ratios = [0.25, 0.35, 0.30]
            print("\nRelative ADHD proportions (should match base [0.25, 0.35, 0.30]):")
            for i, (adhd_type, weight) in enumerate(zip(adhd_types[:3], weights[:3])):
                relative = weight / adhd_sum
                expected = base_ratios[i]
                print(f"  {adhd_type:25s}: {relative:.4f} (expected: {expected:.4f})")


def demonstrate_generation():
    """Generate sample users to verify distribution."""
    print("\n" + "=" * 80)
    print("SAMPLE USER GENERATION")
    print("=" * 80)

    test_configs = [
        (0.10, 1000),
        (0.30, 1000),
        (0.50, 1000)
    ]

    for ratio, count in test_configs:
        print(f"\n{'─' * 80}")
        print(f"Generating {count} users with neurotypical_ratio={ratio:.2f}")
        print(f"{'─' * 80}")

        generator = WENDISyntheticUserGenerator(neurotypical_ratio=ratio, seed=42)
        users = generator.generate_users(count)
        stats = generator.get_distribution_stats(users)

        print(f"\nActual distribution:")
        for adhd_type, data in stats['distribution'].items():
            print(f"  {adhd_type:25s}: {data['count']:4d} ({data['percentage']:5.2f}%)")

        print(f"\nConfigured neurotypical ratio: {stats['configured_neurotypical_ratio']:.2%}")
        print(f"Actual neurotypical ratio: {stats['actual_neurotypical_ratio']:.2%}")
        print(f"Difference: {abs(stats['actual_neurotypical_ratio'] - ratio):.4f} ({abs(stats['actual_neurotypical_ratio'] - ratio):.2%})")


def demonstrate_argparse():
    """Show argparse configuration examples."""
    print("\n" + "=" * 80)
    print("CLI USAGE EXAMPLES")
    print("=" * 80)

    print("\nsynthetic_users_generator.py:")
    print("  python synthetic_users_generator.py --users 100 --neurotypical-ratio 0.10")
    print("  python synthetic_users_generator.py --users 500 --neurotypical-ratio 0.30 --seed 42")

    print("\nseed_database.py:")
    print("  python seed_database.py --users 200 --days 90 --neurotypical-ratio 0.30 --clear")
    print("  python seed_database.py --users 500 --days 180 --neurotypical-ratio 0.10")
    print("  python seed_database.py --users 400 --neurotypical-ratio 0.50 --clear")

    print("\nAvailable flags for seed_database.py:")
    print("  --users <int>              : Number of users to generate (default: 200)")
    print("  --days <int>               : Days of session history (default: 90)")
    print("  --neurotypical-ratio <float> : Neurotypical proportion 0.0-1.0 (default: 0.30)")
    print("  --clear                    : Clear existing data before seeding")
    print("  --db-host <str>            : Database host (default: localhost)")
    print("  --db-port <int>            : Database port (default: 5432)")
    print("  --db-name <str>            : Database name (default: wendi)")
    print("  --db-user <str>            : Database user (default: postgres)")
    print("  --db-password <str>        : Database password (default: postgres)")
    print("  --seed <int>               : Random seed for reproducibility")


def main():
    """Run all sanity checks."""
    print("\n" + "=" * 80)
    print("WENDI SYNTHETIC USER GENERATOR - SANITY CHECK")
    print("=" * 80)

    print_signatures()
    demonstrate_weights()
    demonstrate_generation()
    demonstrate_argparse()

    print("\n" + "=" * 80)
    print("SANITY CHECK COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
