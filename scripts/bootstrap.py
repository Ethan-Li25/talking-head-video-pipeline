"""依赖自检（薄封装，实际检查逻辑在 install.py --check，避免两套判断分叉）

用法：
  python scripts/bootstrap.py            # 只体检
  python scripts/install.py              # 体检 + 自动安装（推荐）
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    target = HERE / "install.py"
    if not target.exists():
        print("找不到 install.py，技能包不完整", file=sys.stderr)
        raise SystemExit(1)
    subprocess.run([sys.executable, str(target), "--check"], check=False)


if __name__ == "__main__":
    main()
