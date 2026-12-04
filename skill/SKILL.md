---
name: google-pro-trial
description: 全自动开通 Google AI Pro 免费试用叠加（把 12/15/18 个月的试用 SKU 一次性塞进同一个 Play 收银台，当日扣款 ¥0）。当用户要求「开通/续期 Google Pro」「Gemini/AI Pro 试用」「批量管理云手机订阅」「用云手机跑 Play 订阅」时使用；也用于排查该流程中的环境、地区、付款方式问题。
---

# Google AI Pro Trial Stacker · Agent Skill

把账号上所有可用试用 SKU 一次性下单，当日 ¥0，权益取最长档（最长 18 个月）。

## 何时用

- 用户说「开通 Google Pro / AI Pro / Gemini 试用」「续期 Pro」
- 用户给了云手机（VMOS）密钥、Google 账号、虚拟卡，要求「全自动接管」
- 用户要排查：扫不到试用、收银台报错、地区不对、Google One 缺失

## 需要的输入

**优先读预配置**：`~/.gptrial/config.yaml`（模板见 `config.example.yaml`）。
不存在时逐项询问用户，**一次问完，不要来回确认**：

| # | 字段 | 说明 |
|---|---|---|
| 1 | `vmos.ak` / `vmos.sk` | VMOS 控制台「开发者 → API」 |
| 2 | `vmos.pad_code` | 实例编号；留空则自动取第一台 |
| 3 | `google.email` / `google.password` | 最终确认时 Google 会要求输入 |
| 4 | `google.totp_secret` | 开了 2FA 才需要（Base32）；`2fa: off` 则留空 |
| 5 | `card.number` / `exp` / `cvv` | 付款卡 |
| 6 | `card.name` / `address1` / `city` / `state` / `zip` / `country` | 必须与发卡行登记完全一致 |
| 7 | `region` | `JP` / `US`，决定扫哪些 SKU |

敏感字段只写进 `~/.gptrial/config.yaml`（`chmod 600`），**不要回显、不要写进日志、不要提交到仓库**。

## 执行链

```
1  读 config → 校验必填
2  vmos_cloud.py connect <pad_code>      # root/adb/隧道/adb connect 一条命令
3  adb devices 确认在线，adb shell id 须为 uid=0
4  _plan_a_lib/plan_a_envcheck.py        # 7 项自检
5  缺 Google One → am start market://details?id=... 后点 Install
6  pro_trials.py --scan                  # 只读，先看能拿几档
7  扫不到 → 停止，按「失败处理」报告，不要盲目下单
8  pro_trials.py                         # 拉起同一个收银台
9  核对：标题含 "+N more"、Today = ¥0、付款方式正确
10 若 auto_confirm=true：点 Subscribe ×2，输密码（必要时生成 TOTP）
11 核验 Google One 首页出现 Current plan / Member since
12 结果写入 ~/.gptrial/runs/<date>.json，回报到期日与首次扣费日
```

一键驱动：

```bash
python3 skill/auto_run.py                      # 用 ~/.gptrial/config.yaml
python3 skill/auto_run.py --config ./my.yaml   # 指定配置
python3 skill/auto_run.py --scan-only          # 只扫不下单
```

## 必须人工把关的一步

`auto_confirm: false`（默认）时，脚本停在收银台，由用户自己点两次【订阅】。
`auto_confirm: true` 时脚本会代点，但**必须先让用户明确确认**「可以下单」，并把核对结果（金额 ¥0、档位数、付款卡后四位）报给用户后再执行。

## 失败处理

| 现象 | 判断 | 动作 |
|---|---|---|
| 扫到 0 档 | 账号已用过试用，或地区不对 | 停；报告地区与建议换号 |
| 只有 `g1.ai.pro` 全价 | 港区账号 | 停；换 JP/US 账号 |
| `OR-CCSEH-21` | 卡 BIN 与地区不符 / 地址不一致 | 停；让用户核对卡与地址 |
| 缺 Google One | 镜像未预装 | 自动从 Play 安装后重跑自检 |
| 设备不在线 | 隧道过期（24h） | 重跑 connect |
| `root` 返回 1104 | 无害 | 以 `adb shell id` 为准 |

## 边界

- 试用是**每账号每 SKU 一次性**，不能无限续；换号才重置
- 同一张卡不要给第二个账号开试用，否则试用不下发或被撤销
- 不代用户签任何需要额外付费的订阅；只在 Today = 0 时下单
- 首次扣费日前取消可避免扣款，脚本只负责把日期报清楚

## 参考

- 完整中文流程：`docs/开通流程.md`
- 扫描/下单实现：`pro_trials.py`
- 云手机 API：`vmos_cloud.py`
