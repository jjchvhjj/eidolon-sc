# 02: 记忆页显示并切换可见范围

**What to build:** 用户在记忆页能看到每条记忆是共享还是私密，并切换。

- 记忆列表每条显示范围：私密时标「只对 {角色} 可见」，共享时不必额外标记（或显示「共享」）。
- 每条提供一个操作把共享改成私密（落到 `source_character_id`）、把私密改回共享。角色已从配置移除（`source_character_name` 为空）的记忆不提供改成私密。
- 切换走 01 的改范围接口，成功后重新拉列表反映。
- 文案进 `i18n/zh.ts`；样式遵守 `DESIGN.md` 的记忆页规则。

详见 `.scratch/private-memories/spec.md`。

**Blocked by:** 01

**Status:** done

- [x] 记忆页每条显示「私密 / 只对 X 可见」标记
- [x] 能切换共享 ↔ 私密，切换后列表刷新反映新范围
- [x] 角色已移除的记忆不能改成私密
- [x] 前端类型检查通过（`tsc --noEmit`）；vitest 用例已写（本机 sandbox 拦 `spawn`，跑不了，交 CI）

## Comments

### 实现说明（票 02）

- `lib/api.ts`：`Memory` 加 `visible_to: string | null`；新增 `setMemoryScope(id, visibleTo)` 走 `PATCH /api/memories/{id}`。
- `lib/memories.ts`：新增 `privateMark`（私密时返回「只对 X 可见」，共享返回 null）和 `canMakePrivate`（来源角色还在配置里才可改私密）。
- `theme/icons.ts`：新增 `LockIcon`（Lucide `Lock`）、`UnlockIcon`（Lucide `LockOpen`）。
- `i18n/zh.ts`：`memories` 加 `privateTo`、`makePrivate`、`makeShared`、`makePrivateLabel`、`makeSharedLabel`。
- `MemoriesSettings.tsx`：每条记忆行尾在删除键旁边加一个锁形图标键，共享时是锁、点了改成「只对来源角色可见」，私密时是开锁、点了改回共享；私密时行内「已被取代」徽章旁边多一个「只对 X 可见」徽章；来源角色已不在配置里的共享记忆，锁键禁用。切换成功直接改本地状态（`visible_to`），不整页重取。
- 详细设计写进组件 docstring（记忆行设计本来就只在 docstring 里，不在 DESIGN.md 的独立章节）。
- 验证：`tsc --noEmit` 通过；vitest 用例（`privateMark`、`canMakePrivate`、`filterMemories` 的 fixture 加 `visible_to`）已写，但本机 sandbox 拦了 vite 的 `child_process.spawn`（EPERM），`npm test` 和 `next build` 本地跑不了，交 CI。
