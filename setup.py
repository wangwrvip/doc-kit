"""doc-kit 的 setuptools 构建脚本。

源码布局是「套件目录本身就是套件的第一个使用项目」：`install.py` 在根目录，
`kit/`、`tools/doc_kit/` 与它平级（`.claude/skills/` 是仓库自己的安装产物，
不作为套件源打包）。打包成 wheel 时，本脚本的 `build_py` 子类把这几处原样
搬进 `doc_kit/` 包内，使安装器在 `site-packages/doc_kit/` 下能找到与源码树
完全相同的相对路径：

    doc_kit/install.py
    doc_kit/kit/…
    doc_kit/tools/doc_kit/…
    doc_kit/VERSION

这样 `install.py` 里的 `KIT_ROOT = dirname(__file__)` 在两种运行方式下都成立，
不需要为打包再复制一份源码，仓库里始终只有一份实现。
"""

import shutil
from pathlib import Path

from setuptools import find_packages, setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).resolve().parent
PACKAGE = "doc_kit"
# 需要装进包里的源码目录（相对仓库根）；它们保持原有相对路径。
# skills 已迁移到 kit/skills/<语言>/，随 kit/ 一起打包；.claude/skills
# 只是仓库自己的安装副本，不再单独打包。
STAGED_DIRS = ("kit", "tools/doc_kit")
STAGED_FILES = ("install.py", "VERSION")


def _ignore_pycache(directory, names):
    """复制时跳过字节码缓存与编辑器临时文件。"""
    return [name for name in names if name == "__pycache__" or name.endswith(".pyc")]


class BuildPyWithKit(build_py):
    """构建 Python 包时，把套件数据文件一并放进 `doc_kit/`。"""

    def run(self):
        super().run()
        target = Path(self.build_lib) / PACKAGE
        target.mkdir(parents=True, exist_ok=True)
        # 增量构建时 build_lib 里可能残留上一次 staged 的目录（例如已从
        # STAGED_DIRS 移除的 .claude）。它们不会被覆盖，却会被 get_outputs()
        # 算作产物带进 wheel，所以先把不属于本次 staged 的顶层目录删掉。
        allowed = {rel.split("/")[0] for rel in STAGED_DIRS}
        for child in target.iterdir():
            if child.is_dir() and child.name not in allowed:
                shutil.rmtree(child)
        for rel in STAGED_FILES:
            source = ROOT / rel
            if source.is_file():
                shutil.copy2(source, target / rel)
        for rel in STAGED_DIRS:
            source = ROOT / rel
            if not source.is_dir():
                continue
            destination = target / rel
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(source, destination, ignore=_ignore_pycache)

    def get_outputs(self, include_bytecode=1):
        """把搬进来的数据文件也算作构建产物，wheel 才会把它们收进包。"""
        outputs = set(super().get_outputs(include_bytecode))
        staged = Path(self.build_lib) / PACKAGE
        if staged.is_dir():
            for path in staged.rglob("*"):
                if path.is_file():
                    outputs.add(str(path))
        return sorted(outputs)


setup(
    name="doc-kit",
    version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
    description="文档驱动开发套件：中英双语 AGENTS 通用核心 + 24 份骨架 + 8 个 skills + 检查脚本 + Claude Code 钩子",
    long_description=(ROOT / "README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    python_requires=">=3.8",
    packages=find_packages(include=[PACKAGE, PACKAGE + ".*"]),
    cmdclass={"build_py": BuildPyWithKit},
    include_package_data=False,
    entry_points={"console_scripts": ["doc-kit = doc_kit.install:main"]},
)
