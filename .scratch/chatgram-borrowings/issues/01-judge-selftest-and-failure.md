# 01: 判官自测 + 判官失败诊断

**What to build:** 后台「配置 → 判官」卡里多一块「判官自测」：一句固定的话试跑当前生效的判官模型，显示等级（0–4）、是否越界、是否操纵——不产生消息、不改好感、不记一次服务调用。判官每次回答成功 / 失败都留一条记录；失败要说清哪一类（超时、空响应、格式错误、网络错误、被服务拒绝、其他）、什么时间、原话；在配置页显示「最近一次成功 / 最近一次失败」。

**Blocked by:** None

**Status:** ready-for-agent

- [ ] `judge_health` 表（`last_ok_at, last_fail_at, kind, reason`）登记 `NOT_USER_DATA`
- [ ] 通过 live judge model 的每次 `ask` 都经过 `RecordedJudge`：成功记时间，失败记类 + 原话（不挡原路，异常照抛）
- [ ] `POST /api/admin/judge/test`（admin）；无判官 409；不改好感/不写消息/不记服务调用
- [ ] `GET /api/admin/judge/health`（admin）返回 `{last_ok_at, last_fail_at, kind, reason}`
- [ ] 前端：`JudgeTest` 塞进 `judge` 的 ItemCard；按钮、结果（等级/越界/操纵）、最近成功/失败
- [ ] 后端 HTTP 测试 + `ruff`；前端 `tsc` + 构建

## Comments

### 实现说明（票 01）

- 新 `judge_health.py`：
  - 表 `judge_health(id INTEGER PRIMARY KEY CHECK (id = 1), last_ok_at, last_fail_at, kind, reason)`；`database.NOT_USER_DATA` 加 `judge_health`。
  - `classify(error)` → `timeout / empty / format / network / refused / other`（看异常名 / 中文字样：超时、无法解析（0 字）=空、无法解析=格式、无法连接=网络、Refused / 「返回 」=被拒）。
  - `JudgeHealth(db, clock)`：`record_ok()`、`record_failure(e)`、`last()` → dict（`last_ok_at/last_fail_at/kind/reason`，reason 截 300 字）。
  - `RecordedJudge(inner, health)`：`ask` 成功 `record_ok`、异常 `record_failure` 后**照抛**（记录失败不影响原路径）；`aclose` 转发。records 在 `live_config` 建 judge client 时包上（初始 `__init__` 与 `_Judge.apply` 换 client 的两处，都走 `LiveConfig._recorded_judge`）。
  - `LiveConfig.__init__` 多 `judge_health=None`；`assembly.build` 建 `judge_health = JudgeHealth(database, clock)` 传进去，`Backend.judge_health`。
- 新 `admin_judge_api.py`（`app.py` `add_admin_judge_routes`）：
  - `GET /api/admin/judge/health` → `backend.judge_health.last()`。
  - `POST /api/admin/judge/test`，body `{text?: str ≤200}`，默认「今天也想见到你。」：`config.lease_judge()`（不记服务调用）→ `turn_state(character, [], text)` + `affinity_judge.QUESTIONS` → `read_answer` / `read_judged` → 返回 `{text, character, level, out_of_line, manipulation, probabilities:{levels, out_of_line, manipulation}, thresholds}`。无判官 → 409「还没有配置判官模型」；判官异常 → 502「判官没能回答：…」。不写消息、不动好感。
  - 非管理员走 `Admin` 依赖 → 404。
- 前端：`lib/adminJudge.ts` 的 `JudgeTestResult` / `JudgeHealth` / `getJudgeHealth()` / `testJudge()`；新 `components/admin/JudgeTest.tsx`（说明、按钮、结果句、最近成功/失败 + 原因，失败走 `FailureNotice`）；`AdminConfig.tsx` 在 `item === "judge"` 的 ItemCard 里渲染 `<JudgeTest />`；`i18n/zh.ts` 的 `admin.judgeTest`。
- 测试 `tests/test_judge_health.py`（5 项）：自测返回 3/False/True 且不打消息、不动 affinity、不多记 service_calls、`last_ok_at` 有值；无判官 409；非 admin 404；失败 → 502 + health 有 `kind=other`、`reason`、`last_fail_at`，随后成功一次 → `last_ok_at` 也有；`classify` 六类。
- 验证：`ruff` 通过；新测试 5 passed；`tsc --noEmit` 通过。
