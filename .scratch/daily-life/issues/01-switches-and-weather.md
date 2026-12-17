# 01: 过日子开关与天气开关

**What to build:** 设置里多一类「过日子」，四个开关（天气、纪念日、日记、每日行程），默认全开；关了「天气」她就不再提天气、也不为她查天气。

- 新表 `daily_life_off(user_id, feature)`（行存在 = 关；feature ∈ weather/anniversary/diary/plan），登记 `database.USER_DATA`。默认全开。
- `/api/account` 返回 `daily_life: {weather, anniversary, diary, plan}`（true=开）；`PUT /api/account/daily-life/{feature}` body `{on: bool}` → 204；不认识 feature 拒绝；未登录 401。
- `HerNow.weather` / `lines` 的天气看 `daily_life.weather`：关掉时 `weather()` 回 None、提示词没有天气；其它「此刻」项不受影响。
- 前端：`Account.dailyLife`、新设置类 `daily-life`（「过日子」）、四个 `Switch`；图标、i18n、DESIGN.md。

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `daily_life_off` 表 + `USER_DATA`
- [x] `/api/account` 有 `daily_life`，默认全 true；PUT 能开关、未知 feature 拒绝
- [x] 关掉天气后：不查天气、提示词没有天气；打开照旧
- [x] 设置里有「过日子」一类、四个开关可用
- [x] 后端 HTTP 测试 + `ruff`/`pyright`；前端 `tsc --noEmit`

## Comments

### 实现说明（票 01）

- 新模块 `daily_life.py`：`DailyLife(db)`，表 `daily_life_off(user_id, feature)`（有行=关）；`FEATURES=("weather","anniversary","diary","plan")`；`switches(user_id)`、`on(user_id, feature)`、`switch(user_id, feature, on)`；未知 feature 抛 `UnknownFeature`。`database.USER_DATA` 加了 `daily_life_off`。
- `assembly.py`：建 `DailyLife(database)` → 传进 `HerNow(..., daily_life=…)` 和 `Backend.daily_life`。
- `her_now.py`：`weather()` 多 `user_id` 参数，用户关了 `weather` 就返回 None（不查天气、不进提示词）；`lines()` 不变（known_weather 已是 None）。`engine.py` 两处 `weather(...)` 调用带上 `conversation.user_id`。
- `account_api.py`：`/api/account` 多返回 `daily_life`（四开关布尔）；`PUT /api/account/daily-life/{feature}` body `{on}` → 204，未知 feature 404；`DailyLifeSwitch` 模型。`api.ts`：`Account.daily_life`、`DailyLifeFeature`/`DailyLifeSwitches`、`switchDailyLife`。
- 前端：新组件 `DailyLifeSettings.tsx`（四个 `Switch`，逐项拨、`accountChanged` 乐观更新、失败回滚 + FailureNotice）；settings 类 `daily-life`（「过日子」）——`settingsCategory.ts`（第一组，`her-view` 后）、`SettingsCategoryPage.tsx`、`layout.tsx` ICONS（`DailyLifeIcon` = Lucide `Sun`）、`i18n/zh.ts` 的 `settings.dailyLife.features.*`、`DESIGN.md` 一级/二级/网址/图标。
- 测试：新 `tests/test_daily_life.py`（默认全开、关开、未知 feature 404、未登录 401、关天气后提示词无天气且不查、打开恢复）；`test_sign_in.py` 里 `/api/account` 的整字典断言补上 `vision` 和 `daily_life` 两项。
- 验证：`ruff` 通过；`tsc --noEmit` 通过。
