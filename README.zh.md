# persona-lightsim (v2)

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **中文**

基于 NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) 数据集的**决策与假设驱动型合成用户研究框架**。直接接入你自己下载的 NVIDIA 完整 26 列原始数据集（或用 63MB 精简包 60 秒快速体验），即可一站式运行**配额问卷仿真、1:1 隔离深度访谈（IDI）、4-8 人焦点小组（FGI）、6 门禁确定性防陷阱审计、100% 本地 SQLite 知识包与离线交互式研究看板**。

无需 Web 应用、无需仿真服务器、无需绑定特定付费模型订阅。适用于 **Claude Code / Codex / Antigravity** 等任意编码智能体，也支持通过 **LM Studio / `llama-server` / Ollama** 本地离线运行。

## v2 核心升级

| 维度 | v1 | v2 |
|---|---|---|
| 起点 | 丢入 `brief.md` 问“会不会买？” | 先锁定**待做决策 + 事前封印假设（`falsify_if`）+ 非诱导提纲 Lint** |
| 抽样 | 全局随机、15 列截断 | **配额分层（`--quota-spec`）+ `--full` 完整 26 列无截断** + 真实 `uuid` 绑定 |
| 定性深度 | 仅问卷与筛选 | 新增 **`persona-idi`**（1:1 隔离深访 + 实时对话）与 **`persona-fgi`**（4-8 人防盲从焦点小组） |
| 汇总分析 | 全局均值为主 | **子群体交叉表**（`<35`/`35-54`/`55+`、性别、地区、配额）+ 分化自动告警 |
| 质量控制 | 人工/评审检查 | **确定性 6 门禁审计**（UUID、原话引用、分布、模型收敛、定性定量背离、事实核查）+ **离线 HTML 看板** |
| 运行时与知识包 | 硬编码 `model: opus` | **`model: inherit`**（多运行时通用）+ **本地 LLM 运行器** + **100% 本地 SQLite 包**（8 种内置查询） |

## 快速开始：准备 Nemotron 数据

### 方式 A — 接入自己下载的 NVIDIA 完整原始数据（26 列，推荐）

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim

# 1) 从 HuggingFace 下载所需国家的 NVIDIA 官方数据集
hf download nvidia/Nemotron-Personas-Korea --repo-type dataset --local-dir data/nemotron-personas-korea

#    如果已下载到其他目录，只需通过环境变量指向父目录即可：
#    export NEMOTRON_PERSONAS_BASE=/path/to/your-nemotron-datasets
#    （自动兼容平铺 parquet 与 HuggingFace data/ 子目录结构，且忽略目录名大小写）

# 2) 仅创建 pyarrow 虚拟环境，不下载精简包（使用 uv 时可跳过）
python3 scripts/setup_data.py --venv-only
```

### 方式 B — 使用 63MB 十国精简包 60 秒上手

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim
python3 scripts/setup_data.py        # 下载 63MB 精简包（10 国 x 1 万人，15 列）+ 创建 pyarrow venv
```

所有脚本均同时兼容 63MB 精简包与 26 列官方完整数据（深度 IDI/FGI 与家庭/住房配额筛选强烈推荐 26 列完整版）。切换技能文档语言：`python3 scripts/set_language.py en` 或 `ko`。

## 5 个技能的使用方式（Research Ladder）

1. **`persona-research`（统一编排器）：** 从决策、假设（`falsify_if`）、非诱导提纲 Lint 出发，按问题类型串联问卷、IDI、FGI、6 门禁审计与 `research_board.html` 生成。
2. **`persona-lightsim`（配额问卷与 2-Pass 轻量仿真）：** 每次 25 人并行批量判定 → 含子群体分化告警的确定性汇总 → mean-field 二次再注入 → 细分画像卡片蒸馏 → 本地 SQLite 知识包（8 种查询）。
3. **`persona-idi`（1:1 隔离深度访谈与实时对话）：** 严格 1 人 1 隔离上下文，从最近一次真实经历切入 5-7 轮追问，仅在末尾并列对比 2-3 个备选方案；支持双边利益相关者交叉验证及终端/智能体**实时对话（`live-idi`）**。
4. **`persona-fgi`（4-8 人焦点小组）：** Round 0 盲态记录初始立场 → 保护少数派观点的 3 轮讨论 → Round 4 独立复盘，区分“基于新信息的真实转变”与“群体从众”。
5. **`persona-country-analysis`（单国市场分析）：** 本地语言实数筛选 + 子群体交叉表 + 误报坦诚披露 + 30 人以上精读，输出 7 段式标准报告。

## 使用本地免费 LLM 离线运行（零 API 费用）

启动 LM Studio、`llama-server` 或 Ollama 后，可直接从命令行运行：

```bash
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" detect-local
python3 "$HARNESS" run-survey --study-dir <dir> --personas <jsonl> --batch-size 5
python3 "$HARNESS" run-idi    --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts --turns 5
python3 "$HARNESS" live-idi   --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts
python3 "$HARNESS" run-fgi    --session <dir>/fgi/sessions/FGI-01.json --out <dir>/fgi/transcripts
```

## 仓库结构

| 组件 | 作用 |
|---|---|
| `.claude/skills/persona-research` | 统一编排器 + `sample_personas.py` v2（随机/条件/配额/`--full` 26 列） |
| `.claude/skills/persona-lightsim` | 配额问卷与 2-Pass + `interview_harness.py` / `aggregate_judgments.py` / `build_opencrab_pack.py` / `local_llm.py` |
| `.claude/skills/persona-idi` | 1:1 隔离深度访谈、双边交叉验证与实时对话 |
| `.claude/skills/persona-fgi` | 4-8 人焦点小组（盲态初衷、少数派保护、独立复盘） |
| `.claude/skills/persona-country-analysis` | 单国实数筛选、子群体交叉与 7 段式报告 |
| `.claude/agents/persona-*` (8 个) | `brief-auditor` / `country-analyst` / `batch-judge` / `distiller` / `idi-interviewer` / `respondent` / `fgi-moderator` / `synthesis-critic`（全部 `model: inherit`） |
| `tests/` | 声明式智能体契约测试 + v2 确定性端到端测试 |

## 真实运行示例

未经删改的 v2 / v2.1 决策与假设驱动 Research Ladder 实录（均包含 `decision.json`、事前封印 `hypotheses.json`、2-Pass 判定与子群体分化告警、6 门禁审计 `6/6 PASS`、可查询 `persona_pack.sqlite3` 及离线 `research_board.html`）与 Mode 1A 十国市场扫描：

- [`examples/fandom-rp/`](examples/fandom-rp/) — **韩美 B2C 上线与 v2.1 Stage 2 变现及价格弹性阶梯**（韩国+美国 `n=100` 配额样本，3 档价格×5 种变现模型捕捉激励广告 `30.3%` 品牌折损流失 + 4 场 1:1 IDI）
- [`examples/en-daily-life/`](examples/en-daily-life/) — **英语三国 3 日行为日记需求挖掘与 9 款候选应用淘汰赛**（美国+新加坡+印度 `n=200`，按事前封印门槛诚实否决全部 `0/9` 候选方案）
- [`examples/hso-v3/`](examples/hso-v3/) — **开源开发者工具全 4 模式阶梯（问卷 + 1:1 IDI + 6 人 FGI）**（韩美工程师与 PM `n=50`，`92% no` 证伪全部 3 项创始人假设并转向 `/doctor` 一键插件）
- [`examples/corp-llm-billing/`](examples/corp-llm-billing/) — **B2B 企业跨职级多利益相关者 LLM 采购与计费研究**（韩国高管/部门主管/IT研发/行政职员四层 `n=100`，披露重度 Agent API 成本与条款限制后 `52%` 立场转向混合部署 + 5 场跨职级 IDI）
- [`examples/quest15/`](examples/quest15/) & [`examples/triproll/`](examples/triproll/) — Mode 1A 十国×1,000 人本地语言筛选精读与对抗评审
- [`examples/sample-personas.md`](examples/sample-personas.md) — 所有配额（`quota.json`）与固定随机种子样本的确定性复现指南

## 注意事项与开源协议

- **Agreement is not fidelity：** 合成画像代表统计人口结构而非真实行为日志。所有报告与 HTML 看板均固定标注“待验证假设”，并要求在最终决策前执行真实用户验证清单。
- **协议：** 代码采用 [MIT](LICENSE)；数据集遵循 NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) 的 [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)（以及衍生精简包 [`dominicDK94/nemotron-personas-lite`](https://huggingface.co/datasets/dominicDK94/nemotron-personas-lite)）。
