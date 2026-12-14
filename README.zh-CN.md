# agent-sync

[English](README.md)

零第三方依赖的 Python CLI 工具，将你的通用规则（`AGENTS.md`、领域规则）与共享技能安全同步到 **13+ 主流 AI 编程 Agent**，绝不触碰各客户端的个性化配置、白名单、凭据或 MCP 设置。

## 为什么做 `agent-sync`？

在多设备与多工具协作中，你可能同时使用 OpenAI Codex CLI、Claude Code、Antigravity、Gemini CLI、Cursor、Windsurf、OpenCode、Cline、Roo Code、GitHub Copilot CLI 等客户端。每个工具的规则路径、Frontmatter 格式与技能目录各不相同。

`agent-sync` 让你在任意本地/私有配置仓库中只维护**一份唯一正本**，并安全分发到本机各 Agent：

- **零运行时依赖**：纯 Python 3.9+ 标准库实现，兼容 Linux / macOS / Windows / WSL。
- **严守安全边界**：只同步通用规则与共享技能，绝不修改 `config.json`、`settings.json`、`config.toml`、`mcp_config.json`、权限白名单或客户端私有凭据。
- **无损时间戳备份**：覆盖已存在的非托管文件前自动备份到 `~/.agent-sync-backups/`；已托管文件支持幂等重跑，不在客户端目录残留 `.bak`。
- **只读漂移巡检**：`status` 子命令检查本机各 Agent 的同步状态（`synced` / `drifted` / `unmanaged` / `missing`）与技能数量，支持 `--json`。
- **安全技能归类**：支持在源库中按 `ui`、`game`、`game-ui`、`tools` 分组整理，安装到客户端时自动扁平化，并在写入前拦截符号链接、路径穿越与大小写重名冲突。
- **项目级初始化**：`init-project` 为任意代码仓库生成 `AGENTS.md`、`CLAUDE.md`（`@AGENTS.md` 指针）和 `.cursor/rules/*.mdc`，且不覆盖已有自定义规则。

## 安装

```bash
git clone https://github.com/ming35753-g/agent-sync.git
cd agent-sync
python3 -m pip install .
```

也可无需安装直接运行：

```bash
PYTHONPATH=src python3 -m agent_sync --help
```

## 快速开始

使用仓库自带的 [`examples/starter`](examples/starter) 示例目录预览效果：

```bash
# 查看全部 13 个内置适配器及本机探测状态
agent-sync list-agents

# 预览将同步的文件（不修改磁盘）
agent-sync sync --source examples/starter --dry-run

# 同步到本机已探测到的 Agent（或通过 --agents 指定）
agent-sync sync --source examples/starter

# 只读检查各 Agent 的同步与漂移状态
agent-sync status --source examples/starter
agent-sync status --source examples/starter --json
```

在 Shell 配置中设置 `export AGENT_SYNC_SOURCE=/path/to/your-agent-dotfiles` 后，日常执行可直接省略 `--source`。

## 常用子命令

```bash
# 仅同步指定 Agent
agent-sync sync --source ~/agent-dotfiles --agents common,codex,claude

# 整理源库中新增的技能目录，不执行安装
agent-sync organize --source ~/agent-dotfiles --dry-run
agent-sync organize --source ~/agent-dotfiles

# 为具体代码仓库初始化通用 AGENTS.md、CLAUDE.md 与 Cursor .mdc 规则
agent-sync init-project /path/to/your-repo --source ~/agent-dotfiles

# 导出无托管注释的纯文本核心规则，便于粘贴到 Cursor User Rules
agent-sync export-cursor --source ~/agent-dotfiles
```

## 开发与测试

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

欢迎参考 [CONTRIBUTING.md](CONTRIBUTING.md) 提交新 Agent 适配器或改进建议。

## 开源协议

[MIT](LICENSE)
