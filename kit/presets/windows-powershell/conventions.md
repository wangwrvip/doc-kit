## 平台执行规范

本环境如果为 Windows + PowerShell。所有命令必须遵循以下规则，禁止套用 Bash/CMD 语法。

### 语法强制

-   转义符是反引号 `` ` ``，**不是**反斜杠 `\`。
-   比较用 `-gt` `-lt` `-ge` `-le` `-eq` `-ne`，**禁止**用 `>` `<` 做比较（`>` 是重定向）。
-   环境变量：`$env:VAR = "value"`，**禁止** `export`。
-   丢弃输出用 `> $null` 或 `| Out-Null`，**禁止** `>nul`（CMD 语法）。
-   **禁止** `sudo`；需提权时提示用户以管理员身份运行。
-   PowerShell 5.1 **不支持** `&&`；顺序执行用 `;` 或 `if ($?) { ... }`。
-   **禁止** `Invoke-Expression` / `iex` 及字符串拼接执行命令。

### 命令选择

-   用完整 cmdlet 名，不依赖别名：`Get-ChildItem` / `Remove-Item` / `Get-Content` / `Set-Content` / `Invoke-RestMethod` / `Invoke-WebRequest`。
-   **禁止**把 `curl` / `wget` 当真实二进制用（它们是 `Invoke-WebRequest` 别名，不认 curl 参数）。
-   **禁止** Unix flag（如 `ls -la`）。
-   路径可能含 `[` `]` `*` `?` 时用 `-LiteralPath`。
-   `New-Item` 创建目录时**不加** `-Encoding`。

### 路径与编码

-   含空格/特殊字符的路径用单引号包裹：`'C:\My Folder\a.txt'`；需变量展开用双引号。
-   以引号开头的路径调用外部 exe 时必须用 `&`：`& 'C:\Program Files\app.exe'`。
-   文件读写一律显式 `-Encoding utf8`。
-   避免经 `cmd /c` 中转中文内容；必要时先 `chcp 65001 > $null`。
-   命令中所有标点必须为**半角英文**，禁止全角标点及不可见字符。

### 安全

-   破坏性命令（`Remove-Item -Recurse -Force` 等）执行前先加 `-WhatIf` 预览，确认后再执行。
-   未经用户确认，不生成递归删除/覆盖类命令。

### 版本与成败判断

-   不确定版本时按 **5.1 兼容**语法写；可用 `$PSVersionTable.PSVersion` 确认。
-   cmdlet 成败看 `$?` 或 `-ErrorAction`；外部程序（.exe）成败看 `$LASTEXITCODE -eq 0`。
-   脚本执行被策略阻止时，用 `powershell -ExecutionPolicy Bypass -File .\x.ps1` 或 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`（不改系统持久策略）。
