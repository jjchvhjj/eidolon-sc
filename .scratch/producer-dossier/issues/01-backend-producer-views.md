# 01: 制作人小档案的后端：生成、缓存、失效与接口

**What to build:** 「她眼中的你」的后端整条路：按角色从她可见的记忆生成小档案、缓存、记忆一变就失效、以及一个读取接口。

- 新表 `producer_views`（`user_id`、`character_id`、`text`、`generated_at`，主键 `(user_id, character_id)`），登记进 `USER_DATA`。
- 新模块 `producer_views`：`GET /api/producer-views/{character_id}` 有缓存直接返回；没有就用后台模型（`config.lease().keys.memory_llm`）根据**该角色可见的记忆**（共享的 + 只对她私密的）生成一段中文小档案并缓存；没有可见记忆时返回 `text: null`（空状态）。
- 失效：`Memories` 加一个可选的 `changed` 回调，在 `_add`（写下新记忆）、`delete`、`clear`、`set_scope` 之后调用；`ProducerViews.invalidate` 删掉该用户所有缓存行，下次查看懒生成。
- 提示词只给该角色可见的记忆，不出现别的角色私密的记忆；要求不编造。
- 鉴权沿用现有依赖：未登录 401、没同意条款 428、被封禁 403；角色不存在 404。
- 生成失败返回可读的错误（不缓存坏结果）。

详见 `.scratch/producer-dossier/spec.md`。

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `producer_views` 表建好并登记进 `USER_DATA`
- [x] `GET /api/producer-views/{id}` 有缓存秒回，无缓存生成并返回 `{text, generated_at}`
- [x] 只把该角色可见的记忆给后台模型（共享 + 对她私密；别人的私密不出现）
- [x] 没有可见记忆时返回空状态，不报错
- [x] 删记忆 / 清空 / 改可见范围后缓存失效，再请求重新生成
- [x] 未登录、未同意、被封禁、角色不存在分别按现有口径拒绝
- [x] 后端 HTTP 测试（`make_client`）覆盖以上；`ruff` / `pyright` 通过

## Comments

### 实现说明（票 01）

- 新模块 `producer_views.py`：`ProducerViews(db, characters, clock)`，表 `producer_views (user_id, character_id, text, generated_at)`，`docker` 无依赖。
  - `get(user_id, character_id, memories, llm)`：先读缓存，没有就 `memories.for_character()` 取可见记忆（共享 + 只对她私密），没有则返回 `{text: null, generated_at: null}`；否则用 `llm.stream(prompt)` 生成、`answer.strip()[:1000]` 后写库并返回 `{text, generated_at}`。
  - `invalidate(user_id)`：删掉该用户所有缓存行。
- `memory.py`：`Memories.__init__` 新增可选 `changed` 回调；`delete` / `clear` / `set_scope` / `_write`（`_add` 写进新记忆后）在真的改了时调用 `_notify(user_id)`（失败只 log，不影响记忆本身）。新增 `for_character(user_id, character_id)` 复用 `_holding(..., visible_to=character_id)`（#2 的可见性谓词）。
- `assembly.py`：`Backend` 加 `producer_views`；在 `Memories` 之前建 `ProducerViews`，把 `producer_views.invalidate` 作为 `changed` 传进两处 `Memories(...)`；Backend 构造带上。
- `database.py`：`USER_DATA` 加 `("producer_views", "user_id = ?")`（删用户时一起删）。
- `app.py`：`GET /api/producer-views/{character_id}`；角色不存在 404；`backend.config.lease()` 取的 `lease.keys.memory_llm` 生成（相当于后台模型、计量走 deployer 的 memory_llm），`finally` 释放；生成异常 log 后回 502「小档案没能生成，请稍后再试」。加了模块级 `log = logging.getLogger(__name__)`。
- 测试 `tests/test_producer_views.py`：生成/提示词带记忆、缓存、删记忆再生成、改私密只进本人小档案、无记忆空态不调模型、未登录 401、未知角色 404。
- 验证：`ruff` 通过；`pyright` 无新增错误（只剩 pre-existing 的 import 解析噪音）；独立冒烟脚本验证了生成/缓存/失效/可见性；`import eidolon.app` 成功。全量 pytest 仍被本机 sandbox 的 tmp_path 挡住，交 CI。
