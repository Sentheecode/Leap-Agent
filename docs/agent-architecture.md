# leapx 整车制造数据 Agent 架构

## 借鉴原则

本项目会借鉴 Hermes、Claude Code、Loop Agent 等系统的成熟思想，但不直接复制疑似泄漏或闭源实现。

可借鉴的抽象：

- 工具注册与调度分离
- 工具调用 trace
- 记忆 provider 生命周期
- 失败结果分类
- 离线回放和评测集驱动改进

不可做：

- 直接复制泄漏源码
- 直接暴露生产库给模型裸查
- 让线上 Agent 自动改生产规则、语义层或 SQL 模板

## 当前模块

- `AgentHarness`: 一次用户请求的编排入口。
- `IntentRouter`: 首版规则路由，后续可替换成小模型或分类器。
- `ToolRegistry`: 注册和调度工具。
- `SemanticRepository`: 加载制造业指标、维度、数据集。
- `SqlGenerator`: 调用 xiyansql/vLLM 或模板 SQL。
- `SqlGuard`: 限制只读、白名单表、角色权限和行数。
- `SqlExecutor`: dry-run 或 Doris/MySQL 执行。
- `FeedbackStore`: 写入 trace 与用户反馈。
- `ReplayDatasetBuilder`: 从失败 trace 中生成回放案例。
- `MemoryProvider`: 可插拔记忆接口。
- `ObsidianProjectMemory`: 项目记忆落到共享 Vault。

## 部署拓扑

当前按以下网络约束设计：

```text
已有 ChatBI 前端 -> 服务器 Agent Backend
服务器 Agent Backend -> Doris/MySQL/Flink 可查询出口
服务器 Agent Backend -> DGX Spark vLLM/Embedding/Reranker 接口
DGX Spark 不直连前端
DGX Spark 不直连数据库
```

这个拓扑下，服务器后端负责：

- API 鉴权
- 意图路由
- 语义层
- SQL Guard
- 数据库连接
- 审计记录
- 反馈与回放
- 调用 DGX 推理接口

DGX 负责：

- SQL 生成模型
- 通用问答/解释模型
- embedding
- reranker
- 后续候选模型评测

不要把数据库 DSN、表权限和审计逻辑放到 DGX 侧。

## 下一步

1. 对接真实 vLLM 服务。
2. 对接 Doris/MySQL 测试库。
3. 将语义层字段替换成真实 ADS/DWS 视图。
4. 增加 RAG：知识库、SOP、质量问题记录、工艺标准。
5. 增加前端 SSE 流式事件：thinking、tool_call、tool_result、chart、done。
6. 增加离线 replay 命令，每日回放失败案例。
