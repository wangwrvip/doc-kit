"""doc-kit 的 Python 包入口。

安装器源码在仓库根目录的 `install.py`；构建 wheel 时由 `setup.py` 把它与
`kit/`、`tools/doc_kit/` 一起装进本包，因此 `pip install` 之后
`doc_kit.install` 就是安装器本体。`.claude/skills/` 是仓库自己的安装产物，
不属于套件源。直接在仓库里使用时仍然运行 `python3 install.py`，两条路径
共用同一份源码。
"""

from .install import main  # noqa: F401  （供 `python -m doc_kit` 与控制台入口使用）

__all__ = ["main"]
