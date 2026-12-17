# 03: 自动判定保密、数据包与文档

**What to build:** 用户说「别告诉别人」这类话时自动标私密；数据包导出 / 导入保留范围；文档补上。

- 写记忆的提取提示词加一条规则：制作人这句话里明确要求保密（如「别告诉别人」「这是我们之间的秘密」「只有你知道就好」「别说出去」）时，这条记忆输出 `"private": true`。`parse_memories` 解析出私密标记，写入时落 `visible_to = 对话的角色 id`。只认明确措辞，不做隐式推断；误判由 02 的开关纠正。
- 数据包（`data_package.py`）：`PackagedMemory` / `CarriedMemory` / `add_carried` 带上 `visible_to`，导出时写入、导入时还原；遵守 `docs/data-package-format.md` 的版本规则。
- 文档：`GLOSSARY.md` 的「记忆」条目补「可见范围」，新增「私密记忆」条目；`docs/adr/0002-*.md` 加一条修订记录（落实预留的可见范围字段）。

详见 `.scratch/private-memories/spec.md`。

**Blocked by:** 01

**Status:** done

- [x] 明确说「别告诉别人 / 我们之间的秘密」这类话时，该条记忆自动标私密；没说时不标
- [x] 数据包导出含 `visible_to`，导入到新用户后仍只对原角色可见
- [x] `memory_eval` 支持预置私密记忆（`StartingMemory.private` / `_ScriptedBackground`），可写私密召回题
- [x] `GLOSSARY.md` 与 ADR-0002 更新
- [x] 后端 `ruff` / `pyright` 无新增错误；单测已写（本机 sandbox 拦 pytest，交 CI）

## Comments

### 实现说明（票 03）

- 自动判定（`memory.py`）：
  - 提取提示词 `_INSTRUCTIONS` 加一条规则：明确要求保密（「别告诉别人」「这是我们之间的秘密」「只有你知道就好」「别说出去」）时这条记忆 `private` 写 true；JSON 格式说明同步更新。
  - `parse_memories` 解析 `private`（只认 `is True`，其它值都不算），`NewMemory` 加 `private` 字段，`_add` 写入时 `visible_to = 对话角色`（private 时）或 NULL。
- 数据包（`data_package.py`）：
  - `FORMAT` 3 → 4（新格式带记忆可见范围；旧格式照读）。
  - `PackagedMemory` 加 `visible_to`；`of()` 只在非共享时写 `visible_to`（全是共享记忆的包保持旧形状），`carried()` 带过去。
  - `memory.py` 的 `CarriedMemory` 加 `visible_to`，`add_carried` 导入时落库（角色已不在配置里时，读时 `_memory` 归一化成共享）。
- 评测（`memory_eval.py`）：`StartingMemory` 加 `private`，`_MEMORY_FIELDS` 加 `private`，`_starting` 解析，`_ScriptedBackground` 写预置私密记忆时输出 `"private": true`——用于写「只对来源角色可见」的私密召回题。具体的 TOML 用例和基线要跑 `eidolon eval memory`（真实模型）后补，这里只做支撑。
- 文档：`GLOSSARY.md`「记忆」补可见范围、新增「私密记忆」条目；ADR-0002 加「修订（2026-12）」。
- 测试：`test_memories.py` 加「自动判定私密 / 未标则共享」两个用例；`test_data_package.py` 加「私密记忆经数据包导出导入后仍私密」用例；`test_memory_management.py` 已在 01 里加 PATCH 用例。
- 验证：`ruff` 全过，`pyright` 无新增错误（只有既有的 PIL/pydantic import 解析噪音），独立冒烟脚本验证了 `parse_memories` 私密解析 + 自动判定落 `visible_to`，通过。全量 pytest 交 CI。
