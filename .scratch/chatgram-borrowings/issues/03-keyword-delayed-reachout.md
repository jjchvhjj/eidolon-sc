# 03: 关键词触发的延时搭话

**What to build:** 用户说了「我要去忙了」这类话（关键词），约 2 小时后角色主动发一条消息追问 / 关心（走现有 `reach_outs` 的到点队列和投递）。每个（用户、角色）一条待发的延时任务；静默时段、限额照旧。

**Blocked by:** None

**Status:** ready-for-agent

- [x] 新表登记 `USER_DATA`：待发的延时任务（用户、角色、对话、触发词、到点时间）
- [x] 用户消息命中关键词 → 安排一条（去重：待发中不重复排）
- [x] `reach_outs` 到点时处理；受限（安静时段、用户关了搭话、限额）与现有搭话一致
- [x] 测试：命中排一条、不到点不发、到点发、没命中不排
- [x] 文案 / 关键词在 `i18n` 或后端常量，可改

## Comments

### 实现说明（票 03）

- `reach_outs.py`：
  - 常量 `KEYWORD_DELAY = timedelta(hours=2)`、`KEYWORDS = ("去忙","先忙","要忙了","去开会","要开会","开会去","去工作","上工了")`（消息里出现的最先那个就是它）。
  - 表 `reach_out_keywords(id, conversation_id, keyword, said, said_at, due_at)` + 索引；`database.USER_DATA` 与 `CONVERSATION_DATA` 都登记（随用户 / 对话删除）。
  - 新 `ReachOuts.said(conversation, text)`：reach-outs 开着且角色认识、命中关键词 → `_plan_keyword` 插一行，`due_at = now + 2h`；同一个 `conversation_id` 已有等待的就不重复排（`_plan_keyword` 里查）。
  - `run_due()` 保留原有 due 流程之外，多 `_keyword_due(...)`（用 `current_conversations()` 的 map）。
  - `_keyword_reach_out(...)`：对话没了/结束了/没回合/角色不认识 → 删；用户关了搭话、限额 turns_per_hour=0、`_tier` 为 None（冷却/冷淡/疏远）→ 删；夜里（`_at_night`）→ 推到明早 `_morning_after + MORNING*draw`（UTC iso）；当天搭话次数已满 → 推到明天早上；正在回合/通话 → 等下个 tick；生成：走 `self._engine.reach_out(..., hint=_keyword_hint(task))`（用部署者 chat_llm）、`activity.begin("reach_out")`、`store.add_reach_out(conversation.id, said, current.last_contact, in_call)`、`reach_out_recorded_as(...)`、删掉任务行。失败 → 记 failed + 删。
  - `_keyword_hint`：告诉模型「制作人刚才说过「…」，像是要去忙一会儿。现在过了一阵，可以自然地关心一句（比如问问忙完了没有、累不累）…」。
- `engine.py`：`reach_out(..., hint: str | None = None)`，`hint` 作为 about_turn 的一项（在 moments 之后）进提示词。
- `app.py` `text_turn` 的 `events()`：`async for event in turn` 结束之后 `await backend.reach_outs.said(conversation, body.text)`（只在用户发过文本的回合结束时排）。
- `GLOSSARY.md` 加「关键词延时搭话 (Keyword Reach-out)」。
- 测试 `tests/test_keyword_reachouts.py`（3 项）：说「我要去忙了，回头聊。」→ 1 行 keyword=`去忙`、due = now+2h → 现在 run_due 不发 → `clock.advance(hours=2)` + run_due → 收到那条搭话（「忙完了吗？」）、任务行没了、提示词里含引导句「像是要去忙一会儿」；没说关键词不排；reach_outs 关着不排。
- 验证：新测试 3 passed；既有 `test_reach_outs.py` 31 passed、`test_database.py` 4 passed；`ruff` 通过、import OK。
