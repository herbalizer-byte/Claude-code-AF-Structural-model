# Control Group Analysis Guide

## Overview

The synthetic user generator includes a neurotypical control group via `ADHDType.NEUROTYPICAL`. This allows comparative analysis between ADHD and neurotypical user behavior patterns.

## Recommended Distribution Ratios

The distribution of ADHD vs. neurotypical users should be adjusted based on your use case:

| Use Case | ADHD % | Neurotypical % | Notes |
|----------|--------|----------------|-------|
| Product testing | 90% | 10% | Focus on primary user base |
| Statistical analysis (recommended) | 70% | 30% | Balanced with sufficient control group |
| Academic research | 50% | 50% | Equal groups for rigorous comparison |
| Clinical style study | 75% | 25% | Clinical trial standard ratios |

## Changing Distribution Weights

To modify the ADHD/neurotypical ratio:

1. Open `synthetic_users_generator.py`
2. Locate the weights configuration line (search for `ADHDType.NEUROTYPICAL`)
3. Replace the weight values with your desired distribution
4. Regenerate the dataset using `seed_database.py`

## End-to-End Workflow

### Example: 30% Control Group

```bash
python seed_database.py --users 200 --days 90 --neurotypical-ratio 0.30 --clear
python analyze_control_group.py
```

The first command generates 200 users over 90 days with 30% neurotypical controls and clears existing data. The second command runs the analysis and generates reports.

## Checklist

Before running your analysis:

- [ ] Decide control ratio based on use case
- [ ] Edit generator weights if needed
- [ ] Regenerate dataset with new distribution
- [ ] Run analysis script
- [ ] Review `ANALYSIS_REPORT.md` and generated PNG charts
