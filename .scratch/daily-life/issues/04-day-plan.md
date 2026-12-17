# 04: 她自己的每日行程

**What to build:** 她每天有一份自己的安排（今天打算做什么），写进「此刻」让她能随口提起。

- 新表 `her_day_plans(user_id, character_id, day TEXT, plan TEXT, created_at TEXT, PRIMARY KEY (user_id, character_id, day))`；`day` 是东京日期；`USER_DATA`。
- 第一次用到（回合的「此刻」读）时，若当天还没有，就用后台模型按她的人设 + 星期 + 已有的工作/日程生成一份「今天她打算做的事」（几个时段，一句一句），写进表。每天至多一份。
- 写进「此刻」的 `today` 一段（`plan` 开关关掉则不给）；语气规则同「此刻」其它条目：可以提，不强行。
- 开关 `plan` 关掉就不生成、不进提示词。
- 测试：假后台模型 → 生成一次、当天复用；开关关掉不生成；只把这人设/公开信息给模型（不带别人的私密）。

**Blocked by:** 01

**Status:** done

- [x] `her_day_plans` 表 + `USER_DATA`
- [x] 当天按需生成一次、缓存
- [x] 写进「此刻」的 today 段
- [x] 开关生效
- [x] 测试 + lint / 类型检查

## Comments

### 实现说明（票 04）

- 新 `day_plan.py`：`DayPlans(db, characters, daily_life, clock, lease)`（`lease=config.lease`）；表 `her_day_plans(user_id, character_id, day, plan, created_at)`（day = 东京日期），`database.USER_DATA` 加 `her_day_plans`。
  - `today(user_id, character_id)`：先看 `daily_life.on(user_id, "plan")`，关了返回 None；当天已有就读出来；否则拼提示词（角色 `sheet` + 星期几）用 `config.lease().keys.memory_llm`（部署者的后台模型，同日记 / 小档案）写（中文 40–120 字，别写制作人的安排），`answer.strip()[:800]` 存表再返回；用完 `lease.release()`。
- `engine.py`：`ConversationEngine.__init__` 多 `day_plans: DayPlans | None = None`；`_reply` 里在 `now = self._clock()` 之后 `plan = await self._day_plans.today(conversation.user_id, conversation.character_id)`（异常只 log，不影响回合）；在 `about_turn` 里、now section 之后加 `今天的安排：{plan}`。
- `assembly.py`：`day_plans = DayPlans(database, characters, daily_life, clock, config.lease)`，engine 构造 `day_plans=day_plans`。
- 测试（`test_daily_life.py` 追加）：第一回合能在那段上下文里看到「今天的安排：…」；第二次同一对话不再调后台模型（一天一份）；`plan` 开关关掉后既没有那一行、也不调模型。
- 验证：`ruff` 通过、`import eidolon.app` 通过、冒烟脚本（生成 → 复用 → 关开关→None）通过。

### 实跑验证（2026-12-17）

- 本机沙箱环境问题：Windows 上 `Path.mkdir(mode=0o700)` / `os.mkdir(0o700)`（pytest `tmp_path`、`tempfile.mkdtemp`）建出的目录 ACL 拒当前用户。用本机插件 `backend/pytest_sandbox_compat.py`（不入库）把 `os.mkdir` / `Path.mkdir` 的 mode 放宽后 `pytest -p pytest_sandbox_compat` 可跑；另修了 .venv 里 holidays / dateutil 等 6 个被 ACL 挡住的包目录。
- `pytest -n auto`：2138 项全过；高负载下偶发 1 个计时 flaky（`test_memories::test_a_memory_deleted_while_being_superseded_stays_deleted`、`test_call_turns` 的计时类），单独跑通过（与本改动无关，测试不走 engine）。
- 行程最终走部署者后台模型（一开始走 turn 的 `llms.background`，会把用户自带 LLM / 通话 / 计量的旧测试打乱）；随之更新了一些精确计数的旧测试：titles 仪表盘背景调用 2、cost_estimate（memory_llm row、usage_unknown +4）、activity_records service_calls 2、live_config_services 的 memory_keys 各多一次等。`FakeBackgroundLLM` 对行程提示词自动作答（不占脚本回复），记在 `plan_prompts`。
- `cycles.py` 两处提示词里的「他」→「制作人」（没有测试断言原文），修掉两个既有 flaky 断言（`test_affinity_prompt` 的 `"他" not in s`）。
- 前端 `vitest run`：75 files / 1157 tests passed；`next build` 成功。
- `.env` 加了 `VISION_API_KEY`（百炼 key）、`VISION_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1`、`VISION_MODEL=qwen3-vl-plus`（账号模型列表里没有默认的 `qwen-vl-plus`）；真调 `qwen3-vl-plus` 看合成图成功；起服务后 `/api/account` 的 `vision=true`、`daily_life` 四项默认 true。
- 提交：`4d44e1b feat: 识图、私密记忆、她眼中的你、过日子感`。
