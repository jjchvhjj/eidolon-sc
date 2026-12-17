# 04: 世界线

**What to build:** 多条「世界线」（平行世界）：可新建、改名、切换、归档。不同世界线的聊天、记忆、动态互不可见。当前世界线存在服务器上（多设备一致）。

范围（eidolon-sc 的「用户的那些东西」里要隔离的）：conversations（含 messages / events / reach_outs / calls / photos / user_images）、memories（含 vectors）、moments（含点赞评论等）、以及由它们派生的 affinities / producer_views / her_diaries / her_day_plans 等看实现时的清单。档案（producer profile）和账号层设置不隔离。

**Blocked by:** None

**Status:** ready-for-agent

- [ ] `worldlines` 表（id, user_id, name, created_at, archived_at）；一条默认线「主线」
- [ ] 各用户数据表带世界线字段 / 或等价隔离办法（实现时定）
- [ ] 现有数据归到默认线
- [ ] API：列出、新建、改名、切换、归档（+ 未归档）；未登录 401
- [ ] 前端：切换入口（顶栏 / 设置），新世界线后数据清空可见的隔离
- [ ] 测试：两条线的会话/记忆/动态互不可见；切换恢复各自数据；归档后看不到

## Comments

### 评估（2026-12-17）—— 还没动手代码

- eidolon-sc 的「用户的东西」到处是 `user_id`：store.py 175 行、memory.py 112 行、moments.py 126 行提到它（SQL 与函数参数）。「聊天 / 记忆 / 动态互不可见」＝ conversations、memories、moments 三张（带子表）按世界线分区。
- 试过的两条路与坑：
  1. **作用域 user_id**（把 `user_id` 换成 `{user}::{line}` 让 SQL 天然隔离）：engine 里 `conversation.user_id` 还被当账号 id 用 —— `read_profile`、`read_user_limits`、`reach_outs_off`/`moments_off`/`romance_on`、`happenings` 等；scope id 查不到这些账号级行 → 要到处加 base-user 映射，容易埋雷。不可取。
  2. **`worldline_id` 列**（推荐）：给 conversations / memories / memories_vectors / moments / moment_plans / moment_users 加 `worldline_id TEXT NOT NULL DEFAULT ''`；把所有相关 SQL 加上 `AND worldline_id = ?`、insert 写上；把 `worldline` 参数穿过 store / Memories / Moments 的 facade（engine、app、producer_views、diaries、data_package 等调用点一起改）；背景任务（reach_outs / moments 排程）决定对「当前线」还是所有线跑；已有数据归默认线（'' 或 'main'）；最后 API + 前端切换器 + 数据包 / 删除用户的收尾。
- 工作量约等于一个中大型 feature（数百处 SQL + 调用点），本轮先做了较小的票 05 恋爱模式并提交（`2ab9dbc`）。票 04 按上面的方向 2 继续。

### 已做（2026-12-17）：世界线表 + API + 前端 + 对话隔离

- 新 `worldlines.py`：表 `worldlines(id, user_id, name, created_at, archived_at)`、`worldline_state(user_id, current_id)`（已登记 USER_DATA）；`MAIN = "main"`（默认线，老数据都算它）。`Worldlines.listed/current/create/rename/switch/archive`；`_ensure` 给没有的用户补「主线」+ state=main；最多 20 条（未归档）；不能归档当前线。
- 新 `worldlines_api.py`：`GET /api/worldlines` → `{worldlines: [{id,name,created_at,archived_at,is_current}]}`；`POST /api/worldlines` `{name}` → 201；`PUT /api/worldlines/{id}` `{name}`；`POST /api/worldlines/{id}/switch` → 204；`POST /api/worldlines/{id}/archive` → 204（当前线 409）。都在 `app.py` `add_worldline_routes`。
- `assembly.py`：`worldlines = Worldlines(database, clock)` → `Backend.worldlines`。
- **对话隔离**：`store.py` 的 `conversations` 加 `worldline_id TEXT NOT NULL DEFAULT 'main'`（`_open` 里 `_add_missing_columns` 迁移）；`Conversation.worldline_id` 字段；`create_conversation/list_conversations/latest_conversations` 多 `worldline="main"` 参数；`_conversations` / `_latest_conversations` / `_CURRENT` 都按 worldline 过滤；`_insert_conversation` 写入 worldline；`_delete_conversation` 用对话自己的线判断是否当前。
- `app.py`：`conversation_or_404` 多查「对话的 worldline == 当前 worldline」→ 别条线的对话 id 一律 404；`/api/conversations` 的新建/列表/latest 都带 `await backend.worldlines.current(user_id)`。
- 前端：`lib/api.ts` 的 `Worldline` + `getWorldlines/createWorldline/renameWorldline/switchWorldline/archiveWorldline`；新 `components/WorldlinesSettings.tsx`（列表，「当前」标记，切到这条 / 改名 / 归档 / 新建；动了就 reload 让别的页重新取数）；新设置类 `worldlines`（第三组 data-package 后面）、`SettingsCategoryPage`、`layout.tsx` `WorldlinesIcon`（Lucide `Layers`）、`i18n` `settings.worldlines`、`settings.categories.worldlines`。
- 测试 `tests/test_worldlines.py`（3 项）：默认只有 main；新建后两条且 main 仍当前；main 的对话在新线看不到（latest 空、列表空、按 id 404）；新线新建对话只属于新线；切回 main 又看到旧的、看不到新的；改名；当前线不能归档 409；归档后不列表、switch 404；未登录 401。
- 验证：新测试 3 passed；全量 `pytest -n auto` **2154 passed**；`ruff`、`tsc --noEmit` 通过。

### 已做（2026-12-17）：记忆的世界线隔离（作用域 id）

- `memory_scope(user_id, worldline)`（memory.py）：主线 / 没线 → 原 user_id；别的线 → `"{user_id}::{worldline}"`。memories 的 user_id 就是作用域 id —— 20 多条 SQL 一句没改。
- memory.py 里 6 处 `conversation.user_id` 换成 `memory_scope(conversation.user_id, conversation.worldline_id)`：`begin`（clearings/settle）、`for_reaching_out`、`_write_down` 的 `_hold`、`_write` 里的 user_id、`_add` 的 user_id、`MemoryTurn.candidates`。
- `app.py`：`/api/memories` 的 list/delete/clear/patch 用 `scope = memory_scope(user_id, await backend.worldlines.current(user_id))`；`producer_views.get(...)` 与 `diaries.ensure_today(...)` / `diaries.recent(...)` 也传 scope（小档案、日记连带 per-line）。`Memories._notify(scope)` → `producer_views.invalidate(scope)` 正好对得上。
- **外键坑**：`memories.user_id REFERENCES users(id)`，scope id 不是 users 行 → `FOREIGN KEY constraint failed`。`_open` 里加了一次性重建迁移 `_REBUILD_MEMORIES`：`CREATE TABLE memories_without_fks`（去掉 user_id 与 conversation_id 两个 REFERENCES）→ 复制 → `DROP TABLE memories` → rename → 重建索引。不能 `ALTER TABLE memories RENAME`（FK 开时重命名会验证不存在的 conversations → reembed 测试炸了，改成建新表再改名）。
- 新测试 `tests/test_worldline_memories.py`：主线记一条（CAT）→ 切新线 `GET /api/memories` = [] → 新线记一条（TRIP）→ 切回主线只剩 CAT。
- 验证：全量 `pytest -n auto` **2155 passed**（含 reembed 回归）。

### 已做（2026-12-17）：动态 + 恋爱模式 的世界线隔离

- `store.InTouch` 多 `worldline: str = "main"`；`read_in_touch` SQL 按 (user, character, worldline) 分组返回。
- `moments.py`：引入 `memory_scope / scope_user`；`_unplanned` 以 `memory_scope(each.user_id, each.worldline)` 为键；`_standing` 里 limits / switched_on / affinity 用 `scope_user(...)` 读（用户级）；`switch_of` 规范化到真实用户；`_plan` / `_post` 的 `schedules.done_on` 与 `activity.begin` 用 `scope_user(plan.user_id)`；`tier_up`（engine 的升档 listener）由 engine 传 scope；`moments_api.py` 全部路由传 `scope_of(backend, user_id)`。
- engine `_keep` 的 tier_up listener 现在传 `memory_scope(conversation.user_id, conversation.worldline_id)`。
- **FK**：moments / moment_plans / moment_users / moments_off 的 `REFERENCES users(id)` → `_open` 里在 `PRAGMA foreign_keys=OFF` 期间重建（`*_without_fk` → 复制 → DROP 旧 → rename → 重建索引）。需要关 FK：这几个是父表（moment_circle 等引用 moments），直接 DROP 会违反外键。
- `romance.py`：`romance_on.user_id` 改用作用域（schema 不再 REFERENCES users），`_open` 迁移重建；engine 的 `self._romance.on(...)` 传 `memory_scope(...)`；`account_api` 的 `/api/romance` GET/PUT 用 scope → 恋爱模式按世界线分开。
- 测试：`tests/test_worldline_moments.py`（主线 moment 只在主线 `/api/moments` 可见，切别的线看不到；别的线的 moment 只在别的线可见）；`test_romance_mode.py` 加 `test_romance_mode_is_per_worldline`。
- 验证：8 项 worldline 相关测试 passed；全量 `pytest -n auto` 2156 passed，1 个计时 flaky（`test_fish_segments`，单跑 passed）。
- 已知的降级（非主线里）：moments 的 `_her_now.read(scope,…)` 读不到真实用户的 profile / 日程 / 天气等（这些还是按真实 user_id 存的）——动态内容会少些上下文，但不会串线。

### 原计划：动态的世界线隔离

- `memories` / `memory_vectors` / `moments`（含 moment_plans、moment_users 等）还没按 worldline 分。
- 计划：给这些表加 `worldline_id TEXT NOT NULL DEFAULT 'main'`；把 `worldline` 参数穿过 `Memories` / `Moments` 的 facade（engine 从 `conversation.worldline_id` 取；app 从 `backend.worldlines.current(user_id)` 取）；相应 SQL 加过滤、insert 写入；`read_in_touch` / `_unplanned` 等按 (user, worldline) 分组；背景任务（moments 排程、reach_outs 的 `current_conversations()`）对每条线的对话各自处理。
- 之后：`romance_on` 加上 worldline 维度（票 05 的后半）。

### 落地方案（原记录）

- 表 `worldlines(id TEXT PRIMARY KEY, user_id TEXT NOT NULL, name TEXT NOT NULL, created_at TEXT NOT NULL, archived_at TEXT)`；`worldline_state(user_id PRIMARY KEY, current_id TEXT NOT NULL)`（默认线 id = `"main"`；已有数据 `worldline_id = 'main'`）。
- API：`GET/POST /api/worldlines`、`PUT /api/worldlines/{id}`（改名 / 切换 / 归档）—— 简化成 `PATCH` 一个 body `{name?, archived?}` + `POST /api/worldlines/{id}/switch`。
- 前端：设置里一页「世界线」：列表（当前线打勾）、新建、改名、切换、归档。
- 切换后所有列表（会话 / 记忆 / 朋友圈）都只看到当前线的。
