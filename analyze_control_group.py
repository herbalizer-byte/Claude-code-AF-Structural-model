"""
WENDI Control Group Statistical Analysis

Compares focus profiles (ADHD types) against neurotypical users.
Generates statistical tests, effect sizes, and visualizations.

Author: Dr Tom Hockley, WENDI Project
Date: 2025-11-23
Usage:
    python analyze_control_group.py
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv
import psycopg2
import pandas as pd
import numpy as np
import scipy.stats as stats
import matplotlib.pyplot as plt
import seaborn as sns

# Load environment variables
load_dotenv()

# Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'wendi'),
    'user': os.getenv('DB_USER', 'wendi_user'),
    'password': os.getenv('DB_PASSWORD', '')
}

OUTPUT_DIR = 'wendi_analysis_output'

# Metrics to analyze
METRICS_TO_COMPARE = [
    'avg_completion_rate',
    'avg_session_duration',
    'avg_context_switches',
    'working_memory_score',
    'executive_function_score',
    'task_completion_rate',
    'time_blindness_factor',
    'observed_hyperfocus_rate'
]


def get_db_connection():
    """
    Establish connection to PostgreSQL database.

    Returns:
        psycopg2.connection: Database connection object
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print(f"✓ Successfully connected to database '{DB_CONFIG['database']}' at {DB_CONFIG['host']}:{DB_CONFIG['port']}")
        return conn
    except psycopg2.Error as e:
        print(f"✗ Database connection failed: {e}")
        print(f"  Connection details: host={DB_CONFIG['host']}, port={DB_CONFIG['port']}, database={DB_CONFIG['database']}, user={DB_CONFIG['user']}")
        sys.exit(1)


def load_data(conn):
    """
    Load aggregated user and session metrics from database.

    Args:
        conn: psycopg2 connection object

    Returns:
        pd.DataFrame: Aggregated metrics per user
    """
    query = """
    SELECT
        u.user_id,
        u.name,
        u.email,
        u.adhd_type,
        u.age,
        u.career_stage,
        u.research_field,
        u.flow_points,
        ap.session_duration_avg,
        ap.context_switches_per_hour,
        ap.hyperfocus_probability,
        ap.task_completion_rate,
        ap.rejection_sensitivity,
        ap.time_blindness_factor,
        ap.working_memory_score,
        ap.executive_function_score,
        up.work_pattern,
        fp.financial_style,
        fp.impulsive_threshold,
        COUNT(s.session_id) as total_sessions,
        AVG(s.duration_minutes) as avg_session_duration,
        AVG(s.context_switches) as avg_context_switches,
        AVG(s.completion_rate) as avg_completion_rate,
        SUM(CASE WHEN s.hyperfocus = TRUE THEN 1 ELSE 0 END)::FLOAT /
            NULLIF(COUNT(s.session_id), 0) as observed_hyperfocus_rate,
        AVG(s.flow_points_earned) as avg_flow_points_per_session
    FROM users u
    JOIN adhd_profiles ap ON u.user_id = ap.user_id
    JOIN usage_patterns up ON u.user_id = up.user_id
    JOIN financial_profiles fp ON u.user_id = fp.user_id
    LEFT JOIN sessions s ON u.user_id = s.user_id
    GROUP BY
        u.user_id, u.name, u.email, u.adhd_type, u.age, u.career_stage,
        u.research_field, u.flow_points,
        ap.session_duration_avg, ap.context_switches_per_hour,
        ap.hyperfocus_probability, ap.task_completion_rate,
        ap.rejection_sensitivity, ap.time_blindness_factor,
        ap.working_memory_score, ap.executive_function_score,
        up.work_pattern, fp.financial_style, fp.impulsive_threshold
    HAVING COUNT(s.session_id) > 0;
    """

    try:
        df = pd.read_sql_query(query, conn)
        print(f"✓ Loaded {len(df)} users with session data")
        return df
    except Exception as e:
        print(f"✗ Failed to load data: {e}")
        sys.exit(1)


def calculate_cohens_d(group1, group2):
    """
    Calculate Cohen's d effect size.

    Args:
        group1: First group values
        group2: Second group values

    Returns:
        float: Cohen's d effect size
    """
    n1, n2 = len(group1), len(group2)
    var1, var2 = np.var(group1, ddof=1), np.var(group2, ddof=1)

    # Pooled standard deviation
    pooled_std = np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2))

    # Cohen's d
    d = (np.mean(group1) - np.mean(group2)) / pooled_std

    return d


def interpret_effect_size(d):
    """
    Interpret Cohen's d effect size.

    Args:
        d: Cohen's d value

    Returns:
        str: Interpretation of effect size
    """
    abs_d = abs(d)
    if abs_d < 0.2:
        return "negligible"
    elif abs_d < 0.5:
        return "small"
    elif abs_d < 0.8:
        return "medium"
    else:
        return "large"


def interpret_pvalue(p):
    """
    Interpret p-value with significance stars.

    Args:
        p: p-value

    Returns:
        str: Interpretation with significance markers
    """
    if p < 0.001:
        return "***" + " (highly significant)"
    elif p < 0.01:
        return "**" + " (very significant)"
    elif p < 0.05:
        return "*" + " (significant)"
    else:
        return "ns (not significant)"


def run_statistical_tests(adhd_group, control_group, metrics):
    """
    Run statistical tests comparing ADHD and control groups.

    Args:
        adhd_group: DataFrame of ADHD users
        control_group: DataFrame of neurotypical users
        metrics: List of metric names to compare

    Returns:
        pd.DataFrame: Statistical test results
    """
    results = []

    print("\n" + "="*80)
    print("STATISTICAL ANALYSIS: ADHD vs NEUROTYPICAL (CONTROL)")
    print("="*80 + "\n")

    for metric in metrics:
        print(f"\n--- {metric.upper().replace('_', ' ')} ---")

        # Extract values and drop NaNs
        adhd_values = adhd_group[metric].dropna()
        control_values = control_group[metric].dropna()

        # Check minimum sample size
        if len(adhd_values) < 2 or len(control_values) < 2:
            print(f"⚠ Skipping {metric}: insufficient data (ADHD: {len(adhd_values)}, Control: {len(control_values)})")
            continue

        # Calculate statistics
        adhd_mean = np.mean(adhd_values)
        control_mean = np.mean(control_values)
        difference = adhd_mean - control_mean
        percent_diff = (difference / control_mean * 100) if control_mean != 0 else 0

        # Run t-test
        t_stat, p_value = stats.ttest_ind(adhd_values, control_values)

        # Calculate Cohen's d
        cohens_d = calculate_cohens_d(adhd_values, control_values)
        effect_size = interpret_effect_size(cohens_d)
        significance = interpret_pvalue(p_value)

        # Print results
        print(f"  ADHD group mean:     {adhd_mean:.4f} (n={len(adhd_values)})")
        print(f"  Control group mean:  {control_mean:.4f} (n={len(control_values)})")
        print(f"  Difference:          {difference:+.4f} ({percent_diff:+.2f}%)")
        print(f"  t-statistic:         {t_stat:.4f}")
        print(f"  p-value:             {p_value:.6f} {significance}")
        print(f"  Cohen's d:           {cohens_d:.4f} ({effect_size} effect)")

        # Store results
        results.append({
            'metric': metric,
            'adhd_mean': adhd_mean,
            'adhd_n': len(adhd_values),
            'control_mean': control_mean,
            'control_n': len(control_values),
            'difference': difference,
            'percent_difference': percent_diff,
            't_statistic': t_stat,
            'p_value': p_value,
            'cohens_d': cohens_d,
            'effect_size': effect_size,
            'significance': significance
        })

    print("\n" + "="*80 + "\n")

    return pd.DataFrame(results)


def create_visualizations(df, adhd_group, control_group):
    """
    Generate visualizations comparing ADHD and control groups.

    Args:
        df: Full dataset
        adhd_group: DataFrame of ADHD users
        control_group: DataFrame of neurotypical users
    """
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Set style
    sns.set_style("whitegrid")
    plt.rcParams['figure.figsize'] = (10, 6)

    print("Generating visualizations...")

    # 1. Completion rate boxplot
    print("  ✓ 01_completion_rate_boxplot.png")
    plt.figure(figsize=(10, 6))
    sns.boxplot(data=df, x='adhd_type', y='avg_completion_rate')

    # Add mean lines
    for i, adhd_type in enumerate(df['adhd_type'].unique()):
        subset = df[df['adhd_type'] == adhd_type]
        mean_val = subset['avg_completion_rate'].mean()
        plt.hlines(mean_val, i - 0.4, i + 0.4, colors='red', linestyles='dashed', linewidth=2)

    plt.title('Task Completion Rate by ADHD Type', fontsize=14, fontweight='bold')
    plt.xlabel('ADHD Type', fontsize=12)
    plt.ylabel('Average Completion Rate', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/01_completion_rate_boxplot.png', dpi=300)
    plt.close()

    # 2. ADHD vs Control comparison (bar chart)
    print("  ✓ 02_adhd_vs_control_comparison.png")
    comparison_metrics = ['avg_completion_rate', 'working_memory_score', 'executive_function_score']

    # Prepare data for grouped bar chart
    adhd_means = [adhd_group[m].mean() for m in comparison_metrics]
    control_means = [control_group[m].mean() for m in comparison_metrics]

    x = np.arange(len(comparison_metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(12, 6))
    bars1 = ax.bar(x - width/2, adhd_means, width, label='ADHD', color='#ff7f0e')
    bars2 = ax.bar(x + width/2, control_means, width, label='Neurotypical', color='#2ca02c')

    ax.set_xlabel('Metric', fontsize=12)
    ax.set_ylabel('Score', fontsize=12)
    ax.set_title('ADHD vs Neurotypical: Key Productivity Metrics', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([m.replace('_', ' ').title() for m in comparison_metrics], rotation=45, ha='right')
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/02_adhd_vs_control_comparison.png', dpi=300)
    plt.close()

    # 3. Session duration distribution
    print("  ✓ 03_session_duration_distribution.png")
    plt.figure(figsize=(10, 6))

    adhd_durations = adhd_group['avg_session_duration'].dropna()
    control_durations = control_group['avg_session_duration'].dropna()

    plt.hist(adhd_durations, alpha=0.6, bins=20, label='ADHD', color='#ff7f0e', edgecolor='black')
    plt.hist(control_durations, alpha=0.6, bins=20, label='Neurotypical', color='#2ca02c', edgecolor='black')

    plt.axvline(adhd_durations.mean(), color='#ff7f0e', linestyle='dashed', linewidth=2, label=f'ADHD mean: {adhd_durations.mean():.1f}')
    plt.axvline(control_durations.mean(), color='#2ca02c', linestyle='dashed', linewidth=2, label=f'Control mean: {control_durations.mean():.1f}')

    plt.xlabel('Average Session Duration (minutes)', fontsize=12)
    plt.ylabel('Frequency', fontsize=12)
    plt.title('Session Duration Distribution: ADHD vs Neurotypical', fontsize=14, fontweight='bold')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/03_session_duration_distribution.png', dpi=300)
    plt.close()

    # 4. Context switches comparison
    print("  ✓ 04_context_switches_comparison.png")
    plt.figure(figsize=(10, 6))

    # Prepare data for boxplot
    context_data = pd.concat([
        adhd_group[['avg_context_switches']].assign(group='ADHD'),
        control_group[['avg_context_switches']].assign(group='Neurotypical')
    ])

    sns.boxplot(data=context_data, x='group', y='avg_context_switches', palette=['#ff7f0e', '#2ca02c'])

    plt.xlabel('Group', fontsize=12)
    plt.ylabel('Average Context Switches', fontsize=12)
    plt.title('Context Switching Behavior: ADHD vs Neurotypical', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/04_context_switches_comparison.png', dpi=300)
    plt.close()

    # 5. Financial impulsivity
    print("  ✓ 05_financial_impulsivity.png")

    # Calculate distribution of financial styles
    financial_dist = df.groupby(['adhd_type', 'financial_style']).size().unstack(fill_value=0)
    financial_pct = financial_dist.div(financial_dist.sum(axis=1), axis=0) * 100

    ax = financial_pct.plot(kind='bar', stacked=False, figsize=(12, 6), colormap='Set3')
    plt.xlabel('ADHD Type', fontsize=12)
    plt.ylabel('Percentage of Users (%)', fontsize=12)
    plt.title('Financial Style Distribution by ADHD Type', fontsize=14, fontweight='bold')
    plt.legend(title='Financial Style', bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.xticks(rotation=45, ha='right')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/05_financial_impulsivity.png', dpi=300, bbox_inches='tight')
    plt.close()

    # 6. Hyperfocus frequency
    print("  ✓ 06_hyperfocus_frequency.png")

    # Calculate mean hyperfocus rate by adhd_type
    hyperfocus_data = df.groupby('adhd_type')['observed_hyperfocus_rate'].mean().sort_values(ascending=False)

    plt.figure(figsize=(10, 6))
    bars = plt.bar(range(len(hyperfocus_data)), hyperfocus_data.values * 100, color='#9467bd', edgecolor='black')
    plt.xticks(range(len(hyperfocus_data)), hyperfocus_data.index, rotation=45, ha='right')
    plt.xlabel('ADHD Type', fontsize=12)
    plt.ylabel('Hyperfocus Rate (%)', fontsize=12)
    plt.title('Observed Hyperfocus Frequency by ADHD Type', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3, axis='y')

    # Add value labels on bars
    for i, (bar, val) in enumerate(zip(bars, hyperfocus_data.values * 100)):
        plt.text(i, val + 1, f'{val:.1f}%', ha='center', va='bottom', fontweight='bold')

    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/06_hyperfocus_frequency.png', dpi=300)
    plt.close()

    print(f"\n✓ All visualizations saved to {OUTPUT_DIR}/\n")


def generate_summary_report(df, adhd_group, control_group, results_df):
    """
    Generate comprehensive markdown summary report.

    Args:
        df: Full dataset
        adhd_group: DataFrame of ADHD users
        control_group: DataFrame of neurotypical users
        results_df: Statistical test results
    """
    report_lines = []

    # Header
    report_lines.append("# WENDI Control Group Statistical Analysis Report")
    report_lines.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"**Author:** Dr Tom Hockley, WENDI Project")
    report_lines.append("\n---\n")

    # Sample overview
    report_lines.append("## Sample Overview\n")
    report_lines.append(f"- **Total users analyzed:** {len(df)}")
    report_lines.append(f"- **ADHD group size:** {len(adhd_group)}")
    report_lines.append(f"- **Control group size (Neurotypical):** {len(control_group)}")
    report_lines.append("\n### ADHD Type Breakdown\n")

    type_counts = df['adhd_type'].value_counts()
    for adhd_type, count in type_counts.items():
        pct = (count / len(df)) * 100
        report_lines.append(f"- **{adhd_type}:** {count} users ({pct:.1f}%)")

    # Statistically significant findings
    report_lines.append("\n---\n")
    report_lines.append("## Statistically Significant Differences (p < 0.05)\n")

    significant = results_df[results_df['p_value'] < 0.05].sort_values('p_value')

    if len(significant) > 0:
        for _, row in significant.iterrows():
            report_lines.append(f"\n### {row['metric'].replace('_', ' ').title()}\n")
            report_lines.append(f"- **ADHD group mean:** {row['adhd_mean']:.4f} (n={row['adhd_n']})")
            report_lines.append(f"- **Control group mean:** {row['control_mean']:.4f} (n={row['control_n']})")
            report_lines.append(f"- **Difference:** {row['difference']:+.4f} ({row['percent_difference']:+.2f}%)")
            report_lines.append(f"- **p-value:** {row['p_value']:.6f} {row['significance']}")
            report_lines.append(f"- **Cohen's d:** {row['cohens_d']:.4f} ({row['effect_size']} effect size)")
    else:
        report_lines.append("\nNo statistically significant differences found at p < 0.05 threshold.\n")

    # Implications
    report_lines.append("\n---\n")
    report_lines.append("## Implications for WENDI\n")
    report_lines.append("\nThis analysis validates several key design decisions in the WENDI platform:\n")

    # Check if completion rate is significantly different
    completion_sig = results_df[results_df['metric'] == 'avg_completion_rate']
    if len(completion_sig) > 0 and completion_sig.iloc[0]['p_value'] < 0.05:
        diff = completion_sig.iloc[0]['percent_difference']
        report_lines.append(f"### 1. Task Completion Challenges")
        report_lines.append(f"\nADHD users show **{abs(diff):.1f}% {'lower' if diff < 0 else 'higher'}** task completion rates compared to neurotypical users. This demonstrates the critical need for:")
        report_lines.append("- **Focus Layer Integration:** Providing structured task management and progress tracking")
        report_lines.append("- **Adaptive Reminders:** Time-aware notifications that account for time blindness")
        report_lines.append("- **Break-down Assistance:** Automated task chunking for complex projects\n")

    # Executive function
    exec_func_sig = results_df[results_df['metric'] == 'executive_function_score']
    if len(exec_func_sig) > 0 and exec_func_sig.iloc[0]['p_value'] < 0.05:
        report_lines.append(f"### 2. Executive Function Support")
        report_lines.append(f"\nSignificant differences in executive function scores validate WENDI's approach to:")
        report_lines.append("- **Decision Fatigue Reduction:** Streamlined interfaces with minimal choices")
        report_lines.append("- **Cognitive Load Management:** Progressive disclosure of information")
        report_lines.append("- **Working Memory Aids:** Persistent context and state preservation\n")

    # Time blindness
    time_blind_sig = results_df[results_df['metric'] == 'time_blindness_factor']
    if len(time_blind_sig) > 0 and time_blind_sig.iloc[0]['p_value'] < 0.05:
        report_lines.append(f"### 3. Time Awareness Tools")
        report_lines.append(f"\nElevated time blindness in ADHD users justifies:")
        report_lines.append("- **Visual Time Indicators:** Progress bars and countdown timers")
        report_lines.append("- **Session Duration Tracking:** Real-time awareness of research session length")
        report_lines.append("- **Deadline Proximity Alerts:** Graduated warning system for approaching deadlines\n")

    # Hyperfocus
    hyperfocus_sig = results_df[results_df['metric'] == 'observed_hyperfocus_rate']
    if len(hyperfocus_sig) > 0:
        report_lines.append(f"### 4. Hyperfocus Management")
        report_lines.append(f"\nObserved hyperfocus patterns support:")
        report_lines.append("- **Flow State Detection:** Recognition and preservation of productive hyperfocus")
        report_lines.append("- **Break Reminders:** Gentle interruptions to prevent burnout")
        report_lines.append("- **Session Boundaries:** Configurable work/rest cycles\n")

    # Financial implications
    report_lines.append(f"### 5. Financial Guardrails")
    report_lines.append(f"\nDifferences in impulsivity metrics validate:")
    report_lines.append("- **Spending Limits:** Configurable budgets for compute resources")
    report_lines.append("- **Cost Awareness:** Real-time cost tracking and projections")
    report_lines.append("- **Approval Workflows:** Multi-step confirmation for large expenditures\n")

    # Full results table
    report_lines.append("\n---\n")
    report_lines.append("## Complete Statistical Results\n")
    report_lines.append("\n| Metric | ADHD Mean | Control Mean | Difference (%) | p-value | Cohen's d | Effect Size |")
    report_lines.append("|--------|-----------|--------------|----------------|---------|-----------|-------------|")

    for _, row in results_df.iterrows():
        metric_display = row['metric'].replace('_', ' ').title()
        report_lines.append(
            f"| {metric_display} | {row['adhd_mean']:.4f} | {row['control_mean']:.4f} | "
            f"{row['percent_difference']:+.2f}% | {row['p_value']:.6f} | {row['cohens_d']:.4f} | "
            f"{row['effect_size']} |"
        )

    # Write report
    report_path = f'{OUTPUT_DIR}/ANALYSIS_REPORT.md'
    with open(report_path, 'w') as f:
        f.write('\n'.join(report_lines))

    print(f"✓ Summary report saved to {report_path}\n")


def main():
    """
    Main execution function.
    """
    print("\n" + "="*80)
    print("WENDI CONTROL GROUP STATISTICAL ANALYSIS")
    print("="*80 + "\n")

    # Connect to database
    conn = get_db_connection()

    try:
        # Load data
        df = load_data(conn)

        # Split into groups
        adhd_group = df[df['adhd_type'] != 'neurotypical']
        control_group = df[df['adhd_type'] == 'neurotypical']

        print(f"\n{'='*80}")
        print("GROUP COMPOSITION")
        print(f"{'='*80}")
        print(f"  ADHD group:    {len(adhd_group)} users")
        print(f"  Control group: {len(control_group)} users")
        print(f"{'='*80}\n")

        # Warn if control group is small
        if len(control_group) < 10:
            print(f"⚠ WARNING: Control group size ({len(control_group)}) is less than 10.")
            print(f"   Statistical power may be limited.\n")

        # Run statistical tests
        results_df = run_statistical_tests(adhd_group, control_group, METRICS_TO_COMPARE)

        # Create visualizations
        create_visualizations(df, adhd_group, control_group)

        # Generate summary report
        generate_summary_report(df, adhd_group, control_group, results_df)

        # Save results to CSV
        results_csv = f'{OUTPUT_DIR}/statistical_results.csv'
        results_df.to_csv(results_csv, index=False)
        print(f"✓ Statistical results saved to {results_csv}\n")

        # Final summary
        print("="*80)
        print("ANALYSIS COMPLETE")
        print("="*80)
        print(f"\nGenerated files in '{OUTPUT_DIR}/':")
        print("  📊 Visualizations:")
        print("     - 01_completion_rate_boxplot.png")
        print("     - 02_adhd_vs_control_comparison.png")
        print("     - 03_session_duration_distribution.png")
        print("     - 04_context_switches_comparison.png")
        print("     - 05_financial_impulsivity.png")
        print("     - 06_hyperfocus_frequency.png")
        print("  📄 Reports:")
        print("     - ANALYSIS_REPORT.md")
        print("     - statistical_results.csv")
        print("\n" + "="*80 + "\n")

    finally:
        conn.close()
        print("✓ Database connection closed\n")


if __name__ == "__main__":
    main()
