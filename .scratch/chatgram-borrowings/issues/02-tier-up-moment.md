# 02: 关系升档时发一条朋友圈

**What to build:** 关系真正升一档（`affinity` 的 tier 往上走：冷淡→疏远→信任→亲近→亲密）时，角色发一条和这次升档有关的动态（`moments`）——像在朋友圈记一笔关系的里程碑。降档不发；同一次升档只发一条。

**Blocked by:** None

**Status:** ready-for-agent

- [x] 定义「升档」：judged 之后 affinity 的 tier 等级比之前高（且是她不是 cooldown/reset 等路）
- [x] 通过现有 moments 的生成/排程管线安排一条（受 moments 总开关约束）
- [x] 只发一条；不因为一次 turn 同时多条
- [x] 后端测试 + 前端无需（复用朋友圈）

## Comments

### 实现说明（票 02）

- `moments.py`：新 kind `tier_up`（`moment_draws.Kind` 的 Literal 加 `"tier_up"`）。
  - 新 `Moments.tier_up(user_id, character_id)`：`_on` 且角色认识时，`_plan_tier_up` 往 `moment_plans` 插一行 `kind='tier_up'`、`due_at=now`（东京日、birthday=0）；同 (user, character) 已有等待的 tier_up 就不重复排。
  - `_still`：`tier_up` 不受 `per_day` 限制（当天抽的动态之外额外一条）；其它条件（活跃、tier ≥ trust、用户自己的开关）照旧。
  - `_material`：`PostMaterial(..., tier_up=plan.kind == "tier_up")`。
- `moment_prompt.py`：`PostMaterial.tier_up: bool = False`；新 `TIER_UP` 提示（「今天你和制作人的关系到了一个新的阶段…这条就写这份心情…别写「好感度」「等级」这些词」），`post_prompt` 在生日那句之后追加。
- `engine.py`：`ConversationEngine` 多 `_tier_up_listeners` 和 `on_tier_up(async listener)`；`_keep` 在录完回合、cooldown 监听之后：`message.affinity` 的 `up and tier_changed` → `await listener(user_id, character_id)`（异常只 log，不炸回合）。
- `assembly.py`：`engine.on_tier_up(moments.tier_up)`。
- **顺手修了既有 bug**：`moments.py` 的两处 `for_reaching_out(..., posting=True)` 在 `memory.py` 里没有这个参数（当前仓库发任何朋友圈都会在这里 TypeError）——`for_reaching_out` 加 `posting: bool = False`，动态时用新开场白 `_POSTING`（「写动态时只能隐约呼应…」）。
- 文档：`GLOSSARY.md` 加「升档朋友圈 (Tier-up Moment)」。
- 测试 `tests/test_tier_up_moments.py`（3 项）：affinity 39 判 level 4 → +2 到 41（distant→trust）→ `moment_plans` 有 `("tier_up","mano")` → `moments.run_due()` → 1 条 moment、plan 消失、LLM 提示词里有 `TIER_UP`；没变 / 降档不排；`moments=False` 不排。
- 验证：新测试 3 passed；受 memory 改动影响的既有测试 77 passed（memories/memory_management/producer_views/daily_life/judge_health/tier_up_moments）；`ruff` 通过、`import eidolon.app` OK。
