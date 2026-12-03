"""Day 文件压缩：删除重复的教师提示/学生材料，插入 3 行速查表。"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\liuguoliang\Desktop\MyDocs\220-AI工程与智能体学习\020-agent学习教程\每日")

FAULTS = {
    "01": "端口占用 → 换端口/杀进程",
    "02": "401 → 检查 Key/环境变量",
    "03": "死循环 → 加最大步数",
    "04": "参数错 → schema 校验",
    "05": "路径穿越 → resolve + 前缀校验",
    "06": "顺序错 → 目录中间件放最前",
    "07": "目录串 → 按 thread_id 解析",
    "08": "摘要丢关键 → pinned 约束",
    "09": "记忆污染 → 来源 + TTL",
    "10": "404/500 混用 → 统一错误码",
    "11": "子任务卡死 → 超时 + 取消",
    "12": "无限修复 → 四道闸",
    "13": "命令注入 → 参数数组 + 白名单",
    "14": "重名 skill → 命名空间",
    "15": "测试慢 → mock/fixture",
    "16": "循环依赖 → 抽接口",
    "17": "trace 断链 → 上下文传递",
    "18": "越权 → 代码层 scope",
    "19": "成本暴涨 → 预算 + 缓存",
    "20": "逐行读 → 先跑通再读",
    "21": "演示崩 → 预演 + 备份",
}


def first_bullet(text: str, heading: str) -> str:
    m = re.search(rf"^{re.escape(heading)}\s*\n(.*?)(?=\n## |\n### |\Z)", text, re.S | re.M)
    if not m:
        return "见当日作业"
    b = re.search(r"^-\s+(.+)$", m.group(1), re.M)
    return b.group(1).strip() if b else "见当日作业"


def main() -> None:
    for p in sorted(ROOT.glob("Day*.md")):
        n = re.search(r"Day(\d+)", p.stem).group(1)
        text = p.read_text(encoding="utf-8")

        # 删除学生材料（仅 Day01）
        text = re.sub(r"^### 学生材料.*?\n(.*?)(?=\n---\n|\n## )", "", text, flags=re.S | re.M)
        # 删除老师教案（到关联前）
        text = re.sub(r"^## 老师教案.*?\n(.*?)(?=\n## 关联)", "", text, flags=re.S | re.M)

        goal = first_bullet(text, "## 今日目标")
        accept = first_bullet(text, "### 必做")
        fault = FAULTS.get(n, "见验收库")

        table = (
            "## 本日速查\n\n"
            "| 项 | 内容 |\n|---|---|\n"
            f"| 产出 | {goal} |\n"
            f"| 验收 | {accept} |\n"
            f"| 故障 | {fault} |\n\n"
        )

        if "## 本日速查" not in text:
            text = text.replace("## 关联", table + "## 关联", 1)

        # 教师提示链接
        if "01-教师总教案" not in text:
            text = text.replace(
                "- 验收与故障：",
                "- 教师提示：[[020-agent学习教程/课程资料/01-教师总教案]]\n- 验收与故障：",
                1,
            )

        p.write_text(text.rstrip() + "\n", encoding="utf-8")
        print("compressed", p.name)


if __name__ == "__main__":
    main()
