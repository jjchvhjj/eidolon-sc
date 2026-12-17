# 05: 恋爱模式

**What to build:** 按角色（+ 世界线）单独开关的「恋爱模式」。开启后，她的提示词多一段恋爱向的提示（及主动消息也带）；关了就回到原来。默认关。

**Blocked by:** 04（按世界线分开存开关的那一半；按角色的先做了）

**Status:** ready-for-agent

- [x] 表 `romance_on(user_id, character_id)`（有行 = 开，默认关），登记 USER_DATA
- [x] 开关读写接口 + 未登录 401
- [x] 开着时进提示词（回合 + 主动搭话）；不改人设、好感度档位、记忆
- [x] 前端：新设置类「恋爱模式」`/settings/romance`：选角色 + 开关
- [x] 测试：开着提示词有、关着没有；按角色隔离
- [x] 按世界线：romance_on.user_id 用 `memory_scope(user_id, worldline)`；engine 与 `/api/romance` 都传 scope（`_open` 迁移删掉它的 users 外键）

## Comments

### 实现说明（票 05）

- 新 `romance.py`：表 `romance_on(user_id, character_id, PRIMARY KEY(user_id, character_id))`（有行 = 开；默认关）；`Romance(db)`：`on(user_id, character_id)`、`on_for(user_id)`、`switch(user_id, character_id, on)`；`romance_lines()` → `[ROMANCE_LINE]`。
  - `ROMANCE_LINE`：「恋爱模式：你和制作人现在是恋人了。和他说话可以更亲近、更黏一点——撒撒娇、吃吃小醋、说想他，用恋人之间的称呼和口吻；这份心意只你们两个知道，不要对别人讲。仍按你自己的性格来说，别每句都提你们的关系。」
- `engine.py`：`ConversationEngine.__init__(..., romance: Romance | None = None)`；`_reply` 在 plan 之后读 `romance = await self._romance.on(user_id, character_id)`，`about_turn` 在「今天的安排」之后插 `*(romance_lines() if romance else [])`；`reach_out` 同样读一次，插在 hint 之后。
- `assembly.py`：`romance = Romance(database)`，engine `romance=romance`，`Backend.romance`。`database.USER_DATA` 加 `romance_on`。
- `account_api.py`：`GET /api/romance` → `{"on": [character ids]}`；`PUT /api/romance/{character_id}` body `{on: bool}` → 204；未知角色 404；没有登录 401 由 `UserId` 依赖给。
- 前端：`lib/api.ts` 的 `getRomanceMode()` / `switchRomanceMode(characterId, on)`；新 `components/RomanceSettings.tsx`（选角色 `Select` + `Switch`，乐观与否不用：拨完重读 `/api/romance`，失败 `FailureNotice`）；`settingsCategory.ts` 第一组加 `romance`（`her-view`→`daily-life`→`romance`→`stats`）及 test；`SettingsCategoryPage` PANELS；`layout.tsx` ICONS `RomanceIcon`（Lucide `Heart`，icons.ts 导出）；`i18n/zh.ts` `settings.categories.romance` + `settings.romance`。
- 文档：`GLOSSARY.md` 加「恋爱模式 (Romance Mode)」；`DESIGN.md` 一级/二级/网址/图标改成十三类。
- 测试 `tests/test_romance_mode.py`（2 项）：默认 `{"on": []}`，没那句；`PUT on mano` → 204 → 下一回合 `context_of` 含「恋爱模式」→ kogane 的对话仍不含 → 关掉 → 不含；未知角色 404、未登录 401。
- 验证：新测试 2 passed；`ruff` 通过；`tsc --noEmit` 通过。
