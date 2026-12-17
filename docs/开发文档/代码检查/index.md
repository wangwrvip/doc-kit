# 代码检查

每个源文件建一份检查文档，路径镜像代码路径：`docs/开发文档/代码检查/src/<镜像代码路径>.md`，从
`代码检查/src/_模板_代码检查.md` 复制后填写。`.h` 与 `.c` / `.h` 与 `.cpp` 属于同一个模块，可以写入同一份文档。

## 纪律

- 先别直接改代码，只把发现的问题记录到检查文档里。
- 一个问题一个问题讨论，逐项确认修复方案后再动手。
- 修改的地方要补充注释，说明意图、约束或原因。

## 规则清单

> 适用范围：G1–G8 适用于本项目的 Python 代码；C1–C6 是 C/C++ 专项规则，Python 项目
> 不适用。审核 Python 模块时按 G1–G8 与 `AGENTS.md` 的项目约束执行。

### G1 控制流完整性

- `if` / `else` 覆盖所有分支，确认没有遗漏的 `else`。
- `switch` 包含 `default` 分支。
- 循环的终止条件不会永远不满足（死循环），也不会提前过度退出。
- 递归函数有明确的终止条件与最大深度限制。

### G2 错误处理与返回值检查

- 返回错误码的系统调用或库函数必须检查返回值，不得用 `(void)` 吞掉错误。
- 关键失败路径补充日志，记录失败原因与关键参数；被调用方已经打印过的错误不重复打印。
- 使用异常的项目要保证异常安全（资源由 RAII 释放）；禁用异常时要处理分配失败。

### G3 资源配对与释放（文件、套接字、锁、连接）

- 内存、文件描述符、套接字、互斥锁、连接的获取与释放必须配对。
- 异常路径（`goto` / `return` / `throw`）同样要释放已获取的资源。
- 多资源获取后按逆序释放，避免中途失败导致已持有资源悬空。

### G4 并发与共享状态

- 共享数据的读写有锁或原子操作保护，防止数据竞争。
- 条件变量的等待放在循环里以应对虚假唤醒；多锁场景下加锁顺序全局一致。
- 临界区尽量短，不在其中调用外部回调、虚函数或执行阻塞操作。

### G5 逻辑清晰度、性能与过度设计

- 逻辑直奔主题，避免简单问题套用复杂设计。
- 避免循环内频繁分配、不必要的深拷贝、热路径上的日志格式化或锁竞争。
- 不用空转轮询代替阻塞等待；注释描述的意图与实际实现一致。

### G6 入口参数检查

- 对外接口、线程入口、回调入口和协议处理入口在使用前校验参数。
- 指针与长度参数同时校验；整数、枚举、超时、标志位检查合法范围与保留值。
- 不重复校验上级已经保证的参数；校验失败立即返回，不继续访问参数或产生副作用。

### G7 注释完整性与时效性

- 函数、类、结构体、宏、全局变量和重要字段按模板注释。
- 关键协议步骤、状态切换、资源获取/释放、边界判断和异常返回路径补充注释。
- 注释与当前参数、返回值、控制流保持一致，及时删除过时或误导性注释。

### G8 代码尽可能简洁

在保证可读性的前提下，用最少的语法元素表达相同的逻辑，避免不必要的分支、临时变量和冗余结构。

#### 条件表达式（if-else 与三元运算符）

- 分支只有单条赋值或返回语句且不嵌套时，用三元运算符替代。
- 分支包含多条语句、复杂计算或副作用时，保留 `if` / `else`。
- 三元表达式过长（如超过 80 字符）时拆行或改回 `if` / `else`。

#### 单行语句与花括号

- 执行体只有一条语句且长度不超过 80 字符时，省略花括号并写在同一行。
- 单行语句过长时换行并保留花括号，可读性优先。
- 即使省略花括号，也保持缩进一致。

#### 空循环体或简单自增

- 空循环体或仅含自增操作的循环，用 `;` 或 `,` 紧凑表达。
- 紧凑写法不能牺牲可读性。

#### 减少临时变量

- 避免仅用于传递中间结果的临时变量，直接链式调用或表达式嵌套。
- 中间结果被多次引用，或表达式超过三层嵌套时，保留临时变量。

#### 合并声明与初始化

- 变量声明时尽量同时初始化，避免先声明后赋值。
- 无法在声明时确定值时，再分开赋值。

#### 简化布尔表达式

- 不对布尔值做冗余比较。
- 不再用一层 `if` 包裹布尔值本身。

#### 减少嵌套层级

- 优先用 `return`、`continue`、`break` 提前退出。
- 保持代码平铺，减少 `if` 嵌套。

#### 宏与内联函数

- 简单或高频使用的表达式，优先用 `inline` 函数或 `constexpr` 替代宏。
- 需要宏时保持参数与返回值类型安全，并给多行宏加续行对齐。

### C1 整数溢出与符号转换

- 检查隐式符号转换：有符号整数赋给无符号类型前先判断是否为负；`size_t` 赋给 `int` 前判断长度截断。
- 加法、减法、乘法在运算前做饱和判断或使用安全整数库，防止无符号回绕与有符号溢出的未定义行为。
- 特别注意 `size_t` 参与的 `malloc` 或下标运算，确认计算值不会因溢出变得极小，导致后续缓冲区分配不足。
- 无实际影响的隐式转换可以直接使用隐式类型，不要写冗余的显式强制转换。

### C2 内存分配与释放

- 严格检查 `malloc`/`free`、`new`/`delete`、`new[]`/`delete[]`（或自定义分配接口）是否成对匹配。
- 确保异常路径（`goto`、`return`、`throw`）下已分配的内存都被释放，杜绝内存泄漏。
- 优先用 RAII 或智能指针管理所有权，明确每块内存的归属与生命周期。

### C3 数组、字符串与缓冲区边界

- 除常规下标越界外，重点审查字符串与格式化函数，禁止使用非 `_n` 版本的危险函数（`strcpy`、`strcat`、`sprintf`、`gets`）。
- 强制改用 `strncpy`（注意它不自动补 `\0`）、`snprintf`、`strlcpy` 等有长度限制的接口。
- 检查 `snprintf` 的返回值是否被处理：返回值可能大于缓冲区大小，意味着发生了截断。
- 禁止格式化字符串来自外部输入，防止格式化字符串漏洞。

### C4 指针有效性

- 指针解引用前检查是否为空（`nullptr`/`NULL`）。
- 内存或对象释放后立即把原指针置空，防止悬挂指针被后续逻辑误用。
- 检查函数是否返回了栈上局部变量的地址。
- 审查智能指针的使用，避免 `std::shared_ptr` 环形引用导致内存泄漏。

### C5 严格别名、对齐与大小端

- 禁止通过指针强转（例如把 `uint8_t*` 强转为 `uint32_t*`）解读内存，这会违反严格别名规则，在高优化等级下导致未定义行为。
- 通信协议数据包禁止直接 `memcpy` 到结构体字段，必须用显式的字节序转换函数或宏处理。
- 检查结构体是否按需紧凑排列（`#pragma pack`），并注意对齐产生的填充空洞。
- 禁止用 `memcmp` 直接比较跨网络或跨存储的结构体，填充空洞中的垃圾值会导致误判。

### C6 C/C++ 特有陷阱

- STL 容器遍历时插入或删除元素会导致迭代器失效；删除后必须接收并改用返回的新迭代器。
- 使用 `vector::operator[]` 前确保索引小于 `size()`，或改用 `at()`。
- 警惕不同编译单元中全局 / 静态对象的初始化顺序问题，禁止它们互相依赖。
- 禁止在栈上分配超大局部变量，应改用堆分配或静态存储，防止栈溢出。
- 信号处理函数与中断服务例程中禁止调用非异步信号安全函数（如 `printf`、`malloc`、`new`、加锁）；被信号中断修改的全局标志应使用 `volatile sig_atomic_t`。

## 需要进行复检

完成一轮检查或修复后，如果出现新的问题，需要进行下一轮复检，直到没有新的问题出现。
修改涉及公共接口、并发、资源管理或错误处理时，也要触发复检。

## 检查结果

检查文档存放在 `docs/开发文档/代码检查/src/`，按原来的代码路径和名称存放。本表只做索引：每行给出一句话结论，
逐项的现象、根因、修法与验证记录见对应模块文档。

| 日期 | 模块 | 文档 | 回归测试 | 状态 |
| --- | --- | --- | --- | --- |
| 2026-12-14 | doc_common | [tools/doc_kit/doc_common.py](src/tools/doc_kit/doc_common.py.md) | `python3 -m unittest tests.test_common -v` 通过 | 已完成；3 项均已修复（含追加 nit） |
| 2026-12-14 | doc_lint | [tools/doc_kit/doc_lint.py](src/tools/doc_kit/doc_lint.py.md) | `python3 -m unittest tests.test_lint tests.test_lint_en -v` 通过 | 已完成；2 项均已修复 |
| 2026-12-14 | doc_flow | [tools/doc_kit/doc_flow.py](src/tools/doc_kit/doc_flow.py.md) | `python3 -m unittest tests.test_flow -v` 通过 | 已完成；7 项均已修复（含 M2 与 2 nit） |
| 2026-12-14 | doc_hooks | [tools/doc_kit/doc_hooks.py](src/tools/doc_kit/doc_hooks.py.md) | `python3 -m unittest tests.test_hooks -v` 通过 | 已完成；5 项均已修复（含 M2 与 nit） |
| 2026-12-14 | doc_symbols | [tools/doc_kit/doc_symbols.py](src/tools/doc_kit/doc_symbols.py.md) | `python3 -m unittest tests.test_symbols -v` 通过 | 已完成；5 项均已修复（含 2 nit） |
| 2026-12-14 | messages | [tools/doc_kit/messages.py](src/tools/doc_kit/messages.py.md) | `python3 -m unittest tests.test_messages tests.test_i18n -v` 通过 | 已完成；2 项均已修复 |
| 2026-12-14 | install | [install.py](src/install.py.md) | `python3 -m unittest tests.test_install tests.test_bootstrap -v` 通过 | 已完成；3 项均已修复（含 nit） |
| 2026-12-16 | doc_common | [tools/doc_kit/doc_common.py](src/tools/doc_kit/doc_common.py.md) | `python3 -m unittest tests.test_common -v` 通过 | 已完成；TASK-020 复核无新增问题 |
| 2026-12-16 | doc_flow | [tools/doc_kit/doc_flow.py](src/tools/doc_kit/doc_flow.py.md) | `python3 -m unittest tests.test_flow -v` 通过 | 已完成；TASK-020 复核无新增问题 |
| 2026-12-16 | messages | [tools/doc_kit/messages.py](src/tools/doc_kit/messages.py.md) | `python3 -m unittest tests.test_messages tests.test_i18n -v` 通过 | 已完成；TASK-020 复核无新增问题 |
| 2026-12-16 | install | [install.py](src/install.py.md) | `python3 -m unittest tests.test_install tests.test_bootstrap -v` 通过 | 已完成；TASK-020 复核无新增问题 |

行写法示例（把尖括号内容换成实际值）：

```markdown
| <YYYY-MM-DD> | <模块名> | [<模块文档>](src/<镜像代码路径>.md) | <回归命令与结果> | <状态与一句话结论> |
```

## 问题修复汇总

以下 27 条发现来自 2026-12-14 的模块审核（18 条首轮 + 2 个追加中等 + 7 个复核 nit），
现已全部修复并加回归用例；逐项见下表与各模块审核文档的「修复记录 / 追加问题」。

| 模块 | 编号 | 问题 | 级别 | 建议 | 状态 |
| --- | --- | --- | --- | --- | --- |
| doc_common | M1 | `profile()` 浅拷贝暴露嵌套表头字典 | 中 | 返回深拷贝或不可变 mapping | 已修复 |
| doc_common | L1 | `load_config()` 不校验 `flow` 段类型 | 低 | 在 `load_config` 补类型校验 | 已修复 |
| doc_lint | L1 | `git_output` 没有超时 | 低 | 给 `subprocess.run` 加超时 | 已修复 |
| doc_lint | L2 | I02 全文预算漏掉 `TASK-` 数据行 | 低 | 全文预算用全部行长度 | 已修复 |
| doc_flow | M1 | 重复 TASK 编号静默后者覆盖 | 中 | 保留第一行并告警 | 已修复 |
| doc_flow | M2 | 「历史原文」表被当成登记表 | 中 | 只解析带关联列的主表 | 已修复 |
| doc_flow | L1 | `_task_number()` 接受 `REQ-001` | 低 | 只接受 `TASK-` 或纯数字 | 已修复 |
| doc_flow | L2 | 旧任务也写「关联：（登记表未填）」 | 低 | legacy 不写关联行 | 已修复 |
| doc_flow | L3 | `flow context --task` 在有状态时被忽略 | 低 | 显式参数优先或说明限制 | 已修复 |
| doc_hooks | L1 | session-start 任务指针只认 `tasks/*.md` | 低 | 识别 `TASK-xxx` | 已修复 |
| doc_hooks | L2 | 经验指针依赖 `doc_lint._find_chapter` | 低 | 提升为公开 helper | 已修复 |
| doc_hooks | L3 | 双字 / 词重叠匹配会误命中 | 低 | 停用词或要求双片段 | 已修复 |
| doc_hooks | M2 | session-start 指针扫描整份进度记忆 | 中 | 只看「正在执行」正文 | 已修复 |
| doc_symbols | L1 | `_source_path()` 不限制源文件在项目内 | 低 | 用 `rel_posix` 校验 | 已修复 |
| doc_symbols | L2 | `_write_json()` 不是原子写 | 低 | 临时文件 + 替换 | 已修复 |
| doc_symbols | L3 | 解码失败回落 Latin-1 可能误导 | 低 | 输出 warning 或允许指定编码 | 已修复 |
| messages | L1 | 字典字面量重复键静默丢失 | 低 | 增加 AST 重复键检查 | 已修复 |
| messages | L2 | `t()` 不校验占位符与调用参数 | 低 | 启动期或测试校验 | 已修复 |
| install | L1 | 迁移用子串判断需求分析链接 | 低 | 改为链接解析 | 已修复 |
| install | L2 | 迁移标题按配置语言而非索引语言 | 低 | 按索引语言或只加链接 | 已修复 |
| doc_common | N1 | flow.modules[].paths 未校验 | 低 | paths 必须是字符串列表 | 已修复 |
| doc_flow | N1 | 重复编号消息硬编码中文分隔符 | 低 | 按语言取分隔符 | 已修复 |
| doc_flow | N2 | context --task 未知编号静默沿用状态 | 低 | 报错退出 2 | 已修复 |
| doc_hooks | N1 | TASK 编号正则不认 CJK 边界 | 低 | 用 lookaround | 已修复 |
| doc_symbols | N1 | Latin-1 注释与文档未同步 | 低 | 改为 UTF-8→GBK | 已修复 |
| doc_symbols | N2 | JSON 临时文件名并发风险 | 低 | mkstemp 唯一临时文件 | 已修复 |
| install | N1 | 迁移语言按任意 CJK 判断 | 低 | 英文项目恒用 en | 已修复 |
