# Cloud Spend Incident Replay

Turn synthetic daily billing line items into a reproducible incident timeline. Group charges by account and service, total the day, then compare spend to its trailing median and median absolute deviation (MAD). Require both a fixed minimum increase and a configurable noise threshold. Consecutive anomalous days form one incident with individual evidence and a conservative whole-cent excess total.

## Run

Python 3.10+, standard library only. From the repository root:

```sh
python3 main.py sample.json
python3 -m unittest discover -v
```

The fixture returns **1**, generating one two-day storage incident. **0** means no incidents, and **2** means invalid data. Days without a full contiguous baseline are counted as unevaluable rather than treated as free usage. Input must use USD cents and globally unique transaction IDs; duplicates are rejected explicitly. Evidence contains exact rational strings for half-cent thresholds.

## Limits

This is expense anomaly triage, not a forecast, accounting ledger, or provider spend monitor. It does not download real invoices, change budgets or resources, subtract credits, convert currencies, or account for seasonality. The threshold and billing records are synthetic.

AI-assisted defensive portfolio project with local integration tests and synthetic inputs. No production deployment is claimed.
