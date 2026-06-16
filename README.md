# leapx Manufacturing Data Agent

整车制造数据 Agent 骨架，用于从当前的 `prompt + model` 演进到可审计、可回放、可扩展的 Agent Gateway。

第一版目标：

- 支持自然语言问题入口
- 支持意图路由
- 支持 Text-to-SQL 工具链
- 支持制造业语义层
- 支持 SQL Guard
- 支持 Doris/MySQL 查询适配
- 支持知识库建议接口占位
- 支持失败记录、用户反馈和离线回放数据沉淀

## 快速启动

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn leapx_agent.main:app --reload
```

健康检查：

```bash
curl http://127.0.0.1:8000/health
```

问答接口：

```bash
curl -X POST http://127.0.0.1:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"昨天 DTS 超差率是多少","user_id":"demo","role":"engineer"}'
```

## 接入真实模型

`.env` 中配置 OpenAI-compatible vLLM 服务。当前推荐拓扑是：前端只访问服务器后端，服务器后端再访问 DGX 推理接口。

```env
LLM_BASE_URL=http://DGX_SPARK_HOST:8000/v1
LLM_API_KEY=EMPTY
LLM_SQL_MODEL=xiyansql-14b
LLM_CHAT_MODEL=qwen-or-other-chat-model
```

## 接入 Doris/MySQL

```env
MYSQL_DSN=mysql+pymysql://user:password@host:9030/database
SQL_DRY_RUN=false
```

默认 `SQL_DRY_RUN=true`，避免骨架阶段误查生产库。

## 推荐部署拓扑

```text
ChatBI 前端 -> 服务器 Agent Backend -> Doris/MySQL
ChatBI 前端 -> 服务器 Agent Backend -> DGX Spark vLLM
DGX Spark  -> 只提供模型、embedding、rerank 等推理接口
```

原因：

- 前端和 DGX 盒子网络不通。
- DGX 盒子和数据库网络不通。
- SQL Guard、权限、审计和数据查询必须留在服务器后端。
- DGX 不持有数据库凭据，降低数据面风险。

因此，本项目后端就是控制面和数据面网关；DGX 是推理加速节点。

## 目录

- `src/leapx_agent/agent`: Agent harness、路由、编排
- `src/leapx_agent/semantic`: 制造业语义层加载与匹配
- `src/leapx_agent/sql`: SQL 生成、校验与执行
- `src/leapx_agent/feedback`: 反馈、失败记录、回放数据
- `config/semantic`: 指标、维度、数据集样例
- `config/model_policy.yaml`: 模型和工具使用策略
- `evals`: 首批制造业问题评测样例
- `docs`: 架构与交接文档
