# 过日子感

Status: ready-for-agent

范围（用户选定）：**天气、纪念日、信件/日记、每日行程**，逐项可关。不做 ASMR 通话、环境音。
术语以 `GLOSSARY.md` 为准；可参考 `her_now.py`（「此刻」）、`today.py`、`her_weather.py`、`schedule.py`。

## Problem Statement

她现在已经知道「今天是什么日子」（生日、节假日、她站过的 live 的往年同日）、知道天气、知道制作人排的每周工作——但这些都是资料，不是「她在过自己的日子」。用户想让她像在过日子：有自己的每日安排，有只属于两个人的纪念日，会写下/收到日记或信，还会随口提天气。用户还希望每一项都能单独关掉。

## Solution

新增一组「过日子」玩法，在设置里一类（`/settings/daily-life`），四个开关：天气、纪念日、日记、每日行程，默认都开，逐项可关。

- **天气**：接住现有 `her_weather` 的天气告知，开关关掉时不再把天气给角色；开着时她会在合适的时候顺口提天气（已有规则）。
- **纪念日**：按「和这位角色第一次说话的那天」算——相识日。今天是相识 N 周年（N≥1）时，她在「此刻」里知道。
- **日记**：她每天写一小段日记（后台模型，按可见的记忆 + 当天的对话写），用户在设置里翻看。
- **每日行程**：她自己每天的安排（几点做什么），由后台模型按她的人设/作息生成一天一份，写在「此刻」里让她能提。

## User Stories

1. 作为制作人，我希望在设置里看到「过日子」这一类，有四个开关，逐项能关。
2. 作为制作人，我关掉「天气」后她就不再提天气，也不再为她查天气；重新打开恢复。
3. 作为制作人，我希望在相识周年那天，她记得「今天是你和制作人认识 X 周年的日子」。
4. 作为制作人，我希望翻看她的日记，看到她写的这一天。
5. 作为制作人，我希望她有自己的每日安排（今天在做什么），偶尔顺口提起。
6. 作为制作人，我关掉某一项后，别的项照旧。
7. 作为制作人，我希望这四项默认都开着，不用配就直接有。
8. 作为制作人，我希望这四项不额外花钱太多：日记和行程每天至多生成一次、按需生成。
9. 作为制作人，我希望日记只写她看得到的记忆，不写别人的私密记忆。
10. 作为部署者，我希望这些开关是按用户存的，删用户时一起删。

## Implementation Decisions

- **开关**：新表 `daily_life_off(user_id TEXT NOT NULL, feature TEXT NOT NULL, PRIMARY KEY (user_id, feature))`；行存在 = 关。feature ∈ `weather` / `anniversary` / `diary` / `plan`。登记进 `database.USER_DATA`。默认全开。
  - `/api/account` 多返回 `daily_life: { weather: bool, anniversary: bool, diary: bool, plan: bool }`（true = 开）。
  - `PUT /api/account/daily-life/{feature}` body `{ on: bool }`，204；feature 不认识 → 404/422。
  - 前端 `Account` 类型加 `daily_life`。
- **天气**：`HerNow.weather` / `lines` 的这一项看 `daily_life.weather`；关掉时 `weather()` 直接回 None，提示词里没有天气这一段。「此刻」的其它项不受影响。
- **纪念日**：新模块 `anniversary.py`（或并入 `today.py`）：每位角色「相识日」= 这位用户和这位角色还留着的对话里最早 `created_at` 的（东京）月日。在 `today_lines` 之后追加一条：今天是相识日且满 N（≥1）周年 → 「今天是你和制作人认识的第 N 周年的日子……」。开关 `anniversary` 关掉就不给这条。
- **日记**：新表 `her_diaries(user_id, character_id, day TEXT, text TEXT, created_at TEXT, PRIMARY KEY (user_id, character_id, day))`（day 是东京日期）。`diary.py`：`eidolon` 里按需生成——看某天的日记时，没有就用后台模型（`config.lease().keys.memory_llm`，同 producer_views/你的小档案的做法）读该角色**可见的记忆** + 当天（或最近）的对话摘要，写一段 80–200 字的第一人称日记，写进表。**每天每位角色至多一篇**；之后再看只读已存的。接口：`GET /api/diaries/{character_id}?day=`（最近一篇/某天），`GET /api/diaries/{character_id}` 列最近的若干篇。前端在「过日子」页里看（或单独的子区）。
- **每日行程**：新表 `her_day_plans(user_id, character_id, day, plan TEXT, created_at)`；`GET` 或首回合时按需给当天生成一份（后台模型，按人设 + 星期 + 已有的工作/日程），写成一段「今天她打算做的事」。写进「此刻」的 `today` 一段（`plan` 开关关掉则不给）。每天至多生成一份。
- **逐项可关**：四个开关分别控制上面四处；关掉后不生成、不查询、不进提示词。
- 文案进 `i18n/zh.ts`；`DESIGN.md` 设置一节补这一类。

## Testing Decisions

- **开关**：HTTP（`make_client`）：默认全开（`/api/account` 的 `daily_life` 全 true）；PUT 关掉后变 false、`daily_life_off` 有行；未知 feature 拒绝；未登录 401。
- **天气**：开关关掉后 `HerNow.weather` 不调、提示词不含天气（参照 `test_producer_weather.py` 的写法）；开着照旧。
- **纪念日**：造一个一年前的对话，`today_lines` 里出现周年那句；开关关掉没有。
- **日记 / 行程**：假的后台模型 → 生成一次、缓存、第二次不再调模型；只把该角色可见的记忆给模型（私密不外泄）；开关关掉不生成。
- 前端只测 `lib/` 纯逻辑（如有）；组件人工验。

## Out of Scope

- ASMR 通话、环境音（用户明确不做）。
- 日记/信的「寄」与回信（先只读）。
- 日程的时间表 UI（只进提示词，不做可编辑页面）。
- 纪念日自定义（只做相识日，其他先不做）。
- 日记 / 行程进数据包。
- 日记 / 行程的手动重写。

## Further Notes

- 现有 `today.py` 已经讲生日、节假日、live 周年——纪念日是在它之外再加的「属于你和她的日子」。
- `letters` 配置项（`Settings.letters` / `EIDOLON_LETTERS`）是残留，没有任何模块用它；不要被它误导——本 spec 的「日记」是新建。
- 现有 `schedule.py` 是制作人给偶像排的工作日程，不是她自己的每日行程，别混。
