# 07: 恋爱模式的成人向互动开关

**What to build:** 恋爱模式里可选的成人向互动：按角色（和世界线）分开的开关，默认关；只对 18 岁及以上的角色开放，而且要先开恋爱模式。开着时提示词允许有性意味的互动，仍照人设与分寸；关着时和原来一样。判断模型不能把成年恋人之间双方自愿的性意味互动算成「不该说的话」。

**Status:** done

- [x] 存储 `romance_adult_on`（user_id 是 scope，character_id），登记 USER_DATA；关掉恋爱模式时一起关掉
- [x] `GET /api/romance` 返回 `on`、`adult`、`adult_allowed`；`PUT /api/romance/{character_id}/adult`：未满 18 岁 403、未开恋爱模式 409、未知角色 404、未登录 401
- [x] `romance_lines(adult=True)` 多一段 `ROMANCE_ADULT_LINE`；回合（文字 / 通话）和主动搭话都按两个开关与年龄传
- [x] 判断模型：只有两个开关都开、角色成年时，`turn_state` 才带关系说明；`out_of_line` 不把双方自愿的性意味互动算越界（骚扰、拒绝后继续、侮辱、威胁仍照常算）
- [x] 前端恋爱模式页加成人向互动开关：未满 18 岁、未开恋爱模式时禁用并说明
- [x] 文案、GLOSSARY、DESIGN、测试

## Comments

### 实现说明（票 07）

- 存储：新表 `romance_adult_on(user_id, character_id)`（`romance.py`，`user_id` 是 scope：用户或用户::世界线），登记 `database.USER_DATA`；`Romance.adult_on / adult_on_for / switch_adult`；`Romance.switch(..., False)` 同时删掉成人开关。`ADULT_AGE = 18`。
- API：`GET /api/romance` 现在返回 `{"on": [...], "adult": [...], "adult_allowed": [...]}`；新增 `PUT /api/romance/{character_id}/adult`，body `{on: bool}`——未知角色 404、未登录 401、未满 18 岁 403、没有恋爱模式 409。
- 提示词：`romance_lines(adult=False)` 不变；`adult=True` 多一段 `ROMANCE_ADULT_LINE`：成年恋人；上一段的「不写露骨的内容」「性方面的要求仍然不接受」和人设里同类禁令让位，别的硬性规则照旧；私密且心情合适的场合可以接受或主动性意味的互动（调情、挑逗、亲吻、爱抚、性爱），照自己的性格、口吻和步调；他说停或她说不要就停；有别人或工作场合仍不做。`engine._romance_state` 同时读两个开关并按年龄再守一次；回合和主动搭话都传 `adult` 给 `romance_lines`。
- 判断模型：`turn_state(..., adult=True)` 加 `关系: 已开启成人向互动的成年恋人（双方自愿）`；`AffinityJudge` / `RetrievalJudge` 及 Metered / Live 封装、`Retrieval.retrieve` 透传 `adult`；`affinity_judge` 的 `_SCENE` 与 `out_of_line` 的问题、判据说明成年恋人双方自愿的性意味互动不算，拒绝后继续、侮辱、威胁照旧。只有角色成年且成人开关开着才传 `adult=True`。
- 前端：`RomanceState` 类型和 `switchRomanceAdult`；`RomanceSettings` 多一个开关，未满 18 岁或未开恋爱模式时禁用并说明；`zh.ts` intro / hint 与新增文案；组件注释。
- 验证：`test_romance_mode.py` 8 passed；相关判官 / 检索 / 回合测试 177 passed；数据库 / 判官阈值 36 passed；`ruff` 通过；前端 `tsc --noEmit` 通过、`vitest run` 1157 passed。本地构建版 Playwright（390×844）：默认真乃显示未满 18 岁说明，选恋鐘后成人开关在恋爱模式关时禁用，开恋爱后可开，接口状态 `on:[kogane], adult:[kogane]`。用当前对话模型抽测：成人开关关时恋鐘对「更亲密」仍收着，开了以后接受并保持口吻；在大家面前仍拒绝并改到独处。已重新构建并重启 :3000 前端与 :8000 后端。
- 文档：`GLOSSARY.md` 新增「成人向互动」条目并更新「恋爱模式」；`DESIGN.md` 二级说明同步。
