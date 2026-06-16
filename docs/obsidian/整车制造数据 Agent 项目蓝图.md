# 整车制造数据 Agent 项目蓝图

## 项目定位

`leapx` 不是单纯 ChatBI，而是面向整车制造场景的数据 Agent 后端。

目标能力：

- 能回答自然语言问题。
- 能生成受控 SQL。
- 能查询 Doris/MySQL/Flink 相关数据出口。
- 能把查询结果交给前端渲染。
- 能结合知识库给排查建议。
- 能记录失败、反馈和用户纠错。
- 能通过回放评测逐步改进。
- 能在失败时给替补方案。

## 当前网络拓扑

```text
经典 ChatBI 前端
  -> 服务器 Agent Backend
      -> Doris/MySQL/Flink 查询出口
      -> DGX Spark vLLM / Embedding / Reranker 推理接口

DGX Spark 不直连前端。
DGX Spark 不直连数据库。
```

因此：

- 服务器后端是控制面和数据面网关。
- DGX 只作为推理节点。
- 数据库 DSN、SQL Guard、权限、审计、反馈和回放都放在服务器后端。

## 当前已搭建骨架

仓库位置：

`/Users/zhaoyumeng/leapx`

### 后端框架

- Python
- FastAPI
- Pydantic
- SQLAlchemy / PyMySQL
- sqlglot
- YAML 配置

### 已有接口

| 接口 | 作用 |
| --- | --- |
| `GET /health` | 健康检查，返回指标数、数据集数、dry-run 状态、策略模型数 |
| `POST /v1/chat` | 普通 ChatBI/Agent 问答 |
| `POST /v1/chat/stream` | SSE 流式问答 |
| `POST /v1/feedback` | 用户反馈、点踩、纠错 |
| `GET /v1/replay/failed` | 抽取失败 trace 用于回放 |
| `GET /v1/runtime/policy` | 查看模型与工具使用策略 |

### 当前核心模块

| 模块 | 文件 | 说明 |
| --- | --- | --- |
| Agent harness | `src/leapx_agent/agent/harness.py` | 一次请求的主编排 |
| Intent router | `src/leapx_agent/agent/router.py` | 首版规则路由 |
| Tool registry | `src/leapx_agent/tools/registry.py` | 工具注册和调度 |
| SQL tools | `src/leapx_agent/tools/sql_tools.py` | 语义匹配、SQL 生成、SQL Guard、SQL 执行 |
| Semantic layer | `src/leapx_agent/semantic/*` | 指标、维度、数据集加载与匹配 |
| SQL generator | `src/leapx_agent/sql/generator.py` | 调用 SQL 模型或模板 SQL |
| SQL Guard | `src/leapx_agent/sql/guard.py` | 只读、白名单、角色、limit 校验 |
| SQL executor | `src/leapx_agent/sql/executor.py` | dry-run 或 Doris/MySQL 查询 |
| DGX LLM client | `src/leapx_agent/llm/openai_compatible.py` | OpenAI-compatible vLLM 客户端 |
| Feedback store | `src/leapx_agent/feedback/store.py` | trace/feedback JSONL |
| Replay builder | `src/leapx_agent/loop/replay.py` | 失败案例抽取 |
| Memory provider | `src/leapx_agent/memory/*` | 记忆接口和 Obsidian 项目记忆 |
| Runtime policy | `src/leapx_agent/policy/*` | 模型与工具策略加载 |

### 当前配置

| 配置 | 说明 |
| --- | --- |
| `.env.example` | 服务、DGX、数据库、dry-run 环境变量 |
| `config/semantic/metrics.yaml` | 指标样例 |
| `config/semantic/dimensions.yaml` | 维度样例 |
| `config/semantic/datasets.yaml` | 数据集样例 |
| `config/model_policy.yaml` | 模型与工具使用策略 |
| `evals/manufacturing_questions.yaml` | 首批制造业评测问题 |

### 当前已覆盖指标样例

- DTS 超差率
- 涂胶断点率
- 产量
- 节拍达成率
- 单车能耗

### 当前验证状态

已执行：

```bash
cd /Users/zhaoyumeng/leapx
. .venv/bin/activate
pytest -q
```

结果：

```text
7 passed
```

## 当前能力边界

### 已经具备

- 从 prompt-only 进入 Agent harness 形态。
- 支持语义层驱动的 SQL 生成。
- 支持 SQL Guard。
- 支持工具 trace。
- 支持 feedback 和 replay 数据入口。
- 支持 dry-run，避免骨架阶段误查生产库。
- 支持模型/工具策略配置化。
- 支持前端普通接口和 SSE 接口。

### 尚未完成

- 未接真实 Doris/MySQL 测试库。
- 未接真实 DGX vLLM 服务。
- 未实现真实 RAG。
- 未接 reranker。
- 未实现 SQL critic/verifier 小模型。
- 未实现完整 loop 任务调度。
- 未实现自动评测报表。
- 未实现生产部署配置。
- 未实现权限系统和用户体系对接。

## 模型与工具策略

策略文件：

`/Users/zhaoyumeng/leapx/config/model_policy.yaml`

文档：

`/Users/zhaoyumeng/leapx/docs/model-tool-policy.md`

### 默认模型分工

| 场景 | 模型/方式 | 说明 |
| --- | --- | --- |
| 意图路由 | rules-first / 小模型 | 当前规则优先，后续可用小模型 |
| Text-to-SQL | `xiyansql-14b` | 只生成候选 SQL，不直接执行 |
| 知识库召回 | `qwen3-embedding-8b` | SOP、质量复盘、指标字典 |
| RAG 排序 | reranker | 后续补 |
| SQL 校验 | sqlglot + SQL critic | 当前规则优先，后续加 critic |
| 结果解释 | analyst/chat model | 后续补 |
| 高难兜底 | 外部大模型 API | 只传脱敏 schema、聚合结果、错误摘要 |

### 默认工具主链路

```text
metric_query:
semantic_match -> sql_generate -> sql_guard -> sql_execute
```

### 诊断链路完整版

```text
diagnosis:
semantic_match
-> sql_generate
-> sql_guard
-> sql_execute
-> knowledge_retrieve
-> rerank
-> analyst_summary
-> fallback_plan
```

## Loop 与自进化设计

项目目标不是让 Agent 在线上任意修改自己，而是做：

```text
可审计 Agent
-> 可回放 Loop
-> 自动生成候选修复
-> 人工确认
-> 发布新语义层/提示词/SQL 模板/工具策略
```

### 运行记录

每次请求记录：

- 用户问题
- 用户角色
- session_id
- 意图
- 语义匹配结果
- 生成 SQL
- SQL Guard 结果
- SQL 执行结果
- fallback 是否触发
- tool traces
- 最终回答

### 反馈记录

用户可反馈：

- 点赞
- 点踩
- 原因
- 修正问题
- 期望答案

### 回放案例

从以下情况进入 replay：

- SQL Guard 拒绝
- SQL 执行失败
- fallback 触发
- 用户点踩
- 空结果
- 慢查询
- 前端渲染失败

### 自进化发布边界

允许自动生成候选：

- 新 few-shot
- SQL 修复建议
- 字段映射建议
- 指标同义词建议
- fallback 策略建议
- 知识库补充建议

不允许自动直接上线：

- 生产语义层口径
- 数据权限
- 表白名单
- SQL 模板
- 指标公式

这些必须人工确认。

## 完整版目标架构

```text
ChatBI 前端
  -> Agent Backend
      -> API Auth / Session
      -> Intent Router
      -> Runtime Policy
      -> Tool Registry
          -> Semantic Match
          -> SQL Generate
          -> SQL Verify
          -> SQL Guard
          -> SQL Execute
          -> Knowledge Retrieve
          -> Rerank
          -> Analyst Summary
          -> Fallback Planner
      -> Memory Layer
          -> Project Memory / Obsidian
          -> Business Memory / RAG
          -> Runtime Memory / Trace
      -> Loop Engine
          -> Failed Case Builder
          -> Batch Replay
          -> Eval Report
          -> Candidate Fix Generator
          -> Human Review Queue
```

## 完整版模块清单

### 1. API 层

需要补：

- 鉴权
- 角色权限映射
- 前端 session 管理
- SSE 完整事件
- 错误码规范
- 请求限流

### 2. 语义层

需要补：

- 真实 DTS 表
- 真实涂胶表
- 真实产量表
- 真实节拍表
- 真实能源表
- 指标责任人
- 口径版本
- 字段血缘
- ADS/DWS 表选择规则

### 3. SQL 能力

需要补：

- 接 `xiyansql-14b`
- schema prompt
- few-shot 示例库
- SQL repair
- SQL verifier
- explain/dry-run
- 慢查询保护
- 聚合表优先策略
- 明细下钻权限

### 4. RAG 能力

需要补：

- 文档入库
- chunk 策略
- embedding 调用
- reranker
- 引用来源
- SOP / 质量复盘 / 工艺标准 / 历史异常案例

### 5. 诊断能力

需要补：

- DTS 根因模板
- 涂胶根因模板
- 能源异常模板
- 节拍异常模板
- 产量异常模板
- 跨域关联分析

### 6. Loop 能力

需要补：

- replay CLI
- 定时任务
- eval 指标
- 失败归因
- 候选修复生成
- 人工审核队列
- 版本化发布记录

### 7. 记忆能力

需要补：

- 项目记忆：Obsidian
- 业务记忆：知识库向量索引
- 运行记忆：trace/feedback/replay
- 用户偏好记忆
- 工厂/车间上下文记忆

## 建议实施顺序

### Phase 1：接通真实后端链路

目标：

- 前端能调用服务器后端。
- 后端能 dry-run。
- 后端能访问测试 Doris/MySQL。
- 后端能调用 DGX vLLM。

任务：

- 部署 FastAPI。
- 配置 `.env`。
- 接 `xiyansql-14b`。
- 配只读 Doris/MySQL 账号。
- 保持 `SQL_DRY_RUN=true` 直到人工确认。

### Phase 2：真实语义层

目标：

- 让 DTS、涂胶、产量、节拍、能源可以稳定问数。

任务：

- 替换 YAML 样例为真实表。
- 补 20-50 个核心指标。
- 建首批 50-100 个真实问题 eval。
- 调整 SQL prompt 和模板。

### Phase 3：RAG 与建议

目标：

- 能回答“为什么”和“怎么排查”。

任务：

- 接 embedding。
- 接 reranker。
- 入库 SOP、质量问题记录、工艺标准。
- 输出引用来源。

### Phase 4：Loop 与自进化

目标：

- 能从失败中形成可审查改进。

任务：

- 定时抽取失败 trace。
- 批量 replay。
- 输出 eval report。
- 生成候选修复。
- 人工确认后发布。

### Phase 5：生产化

目标：

- 可正式给业务使用。

任务：

- 权限系统。
- 审计。
- 日志。
- 限流。
- 监控。
- 部署脚本。
- 数据脱敏。
- 外部 API fallback 安全策略。

## 关键文件索引

### 仓库文件

- `/Users/zhaoyumeng/leapx/README.md`
- `/Users/zhaoyumeng/leapx/AGENTS.md`
- `/Users/zhaoyumeng/leapx/.env.example`
- `/Users/zhaoyumeng/leapx/config/model_policy.yaml`
- `/Users/zhaoyumeng/leapx/config/semantic/metrics.yaml`
- `/Users/zhaoyumeng/leapx/docs/agent-architecture.md`
- `/Users/zhaoyumeng/leapx/docs/frontend-api-contract.md`
- `/Users/zhaoyumeng/leapx/docs/model-tool-policy.md`

### Obsidian 文件

- `02-其他项目/leapx/决策记录.md`
- `02-其他项目/leapx/待确认事项.md`
- `02-其他项目/leapx/每日概览/2026-06-17.md`
- `02-其他项目/leapx/Claude Code 后续补全提示词.md`
- `02-其他项目/leapx/整车制造数据 Agent 项目蓝图.md`

