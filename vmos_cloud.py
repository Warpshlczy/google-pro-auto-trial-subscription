#!/usr/bin/env python3
"""VMOS Cloud 云手机 OpenAPI 客户端（V2 SHA-256 签名）。

用法：
    export VMOS_AK=...                 # Access Key ID
    export VMOS_SK=...                 # Secret Access Key

    python3 vmos_cloud.py list                    # 列出云手机
    python3 vmos_cloud.py details  PADCODE        # 实例详情
    python3 vmos_cloud.py root     PADCODE on     # 开/关 ROOT
    python3 vmos_cloud.py adb      PADCODE on     # 开/关 ADB，返回连接信息
    python3 vmos_cloud.py connect  PADCODE        # 开 ADB 并用本机 adb 连接
    python3 vmos_cloud.py shot     PADCODE        # 截图保存到本地
    python3 vmos_cloud.py raw PATH '{"json"}'     # 直接调用任意接口
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HOST = os.environ.get("VMOS_HOST", "https://api.vmoscloud.com")
AK = os.environ.get("VMOS_AK", "")
SK = os.environ.get("VMOS_SK", "")
ADB = os.environ.get("ADB_PATH") or os.path.expanduser(
    "~/Library/Android/sdk/platform-tools/adb")
P = "/vcpcloud/api/padApi"


def call(path: str, payload=None, method: str = "POST") -> dict:
    """按 V2 规范签名并调用接口：sha256(SK + ts + path + body)。"""
    if not AK or not SK:
        sys.exit("请先设置 VMOS_AK / VMOS_SK 环境变量")
    body = ""
    if payload is not None:
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    ts = str(int(time.time()))
    sign = hashlib.sha256((SK + ts + path + body).encode("utf-8")).hexdigest()
    headers = {
        "X-Access-Key": AK,
        "X-Timestamp": ts,
        "X-Sign": sign,
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(
        HOST + path,
        data=body.encode("utf-8") if body else b"",
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            text = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        sys.exit("请求失败：%s" % exc)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        sys.exit("响应不是 JSON：%s" % text[:300])


def show(resp: dict) -> dict:
    code = resp.get("code")
    tag = "OK" if code == 200 else "ERR"
    print("[%s] code=%s msg=%s" % (tag, code, resp.get("msg")))
    return resp.get("data") or {}


def pick_pad(code: str = "") -> str:
    resp = call(P + "/userPadList", {"page": 1, "rows": 50})
    data = show(resp)
    if isinstance(data, list):
        rows = data
    else:
        rows = data.get("records") or data.get("list") or data.get("rows") or []
    if not rows:
        sys.exit("账号下没有云手机实例")
    print("%-16s %-10s %-8s %s" % ("padCode", "状态", "型号", "名称"))
    for r in rows:
        print("%-16s %-10s %-8s %s" % (
            r.get("padCode", "-"), r.get("status", "-"),
            r.get("model", "-"), r.get("padName", r.get("name", "-"))))
    if code:
        return code
    return rows[0].get("padCode", "")


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else "list"
    arg = argv[2] if len(argv) > 2 else ""
    arg2 = argv[3] if len(argv) > 3 else "on"

    if cmd == "list":
        code = pick_pad("")
        print("\n默认实例：%s" % code)
    elif cmd == "details":
        show(call(P + "/padDetails", {"padCode": arg}))
    elif cmd == "root":
        show(call(P + "/switchRoot", {"padCode": arg, "enable": arg2 == "on"}))
    elif cmd == "adb":
        show(call(P + "/openOnlineAdb", {"padCodes": [arg], "openStatus": 1 if arg2 == "on" else 0}))
        data = call(P + "/adb", {"padCode": arg, "enable": arg2 == "on"})
        show(data)
        print(json.dumps(data.get("data") or {}, ensure_ascii=False, indent=1))
    elif cmd == "connect":
        # 1) 打开在线 ADB（参数为 padCodes[] + openStatus）
        show(call(P + "/openOnlineAdb", {"padCodes": [arg], "openStatus": 1}))
        # 2) 取连接信息：command 是 ssh 隧道，key 是 ssh 密码，adb 是 connect 命令
        data = show(call(P + "/adb", {"padCode": arg, "enable": True}))
        ssh_cmd = data.get("command", "")
        ssh_pass = data.get("key", "")
        adb_cmd = data.get("adb", "")
        print("隧道命令: %s" % ssh_cmd)
        print("到期时间: %s" % data.get("expireTime"))
        if not ssh_cmd or not ssh_pass:
            sys.exit("接口没有返回隧道信息")
        # 3) 用 SSH_ASKPASS 非交互喂密码，建立 -L 转发
        with open("/tmp/vmos_key.txt", "w") as f:
            f.write(ssh_pass)
        os.chmod("/tmp/vmos_key.txt", 0o600)
        with open("/tmp/vmos_askpass.sh", "w") as f:
            f.write("#!/bin/sh\ncat /tmp/vmos_key.txt\n")
        os.chmod("/tmp/vmos_askpass.sh", 0o755)
        parts = ssh_cmd.replace("ssh ", "").split()
        env = dict(os.environ, SSH_ASKPASS="/tmp/vmos_askpass.sh",
                   SSH_ASKPASS_REQUIRE="force", DISPLAY=":0")
        args = ["ssh", "-f", "-N",
                "-o", "StrictHostKeyChecking=accept-new",
                "-o", "PreferredAuthentications=password",
                "-o", "PubkeyAuthentication=no",
                "-o", "NumberOfPasswordPrompts=1"] + parts
        res = subprocess.run(args, env=env, capture_output=True, text=True, timeout=90)
        print("ssh rc=%s" % res.returncode)
        if res.returncode != 0:
            print(res.stderr[-400:])
        time.sleep(2)
        # 4) adb connect
        target = adb_cmd.replace("adb connect ", "").strip() or "localhost:49912"
        print(subprocess.run([ADB, "connect", target], capture_output=True, text=True).stdout)
        print(subprocess.run([ADB, "devices"], capture_output=True, text=True).stdout)
        print(subprocess.run([ADB, "-s", target, "shell", "id"],
                             capture_output=True, text=True).stdout)
    elif cmd == "shot":
        data = show(call(P + "/screenshot", {"padCode": arg}))
        print(json.dumps(data, ensure_ascii=False)[:400])
    elif cmd == "raw":
        payload = json.loads(argv[3]) if len(argv) > 3 else None
        print(json.dumps(call(argv[2], payload), ensure_ascii=False, indent=1)[:2000])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
