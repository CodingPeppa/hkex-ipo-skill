# HKEX IPO Monitor Skill

[English](./README.md) | [简体中文](./README.zh-CN.md)

这是一个用于监控港交所 IPO 流程变化的轻量级 Python 工具，同时也可以作为一个本地 skill 使用。它会从港交所官方 JSON 接口和 `New Listing Information` 页面抓取数据，帮助你跟踪递表、PHIP、招股书发布、公开发售和上市时间等关键信息。

## 它能做什么

- 从港交所官方 JSON 数据源抓取主板和 GEM 的 IPO 快照
- 标准化 `active AP`、`active PHIP`、`listed`、`inactive`、`returned` 等阶段
- 抓取官方 `New Listing Information` 页面中的 `announcement`、`prospectus`、`allotment results`
- 从招股书 PDF 中提取 `招股时间`、`价格区间`、`每手股数`、`入场费`、`预计上市日期`
- 将本地快照落盘，方便前后 diff 对比
- 输出 Markdown 摘要，适合直接查看或转发
- 支持 watch 模式，并可选发送到飞书或 Slack
- 支持根据公司名、来源 ID 或股票代码下载公开文件

## 快速开始

```bash
cd /Users/chengxiaohao/Desktop/other_project/hkex-ipo-monitor-skill
./scripts/run_hkex_ipo_monitor.sh scan --save
./scripts/run_hkex_ipo_monitor.sh watch
./scripts/run_hkex_ipo_monitor.sh report
./scripts/run_hkex_ipo_monitor.sh offer-scan --save
./scripts/run_hkex_ipo_monitor.sh offer-report
./scripts/run_hkex_ipo_monitor.sh offer-details
```

## 可选通知

如果你希望在监控到变化时自动推送到飞书：

```bash
export FEISHU_WEBHOOK_URL="https://open.feishu.cn/open-apis/bot/v2/hook/..."
python3 -m hkex_ipo_monitor.cli watch --notify feishu
```

如果你希望推送到 Slack：

```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."
python3 -m hkex_ipo_monitor.cli watch --notify slack
```

## 文件下载

你可以从最近一次保存的快照里匹配公司，并下载其已公开的文件：

```bash
./scripts/run_hkex_ipo_monitor.sh fetch-docs SmartMore
./scripts/run_hkex_ipo_monitor.sh fetch-docs 108311 --list-only
```

## 招股阶段监控

如果你更关心接近公开发售的阶段，建议优先使用 `offer-*` 命令：

```bash
./scripts/run_hkex_ipo_monitor.sh offer-scan --save
./scripts/run_hkex_ipo_monitor.sh offer-watch
./scripts/run_hkex_ipo_monitor.sh offer-report
./scripts/run_hkex_ipo_monitor.sh offer-details
./scripts/run_hkex_ipo_monitor.sh offer-details 2632
```

`offer-*` 命令跟踪的是港交所官方 `New Listing Information` 页面，更适合用于观察已经进入正式招股阶段、离公开认购更近的项目。

`offer-details` 会下载招股书 PDF，并提取最适合打新决策的关键信息，例如：

- 招股起止时间
- 招股价区间
- 每手股数
- 入场费
- 预计上市日期
- 当前申购状态

## 运行方式说明

建议始终通过下面的包装脚本来运行：

```bash
./scripts/run_hkex_ipo_monitor.sh ...
```

这个脚本会自动：

- 初始化本地 `.venv`
- 按需安装 `pypdf`
- 使用本项目环境启动 CLI

这样就不需要修改系统 Python 环境。

## 测试

```bash
cd /Users/chengxiaohao/Desktop/other_project/hkex-ipo-monitor-skill
python3 -m unittest discover -s tests -v
```
