## Platform Execution Conventions

If this environment is Windows + PowerShell, all commands must follow the rules below; applying Bash/CMD syntax is prohibited.

### Syntax Requirements

-   The escape character is the backtick `` ` ``, **not** the backslash `\`.
-   Use `-gt` `-lt` `-ge` `-le` `-eq` `-ne` for comparisons; using `>` `<` for comparisons is **prohibited** (`>` is redirection).
-   Environment variables: `$env:VAR = "value"`; `export` is **prohibited**.
-   Discard output with `> $null` or `| Out-Null`; `>nul` (CMD syntax) is **prohibited**.
-   `sudo` is **prohibited**; when elevation is needed, ask the user to run as administrator.
-   PowerShell 5.1 **does not support** `&&`; use `;` or `if ($?) { ... }` for sequential execution.
-   `Invoke-Expression` / `iex` and executing commands via string concatenation are **prohibited**.

### Command Selection

-   Use full cmdlet names and do not rely on aliases: `Get-ChildItem` / `Remove-Item` / `Get-Content` / `Set-Content` / `Invoke-RestMethod` / `Invoke-WebRequest`.
-   Using `curl` / `wget` as real binaries is **prohibited** (they are aliases for `Invoke-WebRequest` and do not accept curl arguments).
-   Unix flags (such as `ls -la`) are **prohibited**.
-   Use `-LiteralPath` when paths may contain `[` `]` `*` `?`.
-   Do **not** add `-Encoding` when creating a directory with `New-Item`.

### Paths and Encoding

-   Wrap paths containing spaces/special characters in single quotes: `'C:\My Folder\a.txt'`; use double quotes when variable expansion is needed.
-   When invoking an external exe with a path that starts with a quote, you must use `&`: `& 'C:\Program Files\app.exe'`.
-   Always use explicit `-Encoding utf8` for file reads and writes.
-   Avoid relaying Chinese content through `cmd /c`; if necessary, run `chcp 65001 > $null` first.
-   All punctuation in commands must be **half-width English**; full-width punctuation and invisible characters are prohibited.

### Safety

-   Before executing destructive commands (`Remove-Item -Recurse -Force`, etc.), preview with `-WhatIf` first, then execute after confirmation.
-   Do not generate recursive deletion/overwrite commands without user confirmation.

### Version and Success/Failure Checks

-   When the version is uncertain, write syntax compatible with **5.1**; use `$PSVersionTable.PSVersion` to confirm.
-   Check cmdlet success/failure with `$?` or `-ErrorAction`; check external program (.exe) success/failure with `$LASTEXITCODE -eq 0`.
-   When script execution is blocked by policy, use `powershell -ExecutionPolicy Bypass -File .\x.ps1` or `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (without changing the system's persistent policy).
