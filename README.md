# TranscribeAI | Stage 4

Run these commands from the folder containing this file using Python 3.10 or newer. No third-party packages are needed.

## Try the finished workflow

    py scoring.py
    py aha_alert.py demo
    py test_project.py

The first command checks your TechFlow example (35 fit + 50 usage = 85). Demo runs a temporary local HTTP receiver, sends a signed batch, replays it and closes the server. It never calls Slack. Expect 298 messages including eight user and account records, 290 stored API events and one alert on the first pass. Replay adds zero. The test suite simulates a delivery failure on purpose.

| Free account | Calls | Fit + usage | Decision |
|---|---:|---:|---|
| Acme Logistics | 130 | 50 + 40 | Qualified |
| Solo Dev | 120 | 0 + 30 | Below 70 |
| Slow Corp | 40 | 35 + 0 | Below 100 calls |

For persistent practice without networking, run **py aha_alert.py local** twice. It stores simulated records in pql.db and remembers previews between runs. The demo command always starts fresh.

## Follow the code

1. The simulator in aha_alert.py creates identify, group and track messages. The activity sample focuses on API Request Completed.
2. The receiver checks the HMAC signature, then ingest stores activity once per message ID.
3. evaluate counts successful requests (HTTP 200–299) and distinct callers from signup until just before hour 168. It scores each account at the end of each batch.
4. scoring.py awards 10, 25 or 40 points for the highest employee tier reached at 5, 20 or 200 staff. A work email adds 10 using an approximate domain list. Usage earns 30 at 100 calls, 10 for multiple callers and 10 more at 300 calls.
5. Free accounts with at least 100 qualifying calls and 70 points generate one alert per account and rule. A pending delivery retries on the next batch if still eligible. A crash after Slack accepts a message but before SQLite saves success could cause a duplicate.

## Reproduce the analysis

Run **py fake_scan.py** to regenerate only the synthetic tables in fake.db, then **py analysis.py**. Regeneration replaces the two sample tables' contents. See activation_analysis.md for results. Of 2,000 accounts, 199 reached 100 calls and 140 of those were active on day 60. The simulation deliberately associates usage with retention. The score is a prioritization rule, not a purchase probability.

## Optional persistent HTTP mode

In two PowerShell terminals, set the same temporary INGEST_SECRET environment variable. Generate a value once with [guid]::NewGuid().ToString('N') and enter it at each prompt.

    $env:INGEST_SECRET = Read-Host "Shared demo secret"

Run **py aha_alert.py serve** in the first and **py aha_alert.py simulate** in the second. Stop the receiver with Ctrl+C. This uses the same pql.db as local. The endpoint is POST http://127.0.0.1:8765/events with a JSON batch array under the batch key and a hex HMAC-SHA256 of the request bytes in X-Signature. Keep this teaching server on localhost.

## Optional real Slack delivery

Use an incoming webhook for a test channel. Keep the URL private. With the same shared secret configured, start the receiver in the first terminal using the following commands.

    $env:SLACK_WEBHOOK_URL = [System.Net.NetworkCredential]::new("", (Read-Host "Webhook URL" -AsSecureString)).Password
    py aha_alert.py live

Running **py aha_alert.py simulate** in the second terminal now sends a real synthetic alert to that channel. Live mode uses its own live.db. After stopping the receiver, clear the variable with Remove-Item Env:SLACK_WEBHOOK_URL.

Based on the [Ducktate Stage 4 exercise](https://ducktate.com/learn/gtm-engineering/plg-telemetry/).

## Windows Slack launcher

The optional slack.ps1 launcher reads a Windows user-encrypted webhook from
%LOCALAPPDATA%\TranscribeAI\sales-alerts.dpapi. This credential stays outside Git.
For a new machine use the manual webhook instructions above. The launcher assumes
the original local setup. Running .\slack.ps1 test sends a real Acme Logistics
alert to the configured TranscribeAI channel on first use. It uses slack_test.db
to suppress repeats. Use py test_project.py for offline tests with mocked Slack.
