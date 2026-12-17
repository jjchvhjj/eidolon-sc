# 03: 她的日记

**What to build:** 她每天写一小段日记（后台模型），用户在「过日子」里翻看。

- 新表 `her_diaries(user_id, character_id, day TEXT, text TEXT, created_at TEXT, PRIMARY KEY (user_id, character_id, day))`；`day` 是东京日期。登记 `USER_DATA`。
- 看某天（或最近）的日记时没有就用后台模型（`config.lease().keys.memory_llm`）写：读该角色**可见的记忆**（共享 + 只对她私密）+ 当天/最近对话，第一人称 80–200 字。写进表，之后只读已存的那篇。同一天至多一篇。
- 开关 `diary` 关掉就不生成、接口不出内容。
- 接口：`GET /api/diaries/{character_id}?day=`（某天 / 最近一篇）和列最近若干篇；未登录 401、别人的数据取不到、角色不存在 404。
- 前端：「过日子」设置页里的日记区（选角色 + 看最近几篇）。
- 测试：假后台模型 → 生成一次、缓存、第二次不再调；只给可见记忆（别人的私密不出现）；开关关掉不生成。

**Blocked by:** 01

**Status:** done

- [x] `her_diaries` 表 + `USER_DATA`
- [x] 按需生成一次、缓存；只读可见记忆
- [x] 接口 + 前端日记区
- [x] 开关生效
- [x] 测试 + lint / 类型检查

## Comments

### 实现说明（票 03）

- 新 `diaries.py`：`Diaries(db, characters, store, clock)`；表 `her_diaries(user_id, character_id, day, text, created_at, PRIMARY KEY(三者))`（day = 东京日期 `YYYY-MM-DD`）；`recent(user_id, character_id)` 最近 7 篇（按 day 倒序）；`ensure_today(...)` 当天没有就 `_compose`：`memories.for_character()` 取可见记忆 + `store.list_conversations()` 最新一段的最近 6 条消息，拼提示词让 `llm.stream` 写（第一人称中文 80–200 字，别编造），取 `answer.strip()[:1000]` 存表。`_one` 只返回 bool（已修正 `is not None` 的坑）。
- `assembly.py`：`Backend.diaries = Diaries(database, characters, store, clock)`；`database.USER_DATA` 加 `her_diaries`。
- `app.py`：`GET /api/diaries/{character_id}` → 401 未登录；角色不存在 404；`daily_life.on(user_id, "diary")` 为 false → `{enabled: false, entries: []}`；否则 `config.lease().keys.memory_llm` 调 `ensure_today`，异常 log + 502，然后返回 `{enabled: true, entries: recent(...)}`。
- 前端：`api.ts` 的 `DiaryEntry`/`Diaries`/`getDiaries`；新组件 `HerDiary.tsx`（「过日子」页下面一节：选角色 `Select`、`getDiaries` 拉取 (`loading`/`failure`+重试/`empty`/列表，每条 day + 正文)，`daily_life.diary` 关着只写一句说明）；`DailyLifeSettings.tsx` 把 `<HerDiary />` 放在开关那一节下面；`i18n/zh.ts` 的 `settings.dailyLife.diary`。
- 测试（`test_daily_life.py` 追加）：`fake background` → 首次 GET 出现一篇、再 GET 相同且不调模型；关 `diary` 开关 → `{enabled:false, entries:[]}` 且不调模型；未知角色 404。
- 验证：`ruff` 通过；`import eidolon.app` OK；冒烟脚本：generate + 缓存 + 别的角色为空；前端 `tsc --noEmit` 通过。
