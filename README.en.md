# Google AI Pro Trial Stacker

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Android](https://img.shields.io/badge/Android-13-3DDC84?logo=android&logoColor=white)
![Cost](https://img.shields.io/badge/Cost-%241%E2%80%932-brightgreen)
![Trial](https://img.shields.io/badge/Trial-12%20%7C%2015%20%7C%2018%20months-blue)
![Today](https://img.shields.io/badge/Today-Pay%20%240-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-ff6a3d?style=for-the-badge" alt="简体中文"></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-2f81f7?style=for-the-badge" alt="English"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b>
</p>

> Stack every available Google AI Pro free-trial SKU into **one** Play checkout and pay **$0 today**, getting up to **18 months** of Google AI Pro (5 TB). Total cost for a fresh run: **$1–2**. Zero if you already own an account and a card.

---

## ✨ What it does

| |
|---|
| Scans 18 candidate SKUs on your Play account |
| Keeps only those with a free trial |
| Drops the 15-month tier (always fails at checkout) |
| Sorts by duration, longest last |
| Opens **one** Play checkout with all of them |
| You tap Subscribe twice, done |
| Verifies the plan actually activated |

**Why it works**: Each SKU is an independent subscription product with its own one-time trial entitlement, so several can be held by the same account at once. Effective benefit = the **longest** trial, not the sum.

---

## 📦 Prerequisites

### 1. Account

| Item | Requirement | Note |
|---|---|---|
| Google account | Never used an AI Pro trial | Region **JP or US** preferred |
| Play region | JP / US | HK accounts get **no** `g1.2tb.ai.*` trials |
| Password | Known | Google asks for it at final confirm |
| 2FA | Disabled or app-based | SMS 2FA blocks automation |

> Check region: open `play.google.com/settings` → country/region row shows the region.

### 2. Payment

| Path | Cost (USD) | Requirement |
|---|---|---|
| Existing local card | $0 | Must match account region |
| Bought account (JP/US) | **$0.5–1** | Search "日区 Google 账号" / "US Google account" |
| Low-fee virtual card | **$0.2–2** per card | Nobepay / Fomepay / WildCard / VVCard |
| Local identity available | $0 | Privacy.com / Revolut / Kyash / Vandle |

**Total for a fresh run: $1–2 · Existing account + card: $0**

### 3. Device

| Option | Platform | Cost | Root | ADB |
|---|---|---|---|---|
| **VMOS cloud phone** ⭐ | Browser console | 6 h free trial | ✅ toggle | ✅ toggle |
| MuMu emulator | Win / macOS | Free | ✅ in settings | ✅ in settings |
| LDPlayer | Windows only | Free | ✅ in settings | ✅ in settings |

```
VMOS      https://www.vmoscloud.com/
MuMu      https://mumu.163.com/        (Windows)
MuMu Pro  https://mumu.163.com/mac/    (macOS)
LDPlayer  https://www.ldplayer.net/
```

### 4. Host

| Item | Version | Note |
|---|---|---|
| Python | 3.9+ | 3.13 tested |
| frida | **16.5.9** | 17.x fails the self-check |
| adb | platform-tools | **must be in `PATH`** on non-Windows |
| `module_910.apk` | bundled | do not replace |

---

## 🛠 Two ways to run

```
┌─────────────────────────────┬──────────────────────────────────┐
│  A. Manual                  │  B. Agent auto-takeover           │
│  python pro_trials.py        │  skill: google-pro-trial          │
│  You tap subscribe + type pw │  Agent does everything, you only  │
│  ~40 min, full control       │  approve the payment sheet        │
└─────────────────────────────┴──────────────────────────────────┘
```

---

## A. Manual

```bash
# 0) deps
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export PATH=$HOME/Library/Android/sdk/platform-tools:$PATH

# 1) device — cloud phone
export VMOS_AK=<AK> VMOS_SK=<SK>
python3 vmos_cloud.py connect <PAD_CODE>

# 2) sanity
python3 _plan_a_lib/plan_a_envcheck.py      # all [OK] before continuing
#    missing Google One? install from Play:
#    adb shell am start -a android.intent.action.VIEW \
#      -d "market://details?id=com.google.android.apps.subscriptions.red"

# 3) dry scan (read-only, opens nothing)
python3 pro_trials.py --scan

# 4) real run — opens checkout, then YOU tap Subscribe twice + type password
python3 pro_trials.py
```

**Verify**: Google One shows `Current plan: Google AI Pro (5 TB)` + `Member since`.

Full step-by-step: **[docs/开通流程.md](docs/开通流程.md)** (Chinese, detailed).

---

## B. Agent auto-takeover

The skill lives in **[skill/SKILL.md](skill/SKILL.md)**. It asks for what it needs, then runs the whole chain.

### What it will ask you

| # | Item | Why | Pre-config alternative |
|---|---|---|---|
| 1 | VMOS `AK` + `SK` | drive the cloud phone (root/ADB) | `~/.gptrial/config.yaml` |
| 2 | Google account + password | final confirm step | same file |
| 3 | 2FA secret (TOTP) or "off" | generate codes if 2FA is on | same file |
| 4 | Card number / expiry / CVV | add payment method | same file |
| 5 | Billing name + full address | card must match issuer exactly | same file |
| 6 | Region (JP/US) | pick the right SKUs | same file |

> **Prefer configuring first**: drop a `config.yaml` in `~/.gptrial/` (see `skill/config.example.yaml`), then the agent reads it and never asks again.

### Flow it executes

```
config load → VMOS list → root on → ADB on → ssh tunnel → adb connect
→ envcheck (python/frida/adb/device/root/Play/Google One/module)
→ install Google One if missing
→ pro_trials.py --scan        (read-only, shows what you'd get)
→ pro_trials.py               (opens ONE checkout, $0 today)
→ agent taps Subscribe ×2, fills password/TOTP
→ verify Google One plan → write result to ~/.gptrial/runs/<date>.json
```

### Why cloud phone + ADB

```
new instance = new device fingerprint + new egress IP, no account linkage
zero memory/GPU cost on your own machine
6 h free trial is enough (whole run ≈ 40 min)
the subscription lives on the Google account, instance recycling is harmless
```

---

## 💰 Cost sheet

| Scenario | One-time (USD) | Duration |
|---|---|---|
| New account ($0.5–1) + new card ($0.2–1.5) | **$1–2** | 12 / 15 / 18 months |
| Existing account + existing card | **$0** | 12 / 15 / 18 months |
| Official price | $400 / month | monthly, no trial |

> USD figures at ≈¥7.1 per dollar; the Chinese README quotes RMB directly.

---

## ⚠️ Boundaries

| |
|---|
| The agent **never** taps the final payment confirmation without your approval |
| Trials are **one-time per account per SKU** — no infinite renewal |
| Reusing one card across accounts voids trials |
| Cancel before the first charge date or you pay full price |

---

## 📁 Layout

```
GoogleProTrial/
├── README.md                ← 简体中文 (main doc)
├── README.en.md             ← English (this file)
├── LICENSE                  ← MIT
├── docs/
│   ├── 开通流程.md           ← full Chinese step-by-step
│   └── 使用说明.md           ← Windows one-click usage notes
├── windows/
│   ├── 00-环境自检与修复.bat
│   ├── 01-一键安装环境.bat
│   ├── 02-只扫描不开单.bat
│   └── 03-开通Pro试用叠加.bat
├── pro_trials.py            ← scanner + checkout launcher
├── vmos_cloud.py            ← cloud phone API client (root/ADB/tunnel)
├── setup_env.py             ← adb / frida auto-installer
├── requirements.txt         ← frida==16.5.9 + PyYAML
├── _plan_a_lib/             ← envcheck + billing module (module_910.apk)
└── skill/
    ├── SKILL.md             ← agent skill definition
    ├── config.example.yaml  ← pre-config template
    └── auto_run.py          ← one-shot automated driver
```

---

## 🧯 Troubleshooting

| Symptom | Fix |
|---|---|
| `adb.exe not found` | `export PATH=<platform-tools>:$PATH` |
| frida check fails | `pip install frida==16.5.9` |
| No devices | re-run `vmos_cloud.py connect <PAD_CODE>` |
| `root` returns `1104` | harmless — check `adb shell id` is `0` |
| Missing Google One | install from Play (step 2) |
| Scan returns nothing | account used trials already, or wrong region |
| Only `g1.ai.pro` full price | HK account → switch to JP/US |
| `OR-CCSEH-21` at checkout | card BIN ≠ account region, or address mismatch |

---

## 📜 License

MIT. For personal account administration only; you are responsible for complying with Google's Terms of Service in your jurisdiction.
