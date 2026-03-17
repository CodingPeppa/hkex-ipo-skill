---
name: hkex-ipo-monitor
description: Monitor HKEX IPO pipeline and official new-listing pages, then extract prospectus details such as offer period, price range, entry fee, and listing date for HK IPO subscription tracking.
argument-hint: <offer-scan|offer-watch|offer-report|offer-details|scan|watch|report|fetch-docs> [options]
allowed-tools: Bash, Read
user-invocable: true
---

# HKEX IPO Monitor

Use this skill when the user cares about Hong Kong IPO subscription timing, prospectuses,
offer periods, entry fees, listing dates, or asks which names are currently open for IPO
application. Prefer the `offer-*` commands for subscription-related work. Use the older
`scan/watch/report` pipeline commands only when the user is asking about AP/PHIP queue
status or application progress before the formal prospectus stage.

## Commands

```bash
cd /Users/chengxiaohao/Desktop/other_project/hkex-ipo-monitor-skill
./scripts/run_hkex_ipo_monitor.sh offer-scan --save
./scripts/run_hkex_ipo_monitor.sh offer-watch
./scripts/run_hkex_ipo_monitor.sh offer-report
./scripts/run_hkex_ipo_monitor.sh offer-details
./scripts/run_hkex_ipo_monitor.sh offer-details 2632
./scripts/run_hkex_ipo_monitor.sh scan --save
./scripts/run_hkex_ipo_monitor.sh watch
./scripts/run_hkex_ipo_monitor.sh report
./scripts/run_hkex_ipo_monitor.sh fetch-docs SmartMore
```

## Workflow

- For `打新/招股/招股书/公开发售/入场费/上市日期` questions:
  run `offer-scan --save` first if you need fresh data, then `offer-details`.
- For `现在有哪些可以申购`:
  run `offer-details` with no filter and summarize the table.
- For a single stock code or company:
  run `offer-details <code-or-name>`.
- For `最近哪些公司刚出招股书`:
  run `offer-report`.
- For `递表/PHIP/排队进度`:
  run `scan/report/watch`, not the `offer-*` commands.

## Notes

- `offer-scan` fetches the official `New Listing Information` tables.
- `offer-watch` compares the latest offering-stage names against the prior saved offering snapshot.
- `offer-report` renders the latest offering-stage summary and diff.
- `offer-details` downloads each matched prospectus PDF and extracts:
  `offer period`, `price range`, `board lot`, `entry fee`, `listing date`, and a simple
  `subscription status`.
- Always use `./scripts/run_hkex_ipo_monitor.sh ...` instead of raw `python3 -m ...`.
  The script bootstraps the local virtual environment and installs `pypdf` when needed.
- `scan/watch/report` are still useful for pre-offering pipeline monitoring:
  `active AP`, `active PHIP`, `listed`, `inactive`, and `returned`.
- `fetch-docs` downloads published document URLs from the latest pipeline snapshot.
