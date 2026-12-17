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

- 新 `day_plan.py`：`DayPlans(db, characters, daily_life, clock)`；表 `her_day_plans(user_id, character_id, day, plan, created_at)`（day = 东京日期），`database.USER_DATA` 加 `her_day_plans`。
  - `today(user_id, character_id, llm)`：先看 `daily_life.on(user_id, "plan")`，关了返回 None；当天已有就读出来；否则拼提示词（角色 `sheet` + 星期几）让 `llm.stream` 写（中文 40–120 字，别写制作人的安排），`answer.strip()[:800]` 存表再返回。
- `engine.py`：`ConversationEngine.__init__` 多 `day_plans: DayPlans | None = None`；`_reply` 里在 `now = self._clock()` 之后 `plan = await self._day_plans.today(conversation.user_id, conversation.character_id, llms.background)`（异常只 log，不影响回合）；在 `about_turn` 里、now section 之后加 `今天的安排：{plan}`。
- `assembly.py`：`day_plans = DayPlans(database, characters, daily_life, clock)`，engine 构造 `day_plans=day_plans`。
- 测试（`test_daily_life.py` 追加）：第一回合能在那段上下文里看到「今天的安排：…」；第二次同一对话不再调后台模型（一天一份）；`plan` 开关关掉后既没有那一行、也不调模型。
- 验证：`ruff` 通过、`import eidolon.app` 通过、冒烟脚本（生成 → 复用 → 关开关→None）通过。
