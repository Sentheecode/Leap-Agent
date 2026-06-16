# 前端 API 对接协议

现有前端是经典 ChatBI 界面，因此前端只需要对接服务器 Agent Backend，不需要知道 DGX 或数据库。

## 普通问答

`POST /v1/chat`

请求：

```json
{
  "question": "昨天 DTS 超差率是多少？",
  "user_id": "u001",
  "role": "engineer",
  "session_id": "optional-session-id",
  "context": {}
}
```

响应核心字段：

```json
{
  "trace_id": "string",
  "intent": "metric_query",
  "answer": "string",
  "sql": "string",
  "rows": [],
  "chart": {
    "type": "line",
    "title": "DTS 超差率 趋势",
    "x": "date",
    "y": "dts_oos_rate",
    "series": null
  },
  "fallback_used": false,
  "tool_traces": []
}
```

## 流式问答

`POST /v1/chat/stream`

SSE 事件：

- `thinking`: 后端开始路由/分析。
- `tool_result`: 每个工具调用结果，前端可渲染到调试面板。
- `done`: 最终 `ChatResponse`。

## 反馈

`POST /v1/feedback`

```json
{
  "trace_id": "response trace_id",
  "user_id": "u001",
  "rating": "down",
  "reason": "SQL 查错字段",
  "corrected_question": "昨天总装一线 DTS 超差率是多少？",
  "expected_answer": "应按总装一线过滤"
}
```

## 失败回放

`GET /v1/replay/failed`

返回失败 trace、fallback、SQL guard 拒绝等案例，用于后续离线评测和改进。

