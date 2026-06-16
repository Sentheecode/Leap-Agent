# Claude Code 后续补全提示词

你正在接手 `/Users/zhaoyumeng/leapx` 的整车制造数据 Agent 后端骨架。

开始前必须阅读：

- `/Users/zhaoyumeng/leapx/AGENTS.md`
- `/Users/zhaoyumeng/leapx/README.md`
- `/Users/zhaoyumeng/leapx/docs/agent-architecture.md`
- `/Users/zhaoyumeng/leapx/docs/frontend-api-contract.md`
- `/Users/zhaoyumeng/Documents/Obsidian Vault/99-协作规范/AI协作规范.md`
- `/Users/zhaoyumeng/Documents/Obsidian Vault/02-其他项目/leapx/决策记录.md`
- `/Users/zhaoyumeng/Documents/Obsidian Vault/02-其他项目/leapx/待确认事项.md`

## 当前关键约束

- 现有前端是经典 ChatBI 前端，只访问服务器后端。
- 前端与 DGX 盒子网络不通。
- DGX 盒子与数据库网络不通。
- 服务器后端负责 API、权限、语义层、SQL Guard、数据库访问、审计、反馈和回放。
- DGX 只暴露 vLLM/OpenAI-compatible 推理接口，包括 `xiyansql-14b`、`qwen3-embedding-8b` 和后续 reranker/解释模型。
- 不要让模型裸查库。
- 不要直接复制疑似泄漏或闭源的 Claude Code/LoopAgent 源码；可以借鉴 tool registry、loop、memory provider 等架构思想并重新实现。

## 已完成骨架

- FastAPI 后端
- `/v1/chat`
- `/v1/chat/stream`
- `/v1/feedback`
- `/v1/replay/failed`
- Agent harness
- Intent router
- Tool registry
- SQL generate/guard/execute tools
- OpenAI-compatible DGX LLM client
- 制造业语义层 YAML 样例
- Obsidian memory provider 接口
- trace/feedback JSONL 存储
- replay 失败案例构建器
- 前端 API 合同文档
- 模型/工具策略配置：`config/model_policy.yaml`
- 策略查看接口：`GET /v1/runtime/policy`

## 请优先补全

1. 接入真实服务器环境变量和部署配置。
   - 增加 Dockerfile / docker-compose 或 systemd service。
   - 明确后端服务端口、日志目录、反馈数据目录。

2. 对接真实 Doris/MySQL 测试库。
   - 保持 `SQL_DRY_RUN=true` 为默认。
   - 新增一个只读测试 profile。
   - 禁止非 SELECT、禁止未白名单表、限制 limit 和超时。

3. 替换语义层样例为真实 ADS/DWS 表。
   - 先覆盖 DTS、涂胶、产量、节拍、能源。
   - 每个指标必须写清楚口径、公式、粒度、维度、责任人。

4. 强化 Text-to-SQL。
   - 接 `xiyansql-14b`。
   - 增加 schema prompt。
   - 增加 SQL 修复工具。
   - 增加失败 fallback：聚合表替代、时间窗缩小、字段别名修复。

4.1. 落实模型/工具策略。
   - 阅读 `docs/model-tool-policy.md`。
   - 不要把模型选择写死在业务代码里，优先扩展 `config/model_policy.yaml`。
   - 接入外部大模型 API 时必须执行脱敏策略，不传原始 VIN、人员、供应商敏感数据和数据库连接信息。

5. 增加知识库 RAG。
   - 使用 DGX 上的 `qwen3-embedding-8b` 或服务器侧 embedding proxy。
   - 文档来源包括 SOP、质量问题记录、工艺标准、历史异常复盘。
   - 返回建议时必须附来源。

6. 增加 eval/replay 命令。
   - 从 `data/feedback/traces.jsonl` 抽失败案例。
   - 对 `evals/manufacturing_questions.yaml` 跑批量评测。
   - 输出 SQL 成功率、Guard 拒绝率、空结果率、fallback 命中率。

7. 增加前端友好的 SSE。
   - 事件建议：`thinking`、`tool_call`、`tool_result`、`chart`、`done`、`error`。
   - 不要把数据库错误原样暴露给普通用户；调试信息只给 engineer/admin。

## 验收标准

- `pytest -q` 通过。
- `GET /health` 能返回 metrics/datasets/dry_run。
- `POST /v1/chat` 对“昨天 DTS 超差率是多少”返回通过 Guard 的 SQL。
- `POST /v1/chat/stream` 能被前端 SSE 消费。
- 用户点踩后 `/v1/replay/failed` 或反馈文件能用于后续回放。
- 所有架构/口径/部署变化写入 Obsidian。
