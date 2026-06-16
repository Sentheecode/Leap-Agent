# 模型与工具使用策略

这份策略回答三个问题：

- 什么时候用什么模型
- 什么时候用什么工具
- 失败后怎么降级

实际配置在 `config/model_policy.yaml`。后端启动后可通过：

```bash
curl http://127.0.0.1:8000/v1/runtime/policy
```

查看当前策略。

## 默认主链路

```text
用户问题
-> IntentRouter
-> SemanticMatchTool
-> SqlGenerateTool
-> SqlGuardTool
-> SqlExecuteTool
-> Answer/ChartSpec
-> FeedbackStore
```

## 模型分工

| 场景 | 模型 | 位置 | 说明 |
| --- | --- | --- | --- |
| 意图路由 | rules-first / 小模型 | 服务器或 DGX | 首版规则优先，后续可换小模型 |
| Text-to-SQL | xiyansql-14b | DGX vLLM | 只生成候选 SQL，不直接执行 |
| 知识库召回 | qwen3-embedding-8b | DGX vLLM | 用于 SOP、异常复盘、指标字典 |
| RAG 排序 | reranker | DGX vLLM | embedding 召回后重排 |
| SQL 校验 | sqlglot + SQL critic | 服务器或 DGX | 规则先行，小模型辅助判断 |
| 结果解释 | chat/analyst model | DGX vLLM | 汇总聚合结果、解释异常 |
| 高难 fallback | 外部大模型 API | 外部 | 只传脱敏 schema、聚合结果、错误摘要 |

## 工具分工

| 工具 | 用途 |
| --- | --- |
| `semantic_match` | 匹配指标、维度、数据集 |
| `sql_generate` | 调用 SQL 模型或模板生成 SQL |
| `sql_guard` | 只读、表白名单、角色、limit 校验 |
| `sql_execute` | 在服务器后端执行 Doris/MySQL 查询或 dry-run |
| `knowledge_retrieve` | 后续接 RAG |
| `rerank` | 后续接 reranker |
| `analyst_summary` | 后续接分析/汇报模型 |

## 外部大模型 API 的边界

可以接，但只用于：

- 本地模型多次失败后的 fallback
- 离线 eval judge
- 复杂跨域分析
- 生成候选修复建议

禁止传：

- 原始 VIN 明细
- 个人信息
- 供应商敏感信息
- 未脱敏的生产明细
- 数据库连接信息

允许传：

- 脱敏 schema
- 聚合结果
- SQL 错误摘要
- 候选 SQL
- 指标口径文本

## 失败降级

优先级：

1. SQL Guard 拒绝：改写 SQL 或返回可解释拒绝原因。
2. SQL 执行失败：生成替补查询。
3. 慢查询风险：切换聚合表、缩短时间窗、强制 limit。
4. 空结果：解释可能原因，建议检查时间/车型/工位/刷新状态。
5. 知识库无命中：退回语义层建议和人工待确认项。

