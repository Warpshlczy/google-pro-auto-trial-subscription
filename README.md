# Google AI Pro 自动免费试用叠加器

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Android](https://img.shields.io/badge/Android-13-3DDC84?logo=android&logoColor=white)
![成本](https://img.shields.io/badge/%E6%88%90%E6%9C%AC-%C2%A57--16-brightgreen)
![时长](https://img.shields.io/badge/%E8%AF%95%E7%94%A8-12%20%7C%2015%20%7C%2018%20%E4%B8%AA%E6%9C%88-blue)
![当日](https://img.shields.io/badge/%E5%BD%93%E6%97%A5%E6%89%A3%E6%AC%BE-%C2%A50-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-ff6a3d?style=for-the-badge" alt="简体中文"></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-2f81f7?style=for-the-badge" alt="English"></a>
</p>

<p align="center">
  <b>简体中文</b> · <a href="README.en.md">English</a>
</p>

> 这是个人谷歌邮箱号一次性 0 元长期白嫖 Google AI Pro 并叠加免费试用的方法（反重力/gemini），开通时长不定，最长可一次性拿 **18 个月** AI Pro（5 TB）。仅限非中国大陆及港澳地区谷歌号。

---

## ✨ 它做什么

| |
|---|
| 扫描账号上 18 个候选 SKU |
| 只保留带免费试用的档位 |
| 剔除 15 个月档（拉起收银台必失败） |
| 按时长排序，最长的排在最后 |
| 一次性拉起**同一个** Play 收银台 |
| 你点两次【订阅】，完事 |
| 回查 Google One 确认真的开通 |

**为什么可行**：每个 SKU 是独立订阅品，各自带一次性试用资格，同一账号可同时持有多个；权益按**最长**那份算，不是相加。

---

## 📦 需要准备什么

### 1. 账号

| 项目 | 要求 | 说明 |
|---|---|---|
| Google 账号 | 未用过 AI Pro 试用 | 优先**日区 / 美区** |
| Play 地区 | 日区 / 美区 | 港区没有 `g1.2tb.ai.*` 系列试用 |
| 账号密码 | 已知 | 最终确认时 Google 会要求输入 |
| 两步验证 | 关闭，或使用验证器 App | 短信 2FA 会阻断自动化 |

> 查地区：打开 `play.google.com/settings`，看「国家/地区和个人资料」一行。

### 2. 付款方式

| 路径 | 成本 | 前提 |
|---|---|---|
| 已有本地卡 | ¥0 | 发卡地区须与账号地区一致 |
| 买账号（日区/美区） | **¥4–6** | 自行搜索「日区 Google 账号 购买」 |
| 自己绑低价虚拟卡 | **¥1–14** / 张 | Nobepay / Fomepay / WildCard / VVCard |
| 有当地身份 | ¥0 | Privacy.com / Revolut / Kyash / Vandle |

**全新采购合计：¥7–16 · 已有账号与卡：¥0**

### 3. 设备

| 方案 | 平台 | 成本 | ROOT | ADB |
|---|---|---|---|---|
| **VMOS 云手机** ⭐ | 浏览器控制台 | 6 小时免费 | ✅ 控制台开关 | ✅ 控制台开关 |
| MuMu 模拟器 | Windows / macOS | 免费 | ✅ 设置里开 | ✅ 设置里开 |
| LDPlayer | 仅 Windows | 免费 | ✅ 设置里开 | ✅ 设置里开 |

```
VMOS      https://www.vmoscloud.com/
MuMu      https://mumu.163.com/        （Windows）
MuMu Pro  https://mumu.163.com/mac/    （macOS）
LDPlayer  https://www.ldplayer.net/
```

### 4. 本机

| 项目 | 版本 | 说明 |
|---|---|---|
| Python | 3.9+ | 实测 3.13 |
| frida | **16.5.9** | 17.x 会被自检判失败 |
| adb | platform-tools | 非 Windows **必须放进 `PATH`** |
| `module_910.apk` | 随包提供 | 勿替换 |

---

## 🛠 两种用法

```
┌─────────────────────────────┬──────────────────────────────────┐
│  A. 自己操作                 │  B. 让 Agent 全自动接管           │
│  python pro_trials.py        │  skill: google-pro-trial          │
│  你点订阅 + 输密码            │  Agent 全干，你只确认付款页        │
│  约 40 分钟，全程可控          │  可预配置，之后不再追问            │
└─────────────────────────────┴──────────────────────────────────┘
```

---

## A. 自己操作

```bash
# 0) 装依赖
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export PATH=$HOME/Library/Android/sdk/platform-tools:$PATH

# 1) 连设备 —— 云手机
export VMOS_AK=<AK> VMOS_SK=<SK>
python3 vmos_cloud.py connect <PAD_CODE>

# 2) 环境自检
python3 _plan_a_lib/plan_a_envcheck.py      # 全部 [OK] 再往下走
#    缺 Google One？从 Play 装：
#    adb shell am start -a android.intent.action.VIEW \
#      -d "market://details?id=com.google.android.apps.subscriptions.red"

# 3) 只读扫描（不拉起任何页面）
python3 pro_trials.py --scan

# 4) 真正下单 —— 拉起收银台，然后你自己点两次【订阅】并输密码
python3 pro_trials.py
```

**核验**：Google One 首页出现 `Current plan: Google AI Pro (5 TB)` 与 `Member since`。

完整中文流程见 **[开通流程.md](开通流程.md)**。

---

## B. 让 Agent 全自动接管

技能定义在 **[skill/SKILL.md](skill/SKILL.md)**。它会先问齐需要的输入，然后跑完整条链。

### 它会问你要什么

| # | 项目 | 用途 | 预配置替代 |
|---|---|---|---|
| 1 | VMOS `AK` + `SK` | 驱动云手机（ROOT / ADB） | `~/.gptrial/config.yaml` |
| 2 | Google 账号 + 密码 | 最终确认那一步要用 | 同一文件 |
| 3 | 2FA 密钥（TOTP）或填 "off" | 开了 2FA 时自动生成验证码 | 同一文件 |
| 4 | 卡号 / 有效期 / CVV | 绑定付款方式 | 同一文件 |
| 5 | 持卡人姓名 + 完整地址 | 必须与发卡行登记字符级一致 | 同一文件 |
| 6 | 地区（JP / US） | 决定扫哪些 SKU | 同一文件 |

> **建议先配好**：把 `config.yaml` 放到 `~/.gptrial/`（模板见 `skill/config.example.yaml`），之后 Agent 直接读，不再追问。

### 它执行的链

```
读配置 → 列云手机 → 开 ROOT → 开 ADB → 建 SSH 隧道 → adb connect
→ 环境自检（python/frida/adb/设备/ROOT/Play/Google One/计费模块）
→ 缺 Google One 则自动安装
→ pro_trials.py --scan        （只读，先看能拿几档）
→ pro_trials.py               （拉起同一个收银台，当日 ¥0）
→ Agent 点两次【订阅】，填密码 / TOTP
→ 核验 Google One 计划 → 结果写入 ~/.gptrial/runs/<日期>.json
```

### 为什么选云手机 + ADB

```
换实例 = 换设备指纹 + 换出口 IP，账号之间不串
不占本机内存与显卡
6 小时免费试用足够跑完（全程约 40 分钟）
订阅挂在 Google 账号上，实例回收不影响权益
```

---

## 💰 成本表

| 场景 | 一次性成本 | 权益时长 |
|---|---|---|
| 全新采购：账号（¥4–6）+ 新卡（¥1–10） | **¥7–16** | 12 / 15 / 18 个月 |
| 已有账号 + 已有卡 | **¥0** | 12 / 15 / 18 个月 |
| 官方直接购买 | ¥2,900 / 月 | 按月计费，无试用 |

---

## ⚠️ 边界

| |
|---|
| Agent **不会**在你未确认时点最终付款按钮 |
| 试用是**每账号每 SKU 一次性**，不能无限续 |
| 同一张卡挂多个账号会导致试用被撤销 |
| 首次扣费日前取消，否则按全价 |

---

## 📁 目录

```
GoogleProTrial/
├── README.md                ← 简体中文（本文件，主文档）
├── README.en.md             ← English
├── 开通流程.md               ← 完整中文分步流程
├── pro_trials.py            ← 扫描 + 拉起收银台
├── vmos_cloud.py            ← 云手机 API 客户端（ROOT / ADB / 隧道）
├── _plan_a_lib/             ← 环境自检 + 计费模块（module_910.apk）
├── skill/
│   ├── SKILL.md             ← Agent 技能定义
│   ├── config.example.yaml  ← 预配置模板
│   └── auto_run.py          ← 一键自动驱动
└── *.bat                    ← Windows 一键脚本
```

---

## 🧯 常见问题

| 现象 | 处理 |
|---|---|
| 报「找不到 adb」 | `export PATH=<platform-tools>:$PATH` |
| frida 自检失败 | `pip install frida==16.5.9` |
| 设备列表为空 | 重跑 `vmos_cloud.py connect <PAD_CODE>` |
| `root` 返回 `1104` | 无害 —— 以 `adb shell id` 是否为 0 为准 |
| 缺 Google One | 按第 2 步从 Play 安装 |
| 扫描结果为空 | 账号用过试用，或地区不对 |
| 只有 `g1.ai.pro` 全价档 | 港区账号 → 换日区 / 美区 |
| 收银台报 `OR-CCSEH-21` | 卡 BIN 与账号地区不符，或地址不一致 |

---

## 📜 许可

MIT。仅用于个人账号管理；请自行遵守所在地区适用的 Google 服务条款。
