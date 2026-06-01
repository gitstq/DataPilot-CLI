<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-success.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Cross_Platform-Windows%20%7C%20macOS%20%7C%20Linux-informational.svg" alt="Cross Platform">
  <img src="https://img.shields.io/badge/Tests-106%20Passed-brightgreen.svg" alt="Tests">
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> ·
  <a href="#繁體中文">繁體中文</a> ·
  <a href="#english">English</a>
</p>

---

# 🎉 简体中文

<p align="center">
  <strong>DataPilot-CLI</strong> — 轻量级终端多数据库智能管理引擎<br>
  <em>零外部依赖 · 交互式TUI仪表盘 · SQL智能补全 · 多格式输出</em>
</p>

## ✨ 核心特性

- 🗄️ **多数据库支持** — 内置SQLite驱动，可扩展架构支持MySQL/PostgreSQL等
- 🖥️ **交互式TUI仪表盘** — 键盘导航，实时显示数据库结构、查询编辑器、结果查看器
- ⚡ **SQL智能补全** — 关键词自动补全、表名/列名感知、历史记录建议
- 📊 **多格式结果输出** — 表格（自动对齐）、JSON、CSV三种格式自由切换
- 🔗 **连接配置管理** — 保存/加载连接配置文件，一键切换数据库
- 📜 **查询历史管理** — 自动记录查询历史，支持搜索与快速复用
- 🚀 **零外部依赖** — 纯Python标准库实现，无需安装任何第三方包
- 💻 **跨平台兼容** — 完美支持Windows、macOS、Linux三大平台
- 🧪 **106个单元测试** — 核心模块全面覆盖，代码质量有保障

## 🚀 快速开始

### 环境要求

- **Python 3.8+**（无需安装任何额外依赖）

### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/DataPilot-CLI.git
cd DataPilot-CLI

# 安装（开发模式）
pip install -e .

# 或者直接运行，无需安装
python -m datapilot_cli --help
```

### 快速运行

```bash
# 🖥️ 启动交互式TUI仪表盘
python -m datapilot_cli

# 📊 执行单条SQL查询（表格格式输出）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num, 'hello' AS msg"

# 📋 执行查询并以JSON格式输出
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f json

# 📄 执行查询并以CSV格式输出
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f csv

# 🔗 连接到SQLite数据库文件
python -m datapilot_cli connect -d sqlite:///path/to/your.db

# 📝 查看已保存的连接配置
python -m datapilot_cli list

# ℹ️ 查看数据库信息
python -m datapilot_cli info -d sqlite:///path/to/your.db

# 💾 导出查询结果到文件
python -m datapilot_cli export -f csv -o result.csv -d sqlite:///test.db -q "SELECT * FROM users"
```

## 📖 详细使用指南

### 连接数据库

DataPilot-CLI 支持通过连接字符串连接数据库：

```bash
# SQLite内存数据库（适合测试）
python -m datapilot_cli query -d :memory: -q "SELECT 1"

# SQLite文件数据库
python -m datapilot_cli query -d sqlite:///path/to/db.sqlite3 -q "SELECT * FROM users"
```

### 保存连接配置

```bash
# 通过交互式TUI保存连接
python -m datapilot_cli
# 在TUI中使用 :save 命令保存当前连接

# 查看已保存的连接列表
python -m datapilot_cli list
```

### SQL智能补全

在交互式TUI模式中，输入SQL时会自动触发智能补全：

- **关键词补全**：输入 `SEL` 自动补全为 `SELECT`
- **表名补全**：输入 `FROM use` 自动补全已存在的表名
- **列名补全**：在SELECT后自动提示当前表的列名
- **历史建议**：根据历史查询记录智能推荐

### 查询结果格式

```bash
# 📊 表格格式（默认，自动对齐列宽）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f table

# 📋 JSON格式（结构化数据）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f json

# 📄 CSV格式（适合导入Excel/数据分析）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f csv
```

### 典型使用场景

```bash
# 场景1：快速查询SQLite数据库
python -m datapilot_cli query -d sqlite:///app.db -q "SELECT name, email FROM users WHERE active = 1"

# 场景2：导出数据用于分析
python -m datapilot_cli export -f csv -o users.csv -d sqlite:///app.db -q "SELECT * FROM users"

# 场景3：查看数据库结构
python -m datapilot_cli info -d sqlite:///app.db

# 场景4：交互式数据探索
python -m datapilot_cli connect -d sqlite:///app.db
```

## 💡 设计思路与迭代规划

### 设计理念

DataPilot-CLI 的设计灵感来源于开发者日常工作中对轻量级数据库管理工具的需求。现有的数据库客户端（如DBeaver、DataGrip）体积庞大、资源占用高，不适合在服务器环境或SSH会话中使用。DataPilot-CLI 专注于提供一个**纯终端、零依赖、开箱即用**的数据库管理方案。

### 技术选型

| 技术选择 | 原因 |
|---------|------|
| Python标准库 | 零依赖，跨平台兼容性最佳 |
| sqlite3模块 | Python内置，无需额外安装 |
| curses库 | 终端UI标准方案 |
| argparse | 标准CLI参数解析 |
| json/csv模块 | 内置数据格式支持 |

### 后续迭代计划

- [ ] **MySQL驱动** — 基于socket协议的纯Python MySQL连接支持
- [ ] **PostgreSQL驱动** — 纯Python PostgreSQL连接支持
- [ ] **Schema可视化** — ER图文本渲染
- [ ] **查询性能分析** — EXPLAIN结果可视化
- [ ] **数据导入** — CSV/JSON数据批量导入
- [ ] **配置文件** — YAML格式的查询模板管理

## 🤝 贡献指南

欢迎社区贡献！请遵循以下规范：

1. **Fork** 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'feat: add your feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 提交规范

遵循 Angular Commit Convention：
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具链相关

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

# 🎉 繁體中文

<p align="center">
  <strong>DataPilot-CLI</strong> — 輕量級終端多資料庫智慧管理引擎<br>
  <em>零外部依賴 · 互動式TUI儀表盤 · SQL智慧補全 · 多格式輸出</em>
</p>

## ✨ 核心特性

- 🗄️ **多資料庫支援** — 內建SQLite驅動，可擴展架構支援MySQL/PostgreSQL等
- 🖥️ **互動式TUI儀表盤** — 鍵盤導航，即時顯示資料庫結構、查詢編輯器、結果檢視器
- ⚡ **SQL智慧補全** — 關鍵詞自動補全、表名/欄位名感知、歷史記錄建議
- 📊 **多格式結果輸出** — 表格（自動對齊）、JSON、CSV三種格式自由切換
- 🔗 **連線設定管理** — 儲存/載入連線設定檔，一鍵切換資料庫
- 📜 **查詢歷史管理** — 自動記錄查詢歷史，支援搜尋與快速複用
- 🚀 **零外部依賴** — 純Python標準函式庫實現，無需安裝任何第三方套件
- 💻 **跨平台相容** — 完美支援Windows、macOS、Linux三大平台
- 🧪 **106個單元測試** — 核心模組全面覆蓋，程式碼品質有保障

## 🚀 快速開始

### 環境要求

- **Python 3.8+**（無需安裝任何額外依賴）

### 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/DataPilot-CLI.git
cd DataPilot-CLI

# 安裝（開發模式）
pip install -e .

# 或者直接執行，無需安裝
python -m datapilot_cli --help
```

### 快速執行

```bash
# 🖥️ 啟動互動式TUI儀表盤
python -m datapilot_cli

# 📊 執行單條SQL查詢（表格格式輸出）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num, 'hello' AS msg"

# 📋 執行查詢並以JSON格式輸出
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f json

# 📄 執行查詢並以CSV格式輸出
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f csv

# 🔗 連線到SQLite資料庫檔案
python -m datapilot_cli connect -d sqlite:///path/to/your.db

# 📝 查看已儲存的連線設定
python -m datapilot_cli list

# ℹ️ 查看資料庫資訊
python -m datapilot_cli info -d sqlite:///path/to/your.db

# 💾 匯出查詢結果到檔案
python -m datapilot_cli export -f csv -o result.csv -d sqlite:///test.db -q "SELECT * FROM users"
```

## 📖 詳細使用指南

### 連線資料庫

DataPilot-CLI 支援透過連線字串連線資料庫：

```bash
# SQLite記憶體資料庫（適合測試）
python -m datapilot_cli query -d :memory: -q "SELECT 1"

# SQLite檔案資料庫
python -m datapilot_cli query -d sqlite:///path/to/db.sqlite3 -q "SELECT * FROM users"
```

### SQL智慧補全

在互動式TUI模式中，輸入SQL時會自動觸發智慧補全：

- **關鍵詞補全**：輸入 `SEL` 自動補全為 `SELECT`
- **表名補全**：輸入 `FROM use` 自動補全已存在的表名
- **欄位名補全**：在SELECT後自動提示當前表的欄位名
- **歷史建議**：根據歷史查詢記錄智慧推薦

### 查詢結果格式

```bash
# 📊 表格格式（預設，自動對齊列寬）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f table

# 📋 JSON格式（結構化資料）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f json

# 📄 CSV格式（適合匯入Excel/資料分析）
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f csv
```

## 💡 設計思路與迭代規劃

### 設計理念

DataPilot-CLI 的設計靈感來自於開發者日常工作中對輕量級資料庫管理工具的需求。現有的資料庫客戶端（如DBeaver、DataGrip）體積龐大、資源佔用高，不適合在伺服器環境或SSH會話中使用。DataPilot-CLI 專注於提供一個**純終端、零依賴、開箱即用**的資料庫管理方案。

### 技術選型

| 技術選擇 | 原因 |
|---------|------|
| Python標準函式庫 | 零依賴，跨平台相容性最佳 |
| sqlite3模組 | Python內建，無需額外安裝 |
| curses函式庫 | 終端UI標準方案 |
| argparse | 標準CLI參數解析 |
| json/csv模組 | 內建資料格式支援 |

### 後續迭代計畫

- [ ] **MySQL驅動** — 基於socket協定的純Python MySQL連線支援
- [ ] **PostgreSQL驅動** — 純Python PostgreSQL連線支援
- [ ] **Schema視覺化** — ER圖文字渲染
- [ ] **查詢效能分析** — EXPLAIN結果視覺化
- [ ] **資料匯入** — CSV/JSON資料批次匯入
- [ ] **設定檔** — YAML格式的查詢範本管理

## 🤝 貢獻指南

歡迎社區貢獻！請遵循以下規範：

1. **Fork** 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交變更：`git commit -m 'feat: add your feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 提交規範

遵循 Angular Commit Convention：
- `feat:` 新增功能
- `fix:` 修復問題
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具鏈相關

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

# 🎉 English

<p align="center">
  <strong>DataPilot-CLI</strong> — Lightweight Terminal Multi-Database Intelligent Management Engine<br>
  <em>Zero Dependencies · Interactive TUI Dashboard · SQL Auto-Completion · Multi-Format Output</em>
</p>

## ✨ Core Features

- 🗄️ **Multi-Database Support** — Built-in SQLite driver with extensible architecture for MySQL/PostgreSQL
- 🖥️ **Interactive TUI Dashboard** — Keyboard navigation with real-time database structure, query editor, and result viewer
- ⚡ **SQL Intelligent Auto-Completion** — Keyword completion, table/column name awareness, history-based suggestions
- 📊 **Multi-Format Result Output** — Table (auto-aligned), JSON, CSV formats with instant switching
- 🔗 **Connection Profile Management** — Save/load connection profiles, switch databases with one command
- 📜 **Query History Management** — Automatic query history logging with search and quick reuse
- 🚀 **Zero External Dependencies** — Pure Python standard library, no third-party packages needed
- 💻 **Cross-Platform** — Full support for Windows, macOS, and Linux
- 🧪 **106 Unit Tests** — Comprehensive coverage of core modules with guaranteed code quality

## 🚀 Quick Start

### Requirements

- **Python 3.8+** (no additional dependencies required)

### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/DataPilot-CLI.git
cd DataPilot-CLI

# Install (development mode)
pip install -e .

# Or run directly without installation
python -m datapilot_cli --help
```

### Quick Run

```bash
# 🖥️ Launch interactive TUI dashboard
python -m datapilot_cli

# 📊 Execute a single SQL query (table format output)
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num, 'hello' AS msg"

# 📋 Execute query with JSON format output
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f json

# 📄 Execute query with CSV format output
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f csv

# 🔗 Connect to a SQLite database file
python -m datapilot_cli connect -d sqlite:///path/to/your.db

# 📝 List saved connection profiles
python -m datapilot_cli list

# ℹ️ Show database information
python -m datapilot_cli info -d sqlite:///path/to/your.db

# 💾 Export query results to file
python -m datapilot_cli export -f csv -o result.csv -d sqlite:///test.db -q "SELECT * FROM users"
```

## 📖 Detailed Usage Guide

### Connecting to Databases

DataPilot-CLI supports connecting via connection strings:

```bash
# SQLite in-memory database (for testing)
python -m datapilot_cli query -d :memory: -q "SELECT 1"

# SQLite file database
python -m datapilot_cli query -d sqlite:///path/to/db.sqlite3 -q "SELECT * FROM users"
```

### SQL Intelligent Auto-Completion

In interactive TUI mode, auto-completion triggers automatically while typing SQL:

- **Keyword Completion**: Type `SEL` to auto-complete to `SELECT`
- **Table Name Completion**: Type `FROM use` to auto-complete existing table names
- **Column Name Completion**: Auto-suggest column names after SELECT
- **History Suggestions**: Intelligent recommendations based on query history

### Query Result Formats

```bash
# 📊 Table format (default, auto-aligned column widths)
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f table

# 📋 JSON format (structured data)
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f json

# 📄 CSV format (for Excel import / data analysis)
python -m datapilot_cli query -d :memory: -q "SELECT 1 AS num" -f csv
```

### Typical Use Cases

```bash
# Scenario 1: Quick SQLite database query
python -m datapilot_cli query -d sqlite:///app.db -q "SELECT name, email FROM users WHERE active = 1"

# Scenario 2: Export data for analysis
python -m datapilot_cli export -f csv -o users.csv -d sqlite:///app.db -q "SELECT * FROM users"

# Scenario 3: View database structure
python -m datapilot_cli info -d sqlite:///app.db

# Scenario 4: Interactive data exploration
python -m datapilot_cli connect -d sqlite:///app.db
```

## 💡 Design Philosophy & Roadmap

### Design Philosophy

DataPilot-CLI was inspired by the need for a lightweight database management tool in daily developer workflows. Existing database clients (like DBeaver, DataGrip) are bulky and resource-heavy, making them unsuitable for server environments or SSH sessions. DataPilot-CLI focuses on providing a **pure-terminal, zero-dependency, ready-to-use** database management solution.

### Technology Choices

| Choice | Reason |
|--------|--------|
| Python Standard Library | Zero dependencies, best cross-platform compatibility |
| sqlite3 Module | Built into Python, no additional installation |
| curses Library | Standard terminal UI solution |
| argparse | Standard CLI argument parsing |
| json/csv Modules | Built-in data format support |

### Roadmap

- [ ] **MySQL Driver** — Pure Python MySQL connection via socket protocol
- [ ] **PostgreSQL Driver** — Pure Python PostgreSQL connection support
- [ ] **Schema Visualization** — Text-based ER diagram rendering
- [ ] **Query Performance Analysis** — EXPLAIN result visualization
- [ ] **Data Import** — Batch CSV/JSON data import
- [ ] **Configuration Files** — YAML-based query template management

## 🤝 Contributing

Community contributions are welcome! Please follow these guidelines:

1. **Fork** this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'feat: add your feature'`
4. Push the branch: `git push origin feature/your-feature`
5. Submit a **Pull Request**

### Commit Convention

Follow the Angular Commit Convention:
- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test-related changes
- `chore:` Build/toolchain changes

## 📄 License

This project is licensed under the [MIT License](LICENSE).
