# UE5.8 MCP 实测日志噪声 vs 信号 — 2026-06-21

> 用途：把 UE 5.8 编辑器 Output Log 中**与 ModelContextProtocol 真正无关的"假错"**显式归档，避免后续轮次有人重读日志把噪声当 blocker 报警，耽误 `vp simple --asset-mode real --execute` 推进。
> 证据：`outputs/probe/ue58-{summary,inv,probe}.json` (commit `03b7c00`，session_id `61bebe7f4665181f4344eda9f9d3b716`，verdict=ready)。
> 上一阶段文档：`claude-review/docs/v3/2026-06-21-ue58-mcp-onboarding.md`、`claude-review/docs/v3/2026-06-21-opus-review-T1-completion-gate.md`。

---

## 0. TL;DR

| 日志关键字 | 真信号 / 噪声 | 处置 |
|---|---|---|
| `Created new HttpListener on 127.0.0.1:8000` | ✅ **真信号** — MCP 端口绑成功 | 无 |
| `Starting MCP server on port 8000` | ✅ **真信号** — MCP 启动 | 无 |
| `All listeners started` | ✅ **真信号** — 监听器就绪 | 无 |
| `HttpListener unable to bind to 127.0.0.1:30010` | 🟡 **噪声**（与 MCP 无关） | 用户在勾选 AI agent 插件后新引入；端口冲突是另一个 HTTP server，不是 MCP；当前 MCP 仍可工作，但建议后续轮次让该插件换端口或禁用，避免未来与其它 tool 撞车 |
| `Compiled PathTracingMainRG for RTPSO in 25390.89 ms` | 🟢 **噪声**（RTX shader 编译） | 第一次进入场景会触发，缓慢是预期行为，不影响 MCP |
| `libcurl error: 35 (SSL connect error)` + `datarouter.ol.epicgames.com` | 🟢 **噪声**（Epic 遥测） | UE 走 `127.0.0.1:7890` 代理访问 Epic 的 datarouter 上报 telemetry，代理 SSL 握手失败。每次启动都会刷，**不是 MCP 问题** |
| `LogEOSSDK: SDK Config Product Update Request Completed - No Change` | 🟢 **噪声**（EOS SDK 后台心跳） | Epic Online Services 配置更新，频繁出现无影响 |

唯一需要人判断的是 **30010 端口冲突**——但**那是另一个 HTTP server**，MCP 在 8000 上独立工作，所以 `verdict=ready` 仍成立。

---

## 1. 真实日志（截选，按时间顺序）

```
Cmd: ModelContextProtocol.StartServer
LogHttpListener: Created new HttpListener on 127.0.0.1:8000
LogModelContextProtocol: Starting MCP server on port 8000 (override with -ModelContextProtocolPort=N).
LogModelContextProtocol: Warning: Data transmitted via this plugin to your connected LLM service is Licensed Technology under the UE EULA...
LogHttpServerModule: Starting all listeners...
LogHttpListener: Error: HttpListener unable to bind to 127.0.0.1:30010
LogHttpServerModule: All listeners started
LogD3D12RHI: Compiled PathTracingMainRG for RTPSO in 25390.89 ms.
LogHttp: Warning: 000001B126A60000: invalid HTTP response code received. URL: https://datarouter.ol.epicgames.com/...
LogHttp: Warning: 000001B126A60000: request failed, libcurl error: 35 (SSL connect error)
LogHttp: Warning: 000001B126A60000: libcurl info message cache 0 (Uses proxy env variable no_proxy == '127.0.0.1,localhost,::1,ai.hhhl.cc,dc.hhhl.cc,.hhhl.cc,aikun886.cn,.aikun886.cn')
LogHttp: Warning: 000001B126A60000: libcurl info message cache 1 (  Trying 127.0.0.1:7890...)
... (CONNECT tunnel handshake, ALPN, TLSv1.3 ...)
LogHttp: Warning: 000001B126A60000: libcurl info message cache 10 (OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to datarouter.ol.epicgames.com:443 )
LogHttp: Warning: 000001B126A60000 POST ...datarouter... completed with reason 'ConnectionError' after 22.31s
LogD3D12RHI: Compiled PathTracingMainRG for RTPSO in 37053.86 ms.
```

---

## 2. 逐条判定

### 2.1 MCP 真实信号（前 5 行）

```text
LogHttpListener: Created new HttpListener on 127.0.0.1:8000
LogModelContextProtocol: Starting MCP server on port 8000
LogHttpServerModule: Starting all listeners...
LogHttpServerModule: All listeners started
```

**判定**：✅ MCP server 启动成功，可对外提供 `http://127.0.0.1:8000/mcp` 服务。

**佐证**：amara-local `vp probe-ue58-mcp` 第二次实测拿到 `session_id = 61bebe7f4665181f4344eda9f9d3b716`，verdict = `ready`，证明 MCP server 真实接受了 `initialize` 请求。

### 2.2 端口冲突（噪声，但是个值得关注的隐性风险）

```text
LogHttpListener: Error: HttpListener unable to bind to 127.0.0.1:30010
```

**判定**：🟡 噪声 / 隐性风险。

**为什么是噪声**：
- `127.0.0.1:30010` 是**另一个** HttpListener 试图绑定的端口，**不是 MCP**（MCP 在 8000）。
- 用户在勾选"一些 AI agent 插件"后**新引入**的端口占用。常见的嫌疑人：
  - AIAssistant / ToolsetRegistry.AgentSkillToolset 关联的 IDE-side bridge server（30010 是非常常见的 sidecar 端口）
  - LiveCodingToolset 的 internal dev server
- amara-local 的 vp probe-ue58-mcp 完全走 8000，不依赖 30010，所以 verdict=ready 不受影响。

**为什么需要关注**：
- 如果 AI agent 插件的 30010 端口想暴露 HTTP API，未来 `vp simple --execute` 调用 `tools/call` 时**有可能**命中那个端口而不是 8000（取决于 amara-local 的 routing）。
- 短期不影响 T1 完成门评审，长期建议：
  - 让 AI agent 插件换端口（或在 Editor Preferences 里修改）
  - 或在 `.uproject` 的 `Plugins.Enabled` 列表里临时禁用不参与 MCP flow 的 AI agent 插件，直到它们端口分配文档化

**处置**：本轮**不**阻断（不影响 MCP 8000）；下一轮 `--execute` 之前需要复核。

### 2.3 PathTracingMainRG RTPSO 编译（噪声）

```text
LogD3D12RHI: Compiled PathTracingMainRG for RTPSO in 25390.89 ms.
LogD3D12RHI: Compiled PathTracingMainRG for RTPSO in 37053.86 ms.
```

**判定**：🟢 噪声。

**为什么**：RTX Path Tracing 的 raytracing PSO 第一次编译需要把 shader pipeline state object 编译到 GPU 友好的二进制格式。25 秒 / 37 秒是首次冷编译耗时，**只在第一次进带 PathTracing 的场景出现**。非 PathTracing-only 项目不触发。

**影响**：完全不阻塞 MCP / 不影响 session 状态。

### 2.4 datarouter.ol.epicgames.com SSL 错误（噪声）

```text
LogHttp: Warning: ... invalid HTTP response code received. URL: https://datarouter.ol.epicgames.com/datarouter/api/v1/public/data?SessionID=...&AppID=UEEditor.Rocket.Release&AppVersion=5.8.0-55116800%2B%2B%2BUE5%2BRelease-5.8...
LogHttp: Warning: ... request failed, libcurl error: 35 (SSL connect error)
LogHttp: Warning: ... libcurl info message cache 1 (  Trying 127.0.0.1:7890...)
... ALPN / TLSv1.3 / OpenSSL SSL_connect: SSL_ERROR_SYSCALL ...
LogHttp: Warning: ... POST ...datarouter... completed with reason 'ConnectionError' after 22.31s
```

**判定**：🟢 噪声。

**为什么**：
- `datarouter.ol.epicgames.com` 是 **Epic Games 的 telemetry 上报 endpoint**，每次编辑器启动都会上传 usage analytics。
- 你的环境通过 `127.0.0.1:7890` 代理（疑似 Clash / v2rayN 类工具）出网，代理的 SSL 握手在 22 秒后 `SSL_ERROR_SYSCALL` 失败。
- 走 `no_proxy` 黑名单（`127.0.0.1,localhost,::1,ai.hhhl.cc,...`）**不包含** `datarouter.ol.epicgames.com`，所以即使 telemetry 上报也会被代理。

**影响**：不影响 MCP（8000 是 loopback）。UE 编辑器**不会**因为 telemetry 失败而拒绝启动，只是 telemetry 字段写 null。

**怎么消掉（如有洁癖）**：
- 把 `datarouter.ol.epicgames.com` 加到代理的 `no_proxy` / `DIRECT` 列表，或
- 编辑器加 `-NoEpicTelemetry` 启动参数，或
- 直接忽略（**推荐**——每启动刷一次而已）

### 2.5 EOS SDK 后台心跳（噪声）

```text
LogEOSSDK: LogEOS: Updating Product SDK Config, Time: 316.093933
LogEOSSDK: LogEOS: SDK Config Product Update Request Completed - No Change
LogEOSSDK: LogEOS: ScheduleNextSDKConfigDataUpdate - Time: 316.369568, Update Interval: 302.499451
```

**判定**：🟢 噪声。

**为什么**：Epic Online Services SDK 每 5 分钟拉一次配置，无变化时写 "No Change"。**不会**阻塞 MCP / 场景 / 编辑器。

---

## 3. 真正的 blocker 长什么样

如果哪天 MCP **真的**挂了，应当看到如下信号（与上述噪声对照）：

```text
LogModelContextProtocol: Error: ...
LogHttpListener: Error: HttpListener unable to bind to 127.0.0.1:8000  ← 8000 不是 30010
LogModelContextProtocol: Failed to start MCP server
```

或者 amara-local `vp probe-ue58-mcp` 报：
```
"verdict_reasons": ["probe failed: Unable to connect to MCP endpoint http://127.0.0.1:8000/mcp"]
```

到那时才需要人介入排查。

---

## 4. 行动建议（基于本轮发现）

| 优先级 | 行动 |
|---|---|
| P0 | 下一轮跑 `vp simple --asset-mode real --execute`，**MCP 8000 可用**即视为绿灯；不需要先解决 30010 端口冲突 |
| P1 | `vp simple --execute` 完成后，回头检查 outputs/probe/ue58-summary.json 的 session_id 是否在 execute 后**保持不变**或**按预期轮换**；若发现 session_id 在 execute 中途意外丢失，说明 driver 路径上有需要补的 reconnect 逻辑 |
| P2 | 把 AI agent 插件（占 30010 那个）移出 `.uproject` 的 `Plugins.Enabled` 或换一个端口；记录到 onboarding doc 第 1 节末尾 |
| P3 | （可选）datarouter 代理 `no_proxy` 加白名单消掉噪声 |

---

## 5. 变更清单（commit 摘要）

- `claude-review/docs/v3/2026-06-21-ue58-mcp-noise-vs-signal.md`：本文件
- `outputs/probe/ue58-{summary,inv,probe}.json`：上一轮 commit `03b7c00` 已固化

无代码改动。