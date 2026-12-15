# TranscribeAI - Activation Analysis

## Objective

Identify an early product usage milestone associated with
higher customer retention and suitable for sales qualification.

## Dataset

- Total simulated accounts: 2,000
- Observation period: First 7 days
- Retention measurement: Day 60
- Average successful API calls: 42.72

## Baseline Metrics

- Retained accounts: 722
- Inactive accounts: 1,278
- Overall retention rate: 36.10%
- Average calls among retained accounts: 63.96
- Average calls among inactive accounts: 30.73

## Threshold Analysis

| API Calls | Accounts | Retention Reached | Retention Missed |
|---|---:|---:|---:|
| 10 | 1575 | 42.48% | 12.47% |
| 25 | 1110 | 50.72% | 17.87% |
| 50 | 644 | 62.11% | 23.75% |
| 100 | 199 | 70.35% | 32.32% |
| 150 | 62 | 66.13% | 35.14% |

## Selected Activation Threshold

100 successful API calls within the first 7 days
after account creation.

## Business Justification

- Highest observed retention among tested thresholds.
- 199 accounts reached the milestone.
- Activation rate of 9.95%.
- Activated accounts demonstrated 2.18 times the
  retention rate of non-activated accounts.
- Manageable opportunity volume under the assumed
  sales capacity of 200 accounts per cohort.

## Limitations

The dataset is synthetic. The relationship between
usage and retention was introduced during simulation.

Retention does not establish purchase intent or causation.
The threshold requires validation using real customer data.

## Next Steps

Combine product activation with company fit to
identify product-qualified leads and automate sales alerts.