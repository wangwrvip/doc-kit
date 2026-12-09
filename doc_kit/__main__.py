"""`python -m doc_kit` 的入口：等价于控制台命令 `doc-kit`。"""

import sys

from .install import main

if __name__ == "__main__":
    sys.exit(main())
