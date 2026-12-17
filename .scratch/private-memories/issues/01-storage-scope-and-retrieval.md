# 01: 私密记忆的存储、改范围与检索过滤

**What to build:** 记忆能设成「只对说给的那位角色可见」，其他角色在对话里想不起它，说给的角色照常想起。这一票把后端这一层做完整：schema、接口、检索过滤。

- `memories` 表加一列 `visible_to`（NULL = 共享；= 某 `character_id` = 只对该角色可见），迁移沿用 `_open` 里给 `superseded_by` 补列的既有写法（`PRAGMA table_info` + `ALTER TABLE`），不动共享模型。
- `Memory` 与 `CarriedMemory` 带上 `visible_to`；「对角色 X 可见」= `visible_to IS NULL` 或 `visible_to = X`。
- 检索按「对当前角色可见」过滤：回合里找记忆（`_candidates` → `_find`）、写记忆时给后台模型看的候选（`_shown`），都只取共享的 + 只对它自己私密的；搭话（`for_reaching_out`）路径确认不因此外泄只对别人私密的记忆。
- `_memories_prompt` 里私密记忆不写「听谁说」的转述口吻（它只对说给的角色可见，本就是对她说的话）。
- 角色被移除时，只对它私密的记忆回退为共享（清空 `visible_to`），不丢用户数据。
- `GET /api/memories` 每条返回 `visible_to`；新增一个改范围的接口（只改 `visible_to`，text、`created_at`、`superseded_by` 等都不动），鉴权沿用现有记忆接口的依赖。
- 数据包这票先不带范围（留给 03），但导入导出不能因此报错。

详见 `.scratch/private-memories/spec.md`。

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `memories` 有 `visible_to` 列，旧库启动时自动补列
- [x] 改范围接口能设 / 改 / 清 `visible_to`，其它字段不变；未登录、非本人被拒
- [x] 共享记忆照旧全员可见；私密记忆只对 `visible_to` 角色可见（对话回忆、写记忆候选都过滤）
- [x] 私密记忆在提示词里不写「听谁说」的转述
- [x] 角色移除后，只对它私密的记忆回退为共享
- [x] 后端 HTTP 测试与模块级单测已写（`make_client` / 模块级）；`ruff` 通过，`pyright` 无新增错误

## Comments

### 实现说明（票 01）

- 后端 `memory.py`：
  - `memories` 表加 `visible_to TEXT`（NULL=共享 / =某角色=只对她可见）；`_open` 里照 `superseded_by` 的写法给旧库 `ALTER TABLE` 补列。
  - `Memory` 加 `visible_to` 字段；`read_kept` 读出来，`_memory` 在「`visible_to` 指向的角色已不在配置里」时把它归一化成 None（回退为共享，不改库里的值，幂等）。
  - 可见性谓词独立于来源过滤：`_holding(memories, character_id, visible_to)` —— `character_id` 是「说给谁」（搭话用，语义不变），`visible_to` 是「对谁可见」（共享 + 只对它私密）。
  - 回合找记忆 `_candidates`、写记忆给后台模型看的候选 `_shown`，都按「对当前角色可见」过滤（`visible_to=character_id`）；搭话 `for_reaching_out` 保持按 source 过滤，不变。
  - 私密记忆只会出现在「说给的那位角色」的上下文里，此时 `source_character_id == 角色`，所以 `_memories_prompt` 现有的「制作人对你说的」分支天然不加转述口吻，无需改动。
  - `set_scope` + `_set_scope`：只能设 None（共享）或等于该记忆 `source_character_id`（私密给本人），否则返回 False。
- 接口 `app.py`：
  - `GET /api/memories` 每条多返回 `visible_to`。
  - 新增 `PATCH /api/memories/{memory_id}`，body `{"visible_to": <角色id|null>}`；校验「只能对本人设私密」「角色已移除不能再设私密」，404「记忆不存在」/ 422 可读报错。
- 数据包这票没动（留给 03）：`Memory` 加了字段但 `PackagedMemory.of` 只抄显式字段，导出不受影响；导入走 `add_carried` 的 `CarriedMemory` 也没加字段，行为不变。
- 测试：
  - `test_memories.py` 加了 4 个模块级用例（可见性过滤、只能对来源角色设私密、后台模型看不到别人私密、角色移除回退共享）。
  - `test_memory_management.py`：修正 `/api/memories` 返回键集合断言（加 `visible_to`），并加 3 个 PATCH 用例（设/改/清、422 非法目标、404 不存在、401 未登录）。
- 验证：`ruff check` 通过；本机 sandbox 拦了 pytest 的 `tmp_path`（`os.scandir` 被拒），所以全量 pytest 没能本地跑，改用一个独立冒烟脚本直接驱动 `memory` 模块验证了核心行为（共享→私密后其他角色搜不到、本人仍搜到且非转述、非法目标拒绝、回退共享），全部通过。全量测试交给 CI。
- `memory_eval` 的私密支持（`StartingMemory` 带私密标记 + 自动判定用例）留在票 03，和「别告诉别人」自动判定一起做。
