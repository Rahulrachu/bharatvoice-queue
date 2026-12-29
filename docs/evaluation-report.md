# Evaluation report — BharatVoice Queue

Dataset: 6,000 synthetic multilingual requests (`data/synthetic_requests.csv`, generated, no real patient data).

| Metric | Score |
|---|---:|
| Language detection accuracy | 97.80% |
| Intent accuracy | 97.30% |
| Urgency accuracy | 98.32% |
| **Critical-urgency recall** | **100.00%** (750/750) |
| Throughput | 1,217 rows/sec |

## Per language

- en-IN: 96.60%
- hi-IN: 96.85%
- kn-IN: 100.00%

## Per intent

- appointment: 100.00%
- billing: 92.67%
- child_elderly_care: 100.00%
- emergency: 100.00%
- fever_illness: 100.00%
- lab_report: 100.00%
- medicine_refill: 100.00%
- order_pickup: 85.73%

## Top confusions

- expected `order_pickup` → predicted `general_enquiry` × 61
- expected `billing` → predicted `appointment` × 55
- expected `order_pickup` → predicted `appointment` × 46

> Synthetic-template evaluation: measures rule coverage and regression safety, not clinical accuracy. Human doctor approves every callback in production use.

Regenerate: `python3 scripts/generate_dataset.py && python3 scripts/evaluate.py`
