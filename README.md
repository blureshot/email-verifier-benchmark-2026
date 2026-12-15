# Email Verifier Benchmark 2026

An open, reproducible test of bulk email verification on the cases where verifiers disagree most:
Microsoft 365 tenants that accept any recipient, Google Workspace, Proofpoint gateways, Yahoo and AOL,
disposable inbox services, dead domains and syntax errors.

The repository contains the test set, the raw answers of each tool, and the scripts that turn those
answers into the numbers below. Anyone can rerun the same file through any verifier and get a row in
the same table.

**Disclosure.** This benchmark is published by the team behind [VeriBulk](https://veribulk.com/) (BuildTM LLC).
The first results file is ours. The test set, the scoring rules and the raw answers are public so the
numbers can be checked and other tools can be added on equal terms. Pull requests with results from
other verifiers are welcome.

## Results

Run date of each tool is in the column header. 87 scored addresses, no email was sent to any address.

<!-- RESULTS:START -->
| Metric | VeriBulk (2026-12-15) | Reoon | MillionVerifier | ZeroBounce |
|---|---|---|---|---|
| False valid on known-invalid rows (lower is better) | 0/50 (0.0%) | pending | pending | pending |
| False valid on all non-valid rows (lower is better) | 0/65 (0.0%) | pending | pending | pending |
| False invalid on known-valid rows (lower is better) | 0/22 (0.0%) | pending | pending | pending |
| Known-valid rows confirmed as valid | 8/22 (36.4%) | pending | pending | pending |
| Known-valid rows returned as catch_all | 14/22 (63.6%) | pending | pending | pending |
| Random mailboxes at Microsoft 365 tenants: invalid or catch_all | 10/10 (100.0%) | pending | pending | pending |
| Accept-all control domains detected as catch_all | 7/7 (100.0%) | pending | pending | pending |
| Disposable inboxes detected | 8/8 (100.0%) | pending | pending | pending |
| Unknown answers | 0/87 (0.0%) | pending | pending | pending |
| Rows returned by the tool | 87/87 (100.0%) | pending | pending | pending |

Results by group (scored rows only):

| Group / truth | Rows | VeriBulk | Reoon | MillionVerifier | ZeroBounce |
|---|---|---|---|---|---|
| bad_domain / invalid | 6 | 6 invalid | pending | pending | pending |
| catch_all_control / catch_all | 7 | 7 catch_all | pending | pending | pending |
| disposable / disposable | 8 | 8 disposable | pending | pending | pending |
| gateway_proofpoint / invalid | 4 | 2 catch_all, 2 invalid | pending | pending | pending |
| gateway_proofpoint / valid | 4 | 4 catch_all | pending | pending | pending |
| gmail / invalid | 5 | 5 invalid | pending | pending | pending |
| google_workspace / invalid | 8 | 7 catch_all, 1 invalid | pending | pending | pending |
| google_workspace / valid | 9 | 8 catch_all, 1 valid | pending | pending | pending |
| icloud / invalid | 2 | 2 invalid | pending | pending | pending |
| m365 / invalid | 10 | 6 invalid, 4 catch_all | pending | pending | pending |
| m365 / valid | 7 | 5 valid, 2 catch_all | pending | pending | pending |
| outlook_consumer / invalid | 2 | 2 invalid | pending | pending | pending |
| own_domain / valid | 2 | 2 valid | pending | pending | pending |
| syntax / invalid | 4 | 4 invalid | pending | pending | pending |
| typo_domain / invalid | 3 | 3 invalid | pending | pending | pending |
| yahoo / invalid | 6 | 4 invalid, 2 catch_all | pending | pending | pending |
<!-- RESULTS:END -->

`pending` means no results file has been added for that tool yet.

## Test set

`dataset.csv` has 99 rows. 87 are scored. 12 are kept for transparency, are not scored, and their
address is masked (first letter plus SHA-256 of the lowercase address).

| Group | Truth | Scored rows | How the rows were built |
|---|---|---|---|
| google_workspace | valid | 9 | Published security and support contacts (security.txt, vendor docs) |
| m365 | valid | 7 | Published security contacts at Microsoft 365 tenants |
| gateway_proofpoint | valid | 4 | Published security contacts behind Proofpoint |
| own_domain | valid | 2 | Mailboxes operated by the benchmark author |
| google_workspace | invalid | 8 | Random 14 character local parts at the same domains |
| m365 | invalid | 10 | Random local parts at Microsoft 365 tenants, including tenants that accept any recipient |
| gateway_proofpoint | invalid | 4 | Random local parts behind Proofpoint |
| gmail, icloud | invalid | 7 | Random local parts |
| outlook_consumer | invalid | 2 | Random local parts at Outlook.com and Hotmail |
| yahoo | invalid | 6 | Random local parts at Yahoo and AOL |
| bad_domain | invalid | 6 | Five nonexistent domains and example.com (null MX) |
| syntax | invalid | 4 | Double dot, missing @, missing domain, space in local part |
| typo_domain | invalid | 3 | gmial.com, hotmial.com, yaho.com |
| catch_all_control | catch_all | 7 | Random local parts at two domains configured to accept all mail |
| disposable | disposable | 8 | Random local parts at 8 temporary inbox services |

Not scored:

- 10 `likely` rows: short common names at Gmail, Outlook.com, Hotmail and Yahoo. They almost certainly
  exist, but that cannot be proven without sending mail, so they do not count in either direction.
- 2 `ambiguous` rows: random local parts at Outlook.com and Hotmail. On the VeriBulk run one came back
  valid and one unknown. A random 14 character name should not exist, but Outlook.com consumer servers
  do not always reject unknown recipients at RCPT time, so the truth is not certain. If both are counted
  as invalid, the VeriBulk false valid rate on invalid rows becomes 1/52 (1.9%). We report it here
  instead of hiding it.

Random local parts come from Python `random` with a fixed seed, so `python3 build_dataset.py`
rebuilds the same file. A 14 character random string is used so that it cannot belong to a real person.
The set contains no customer data.

## Scoring rules

Every tool's answer is mapped to one of five statuses: `valid`, `invalid`, `catch_all`, `unknown`, `disposable`.

| Metric | Rows | Counts as an error |
|---|---|---|
| False valid on invalid rows | 50 rows with truth invalid | Answer is `valid` |
| False valid on all non-valid rows | 65 rows (invalid + catch_all control + disposable) | Answer is `valid` |
| False invalid on valid rows | 22 rows with truth valid | Answer is `invalid` or `disposable` |
| Catch-all control detected | 7 rows | Answer is anything but `catch_all` |
| Disposable detected | 8 rows | Answer is anything but `disposable` |

`catch_all` on a random address at a domain that accepts any recipient is a correct answer: the
domain really accepts it, and the tool says it cannot confirm the mailbox. `catch_all` on a known valid
address is not an error either, but it is reported separately because it is less useful than `valid`.
`unknown` is never counted as an error and is reported separately. A row missing from a tool's export
is reported as missing, never as valid.

False valid is the expensive mistake: it puts addresses that bounce into a send. False invalid is the
second one: it removes real contacts. A single "accuracy" percentage hides the difference, so it is
not reported.

## Run it yourself

Requirements: Python 3.9 or newer, no extra packages.

```bash
git clone https://github.com/blureshot/email-verifier-benchmark-2026
cd email-verifier-benchmark-2026
python3 build_dataset.py        # optional, rebuilds dataset.csv and dataset_upload.csv
python3 score.py                # rescores results/*.csv and rewrites the table above
```

### Add another verifier

1. Upload `dataset_upload.csv` (87 addresses) to the verifier and run a bulk check with default settings.
   The free trial credits of most tools cover it.
2. Download the full export with all columns.
3. Import it with one command:

```bash
python3 import_competitor_csv.py reoon           ~/Downloads/reoon_export.csv
python3 import_competitor_csv.py millionverifier ~/Downloads/millionverifier_export.csv
python3 import_competitor_csv.py zerobounce      ~/Downloads/zerobounce_export.csv
```

The script detects the email and status columns, maps the vendor statuses, writes
`results/<vendor>_<date>.csv`, rescores everything and updates the table in this README.
Use `--date YYYY-MM-DD` for the run date and `--email-col` / `--status-col` if an export uses other headers.

Status mapping used by the importer:

| Vendor status | Mapped to |
|---|---|
| Reoon `safe`, `valid`, `role_account` | valid |
| Reoon `invalid`, `disabled`, `inbox_full`, `spamtrap` | invalid |
| Reoon `catch_all`, `disposable`, `unknown` | same name |
| MillionVerifier `ok` | valid |
| MillionVerifier `invalid`, `catch_all`, `disposable`, `unknown` | same name |
| MillionVerifier `error` | unknown |
| ZeroBounce `valid`, `abuse` | valid |
| ZeroBounce `invalid`, `spamtrap` | invalid |
| ZeroBounce `catch-all`, `unknown` | catch_all, unknown |
| ZeroBounce `do_not_mail` / `disposable` | disposable |
| ZeroBounce `do_not_mail` / `role_based`, `role_based_catch_all` | valid, catch_all |
| ZeroBounce other `do_not_mail` | invalid |

Any status that is not in the mapping is counted as unknown and printed, so it can be reviewed.

## Files

| File | Contents |
|---|---|
| `dataset.csv` | 99 rows: id, address (masked when not scored), SHA-256, group, truth, confidence, scored, note |
| `dataset_upload.csv` | The 87 scored addresses, ready to upload |
| `build_dataset.py` | Rebuilds both dataset files |
| `results/veribulk_2026-12-15.csv` | Raw VeriBulk answers for all 99 rows, with reason code, role flag and seconds per address |
| `results/metrics.json` | Computed metrics for every results file |
| `score.py` | Scoring and README table generation |
| `import_competitor_csv.py` | Converts Reoon, MillionVerifier and ZeroBounce exports |

## Notes on the VeriBulk run

- December 15, 2026, production service, bulk mode, 8 parallel checks, 99 addresses in 31 seconds,
  median 0.93 seconds per address.
- Microsoft 365 tenants that accept any recipient (for example nasa.gov, github.com, ethz.ch) are returned
  as `catch_all` for every address, including real published mailboxes. This is why only 8 of 22 known
  valid rows are confirmed as `valid`: the other 14 sit on domains that accept everything, where
  confirming a single mailbox is not possible without sending mail.
- Role flags (security@, support@) are in the `role` column of the raw file and are not scored here.

## Limits

87 scored rows is a small set. It is built to separate behaviour on hard cases, not to estimate
accuracy on a typical marketing list. Server behaviour changes over time, so each results file carries
its run date. Results from different dates are not strictly comparable.

## License

Code: MIT. Data files: CC BY 4.0. Please link to this repository when citing the numbers.
