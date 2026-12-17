# 02: 相识纪念日

**What to build:** 今天是她和制作人相识的周年（满 N≥1 年）时，她在「此刻」里知道。

- `anniversary.py`（或并入 `today.py`）：每位角色的「相识日」= 这位用户和这位角色还留着的对话里最早 `created_at` 的（东京）月日；今天若是相识 N 周年 → 追加一句「今天是你和制作人认识 N 周年的日子……」（语气同 today 的生日/纪念）。
- 开关 `anniversary` 关掉就不给这一句。
- `today_lines` 需要读到「相识日」：由调用方（`HerNow.lines` / engine）把这份数据传进来；别在纯函数里查库。
- 测试：造一年前的对话 → 周年那天出现；错一天不出现；开关关掉不出现。

**Blocked by:** 01

**Status:** done

- [x] 相识日按最早对话算（东京日期）
- [x] 周年当天 she 知道；平时不出现
- [x] 开关关掉不出现
- [x] 测试 + lint / 类型检查

## Comments

### 实现说明（票 02）

- 新 `anniversary.py`：`anniversary_lines(now, met)` —— 东京日期，`met` 的月日对上且 `years = today.year - met.year >= 1` 时给一句「今天是你和制作人认识 N 周年的日子。可以自然地对制作人提一句，不要每句都提；不向制作人要礼物。」，否则 `[]`。
- `store.py`：`Store.first_met(user_id, character_id)` + `_first_met`（`MIN(created_at)` of conversations 该用户该角色；转东京 date）。
- `her_now.py`：`KnownNow` 多 `met: date | None = None`；`HerNow.__init__` 接 `store: Store | None = None`；`read()` 在 `today` 类 occasion 且 `daily_life.on(user_id, "anniversary")` 时读 `first_met` 放进 `KnownNow`；`lines()` 在 `today_lines` 后追加 `anniversary_lines(now, known.met)`。
- `assembly.py`：`HerNow(..., store=store)`。
- 测试（`test_daily_life.py` 追加）：`anniversary_lines` 只在周年当天给、同一年不给、`met=None` 不给；HTTP：把 `FakeClock` 放在 2025-10-31 建对话、拨到 2026-10-31 发一句 → 提示上下文出现「认识 1 周年」；关掉 `anniversary` 开关后不出现。
- 验证：`ruff` 通过；`import eidolon.app` OK；冒烟脚本验证 `first_met`（无对话 → None、建对话后 → 当天日期、别的角色 None）与周年行，通过。
