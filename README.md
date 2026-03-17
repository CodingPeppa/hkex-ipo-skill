# HKEX IPO Monitor Skill

[English](./README.md) | [简体中文](./README.zh-CN.md)

A small Python tool and skill scaffold for monitoring Hong Kong IPO pipeline
changes from official HKEX JSON endpoints.

## What it does

- Fetches Main Board and GEM IPO snapshots from official HKEX JSON feeds
- Normalizes `active AP`, `active PHIP`, `listed`, `inactive`, and `returned`
- Fetches official new-listing pages for `announcements`, `prospectuses`, and `allotment results`
- Extracts `offer period`, `price range`, `board lot`, `entry fee`, and `listing date` from prospectuses
- Saves local snapshots for diffing
- Produces Markdown summaries
- Supports watch mode with optional Feishu or Slack notifications
- Can download published documents for a matched company from the latest snapshot

## Quick start

```bash
cd /Users/chengxiaohao/Desktop/other_project/hkex-ipo-monitor-skill
./scripts/run_hkex_ipo_monitor.sh scan --save
./scripts/run_hkex_ipo_monitor.sh watch
./scripts/run_hkex_ipo_monitor.sh report
./scripts/run_hkex_ipo_monitor.sh offer-scan --save
./scripts/run_hkex_ipo_monitor.sh offer-report
./scripts/run_hkex_ipo_monitor.sh offer-details
```

## Optional notifications

```bash
export FEISHU_WEBHOOK_URL="https://open.feishu.cn/open-apis/bot/v2/hook/..."
python3 -m hkex_ipo_monitor.cli watch --notify feishu
```

```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."
python3 -m hkex_ipo_monitor.cli watch --notify slack
```

## Document download

```bash
./scripts/run_hkex_ipo_monitor.sh fetch-docs SmartMore
./scripts/run_hkex_ipo_monitor.sh fetch-docs 108311 --list-only
```

## Offering-stage monitoring

```bash
./scripts/run_hkex_ipo_monitor.sh offer-scan --save
./scripts/run_hkex_ipo_monitor.sh offer-watch
./scripts/run_hkex_ipo_monitor.sh offer-report
./scripts/run_hkex_ipo_monitor.sh offer-details
./scripts/run_hkex_ipo_monitor.sh offer-details 2632
```

`offer-*` commands track the official HKEX `New Listing Information` pages and
are the better fit when you care about the formal prospectus stage that is
closer to public subscription.

`offer-details` downloads the prospectus PDF and extracts the fields most useful
for IPO subscription decisions.

The wrapper script bootstraps a local `.venv` and installs `pypdf` automatically
when needed, so you do not need to modify the system Python environment.

## Testing

```bash
cd /Users/chengxiaohao/Desktop/other_project/hkex-ipo-monitor-skill
python3 -m unittest discover -s tests -v
```
