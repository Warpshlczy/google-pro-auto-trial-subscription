#!/usr/bin/env python3
"""Google AI Pro 试用叠加 · 全自动驱动

用法：
    python3 skill/auto_run.py                     # 读 ~/.gptrial/config.yaml
    python3 skill/auto_run.py --config ./my.yaml
    python3 skill/auto_run.py --scan-only         # 只扫描，不拉起收银台

流程：连接云手机 → 环境自检 → 补 Google One → 扫描 → 拉起收银台
      →（可选）代点订阅 + 输密码 → 核验 Google One → 落盘结果

安全：auto_confirm=false 时脚本不会点任何付款按钮，停在收银台等人工确认。
"""

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("缺少依赖：pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
HOME_CFG = Path.home() / ".gptrial" / "config.yaml"
RUNS_DIR = Path.home() / ".gptrial" / "runs"
GOOGLE_ONE_PKG = "com.google.android.apps.subscriptions.red"


# ---------------------------------------------------------------- 基础工具

def log(msg):
    print(msg, flush=True)


def die(msg):
    log("[X] " + msg)
    sys.exit(1)


def sh(cmd, timeout=600, env=None, cwd=None):
    return subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True,
                          text=True, timeout=timeout, env=env, cwd=cwd)


def adb_bin():
    found = shutil.which("adb")
    if found:
        return found
    for cand in (Path.home() / "Library/Android/sdk/platform-tools/adb",
                 Path("/usr/local/bin/adb"), Path("/opt/homebrew/bin/adb")):
        if cand.exists():
            return str(cand)
    die("找不到 adb，请把 platform-tools 加入 PATH")


class Device:
    def __init__(self, serial):
        self.adb = adb_bin()
        self.serial = serial

    def run(self, *args, timeout=120):
        return sh([self.adb, "-s", self.serial] + list(args), timeout=timeout).stdout

    def shell(self, cmd, timeout=120):
        return sh([self.adb, "-s", self.serial, "shell", cmd], timeout=timeout).stdout

    def dump(self):
        self.shell("uiautomator dump /sdcard/_ui.xml")
        xml = self.shell("cat /sdcard/_ui.xml")
        nodes = []
        for n in re.findall(r"<node[^>]*>", xml):
            label = ""
            for attr in ("text", "content-desc"):
                m = re.search(attr + r'="([^"]*)"', n)
                if m and m.group(1).strip():
                    label = m.group(1).strip()
                    break
            b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if label and b:
                x1, y1, x2, y2 = map(int, b.groups())
                nodes.append({"text": label,
                              "center": ((x1 + x2) // 2, (y1 + y2) // 2)})
        return nodes

    def tap(self, xy):
        self.shell("input tap %d %d" % xy)

    def tap_text(self, *keywords, exact=False):
        for n in self.dump():
            if (n["text"] in keywords) if exact else any(k in n["text"] for k in keywords):
                self.tap(n["center"])
                log("    点击 %r" % n["text"][:40])
                return True
        return False

    def type_text(self, value):
        safe = value.replace(" ", "%s").replace("'", "")
        self.shell('input text "%s"' % safe)

    def package_installed(self, pkg):
        return pkg in self.shell("pm list packages")


# ---------------------------------------------------------------- TOTP

def totp(secret, digits=6, step=30):
    key = base64.b32decode(secret.replace(" ", "").upper() + "=" * (-len(secret) % 8))
    counter = struct.pack(">Q", int(time.time()) // step)
    digest = hmac.new(key, counter, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10 ** digits)).zfill(digits)


# ---------------------------------------------------------------- 配置

def load_config(path):
    p = Path(path).expanduser()
    if not p.exists():
        die("找不到配置文件 %s（复制 skill/config.example.yaml 后填写）" % p)
    cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    missing = []
    if not cfg.get("vmos", {}).get("ak"):
        missing.append("vmos.ak")
    if not cfg.get("vmos", {}).get("sk"):
        missing.append("vmos.sk")
    if not cfg.get("google", {}).get("email"):
        missing.append("google.email")
    if missing:
        die("配置缺字段：" + ", ".join(missing))
    return cfg


# ---------------------------------------------------------------- 各步骤

def connect_device(cfg):
    ak = cfg["vmos"]["ak"]
    sk = cfg["vmos"]["sk"]
    pad = cfg["vmos"].get("pad_code") or ""
    env = dict(os.environ, VMOS_AK=ak, VMOS_SK=sk,
               ADB_PATH=adb_bin(), PYTHONPATH=str(ROOT / "_plan_a_lib"))
    args = [sys.executable, str(ROOT / "vmos_cloud.py"), "connect"] + ([pad] if pad else [])
    out = sh(args, timeout=300, env=env, cwd=str(ROOT))
    text = out.stdout + out.stderr
    log(text[-800:])
    m = re.search(r"connected to (\S+)", text) or re.search(r"(\d+\.\d+\.\d+\.\d+:\d+)\s+device", text)
    if not m:
        die("ADB 连接失败，检查云手机是否开机、ADB 是否已开启")
    serial = m.group(1)
    dev = Device(serial)
    uid = dev.shell("id").strip()
    log("[OK] 设备 %s · %s" % (serial, uid.split()[0] if uid else "unknown"))
    if "uid=0" not in uid:
        die("未获得 root（期望 uid=0）")
    return dev


def envcheck():
    env = dict(os.environ, PATH="%s:%s" % (Path(adb_bin()).parent, os.environ.get("PATH", "")),
               PYTHONPATH=str(ROOT / "_plan_a_lib"))
    out = sh([sys.executable, str(ROOT / "_plan_a_lib" / "plan_a_envcheck.py")],
             timeout=300, env=env, cwd=str(ROOT))
    text = out.stdout + out.stderr
    log(text[-600:])
    return "环境就绪" in text or "未通过 1 项" in text


def ensure_google_one(dev):
    if dev.package_installed(GOOGLE_ONE_PKG):
        log("[OK] Google One 已安装")
        return True
    log("... 安装 Google One")
    dev.shell('am start -a android.intent.action.VIEW -d '
              '"market://details?id=%s"' % GOOGLE_ONE_PKG)
    time.sleep(10)
    if not dev.tap_text("Install", "安装"):
        log("[!] 没找到 Install 按钮，请在设备上手动安装")
        return False
    for _ in range(24):
        time.sleep(5)
        if dev.package_installed(GOOGLE_ONE_PKG):
            log("[OK] Google One 安装完成")
            return True
    log("[!] Google One 安装超时")
    return False


def run_scan():
    env = dict(os.environ, PATH="%s:%s" % (Path(adb_bin()).parent, os.environ.get("PATH", "")),
               PYTHONPATH=str(ROOT / "_plan_a_lib"))
    out = sh([sys.executable, str(ROOT / "pro_trials.py"), "--scan"],
             timeout=600, env=env, cwd=str(ROOT))
    text = out.stdout + out.stderr
    log(text[-1200:])
    m = re.search(r"共\s*(\d+)\s*份", text)
    return int(m.group(1)) if m else 0


def launch_checkout():
    env = dict(os.environ, PATH="%s:%s" % (Path(adb_bin()).parent, os.environ.get("PATH", "")),
               PYTHONPATH=str(ROOT / "_plan_a_lib"))
    out = sh([sys.executable, str(ROOT / "pro_trials.py")], timeout=600, env=env, cwd=str(ROOT))
    text = out.stdout + out.stderr
    log(text[-900:])
    return "收银台已拉起" in text


def read_checkout(dev):
    info = {"items": 0, "today": "", "card": ""}
    for n in dev.dump():
        t = n["text"]
        if re.search(r"\+\d+\s*more", t):
            info["items"] = int(re.search(r"\+(\d+)", t).group(1)) + 1
        if t.startswith("¥") or t.startswith("$") or t.startswith("US$"):
            if not info["today"]:
                info["today"] = t
        if re.search(r"(Visa|Mastercard)-?\d{4}", t):
            info["card"] = t
    return info


def confirm_purchase(dev, cfg):
    for step in (1, 2):
        if not dev.tap_text("Subscribe", "订阅"):
            die("第 %d 次没找到 Subscribe 按钮" % step)
        time.sleep(5)
        if step == 1:
            page = " ".join(n["text"] for n in dev.dump())
            if "won't be charged" not in page and "不收费" not in page and "取消" not in page:
                die("确认页缺少取消说明，已中止（避免误扣费）")
            log("[OK] 最终确认页核对通过")
    time.sleep(4)
    nodes = dev.dump()
    if any("password" in n["text"].lower() or "密码" in n["text"] for n in nodes):
        pwd = cfg["google"].get("password") or ""
        if not pwd:
            die("Google 要求输入密码，但配置里没有 google.password")
        dev.type_text(pwd)
        time.sleep(1)
        if not dev.tap_text("Verify", "下一步", "Next", "验证"):
            dev.shell("input keyevent 66")
        time.sleep(6)
        if cfg["google"].get("2fa") == "totp":
            secret = cfg["google"].get("totp_secret", "")
            if secret:
                if dev.tap_text("Try another way", "其他方式"):
                    time.sleep(3)
                    dev.tap_text("Authenticator", "验证器")
                    time.sleep(3)
                dev.type_text(totp(secret))
                time.sleep(1)
                dev.tap_text("Next", "下一步", "Verify", "验证")
                time.sleep(6)
    log("[OK] 已提交，等待处理（15 秒内不要断网）")
    time.sleep(15)


def verify(dev, attempts=12):
    dev.shell("am force-stop %s" % GOOGLE_ONE_PKG)
    dev.shell("monkey -p %s -c android.intent.category.LAUNCHER 1" % GOOGLE_ONE_PKG)
    for i in range(attempts):
        time.sleep(6)
        page = " ".join(n["text"] for n in dev.dump())
        if "Google AI" in page and ("Pro" in page or "5 TB" in page):
            since = re.search(r"Member since\s*([0-9]{1,2}\s+\w+\s+[0-9]{4})", page)
            log("[OK] 已开通：%s" % (since.group(1) if since else "Google AI Pro"))
            return True
        log("    核验 %d/%d ..." % (i + 1, attempts))
    return False


def save_run(result):
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / ("%s.json" % datetime.now().strftime("%Y%m%d-%H%M%S"))
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(path, 0o600)
    log("[OK] 结果写入 %s" % path)


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HOME_CFG))
    ap.add_argument("--scan-only", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config)
    rt = cfg.get("runtime") or {}
    log("=" * 60)
    log("  Google AI Pro 试用叠加 · 自动驱动")
    log("=" * 60)
    log("账号 %s  地区 %s  auto_confirm=%s"
        % (cfg["google"]["email"], cfg.get("region", "?"), rt.get("auto_confirm", False)))

    dev = connect_device(cfg)
    envcheck()
    if not ensure_google_one(dev):
        die("Google One 未就绪")

    count = run_scan()
    if count <= 0:
        die("扫描到 0 份试用：账号已用过试用，或地区不对（港区无 g1.2tb.ai.*）")
    log("[OK] 可用试用 %d 份" % count)
    if args.scan_only:
        return

    if not launch_checkout():
        die("收银台未拉起")

    info = read_checkout(dev)
    log("收银台：%d 项 · Today %s · 卡 %s"
        % (info["items"], info["today"] or "?", info["card"] or "?"))
    if info["today"] and info["today"].strip() not in ("¥0", "$0", "US$0", "¥0.00", "$0.00"):
        die("Today 不是 0（%s），疑似命中全价档，已中止" % info["today"])

    if not rt.get("auto_confirm"):
        log("\n收银台已就绪，auto_confirm=false —— 请在设备上手动点两次【订阅】并输入密码。")
        log("完成后重新运行本脚本并加 --scan-only 之外的方式核验，或直接看 Google One。")
        save_run({"stage": "checkout_ready", "items": info["items"],
                  "today": info["today"], "card": info["card"]})
        return

    confirm_purchase(dev, cfg)
    ok = verify(dev, int(rt.get("verify_attempts", 12)))
    save_run({"stage": "done" if ok else "unverified",
              "items": info["items"], "today": info["today"],
              "card": info["card"], "region": cfg.get("region")})
    if not ok:
        die("已提交但未核验到 Pro 计划，请手动打开 Google One 确认")


if __name__ == "__main__":
    main()
