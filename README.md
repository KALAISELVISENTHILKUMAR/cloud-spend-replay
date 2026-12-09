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

## Local continuous intake

Place the policy object from sample.json in inbox/policy.json. Export and normalize your own selected billing rows using the sample charges schema, saving a nonempty array as inbox/charges.json. Start `python3 stream.py --inbox inbox`, then send `{"batch":"charges.json"}`. Send additional, non-overlapping batches under the same or new filename. Successful batches are appended only after the entire new history validates; duplicate charge IDs and bad rows reject the entire batch while previous entries remain in memory. Input is local normalized USD-cents JSON; there is no cloud connection, pricing integration, or money spent. Discuss whether replaying late evidence is worth the extra compute versus freezing past decisions at ingestion time.

Each JSON line gets a flushed reply before EOF. Check `accepted` for input errors; it does not mean the substantive result was a pass. For the inbox, use a trusted local directory. Input is limited and only flat, regular filenames are allowed; symlink endpoints are rejected. This is a local Linux process, not a deployed/watch service. The batch CLI is unchanged.
