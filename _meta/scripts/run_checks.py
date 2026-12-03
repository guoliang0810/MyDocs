#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_checks.py — 一键检查：日志校验 + 全库审计。

用法:
  python _meta/scripts/run_checks.py [--root <vault>]
退出码: 0 全通过 / 1 log_lint 有不合格 / 2 审计失败
"""
import argparse
import os
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.abspath(os.path.join(HERE, "..", "..")))
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    audit_json = os.path.join(root, "_meta", "last-audit.json")

    print(f"=== run_checks @ {stamp} ===")
    print(f"root: {root}")

    print("\n[1/3] log_lint（日志合格线 6/10）")
    r1 = subprocess.run([sys.executable, os.path.join(HERE, "log_lint.py"), "--root", root],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r1.stdout.rstrip())
    if r1.stderr.strip():
        print("[stderr]", r1.stderr.rstrip()[:500], file=sys.stderr)

    print("\n[2/3] cross_check_600（四源一致性）")
    r3 = subprocess.run([sys.executable, os.path.join(HERE, "cross_check_600.py"),
                         "--root", root],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r3.stdout.rstrip())

    print("\n[3/3] vault_audit（断链 / front matter / 密度）")
    r2 = subprocess.run([sys.executable, os.path.join(HERE, "vault_audit.py"),
                         "--root", root, "--json", audit_json],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(r2.stdout.splitlines()[:6]))
    if r2.returncode != 0:
        print("[stderr]", r2.stderr.rstrip()[:500], file=sys.stderr)

    print("\n=== 结果 ===")
    print("log_lint:     " + ("PASS" if r1.returncode == 0 else "FAIL（存在 <6 分日志或缺失）"))
    print("cross_check:  " + ("PASS" if r3.returncode == 0 else "FAIL（四源不一致）"))
    print("vault_audit:  " + ("OK" if r2.returncode == 0 else "ERROR"))
    print(f"审计快照:     {audit_json}")

    if r1.returncode != 0:
        return 1
    if r3.returncode != 0:
        return 3
    if r2.returncode != 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
