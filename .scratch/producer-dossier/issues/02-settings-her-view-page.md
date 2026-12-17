# 02: 设置页「她眼中的你」

**What to build:** 设置里新增一类「她眼中的你」（`/settings/her-view`），选角色看该角色由记忆派生的小档案。

- 设置分类加一类「她眼中的你」：一级摘要（例如「你和她之间的小档案」）；`settingsCategory`、导航、i18n 同步。
- 页内：角色选择（复用角色目录 / 搜索），下面是正文（`text-body`、prose 宽度）。
- 状态：生成中显示 `Spinner` + 文案；失败显示 `FailureNotice` + 重试；空态 `Empty`「她还不了解你」；成功显示正文。
- 切换角色时：有缓存秒出，没有就生成（加载态）。
- 文案进 `i18n/zh.ts`；`DESIGN.md` 设置一节补上这一类。
- 前端 `tsc --noEmit` 通过；新增 `lib/` 纯逻辑（如有）配 vitest。

详见 `.scratch/producer-dossier/spec.md`。

**Blocked by:** 01

**Status:** done

- [x] 设置一级有「她眼中的你」并能进入
- [x] 能选角色，看到该角色的小档案正文
- [x] 加载中、失败可重试、空状态、成功四种状态都有
- [x] 切换角色读到缓存秒出，否则走加载态
- [x] 文案进 i18n，DESIGN.md 更新
- [x] `tsc --noEmit` 通过

## Comments

### 实现说明（票 02）

- `lib/api.ts`：加 `ProducerView` 类型和 `getProducerView(characterId)`（`GET /api/producer-views/{id}`）。
- `lib/settingsCategory.ts`：第一组插入 `her-view`（「profile, memories, her-view, stats」）；测试 `settingsCategory.test.ts` 的预期同步。
- 新组件 `components/HerViewSettings.tsx`：`SettingsPane category="her-view"`；角色 `Select`（默认第一位，来自 `useDirectory().characters`）；请求状态用 `useRef` 代次防止切换时旧响应覆盖；`FailureNotice` + 「再试一次」按钮；加载中 `Spinner` + 「正在生成…」；空态 `Empty`「她还不了解你」；正文 `whitespace-pre-line`。
- `SettingsCategoryPage.tsx` 的 PANELS 加 `"her-view": <HerViewSettings />`；`layout.tsx` 的 ICONS 加 `"her-view": HerViewIcon`。
- `theme/icons.ts`：加 `HerViewIcon`（Lucide `Sparkles`）。
- `i18n/zh.ts`：`settings.categories` 加 `"her-view": "她眼中的你"`；新增 `settings.herView`（intro、characterLabel、loading、retry、empty）。
- `DESIGN.md` 设置一节改了类数（十一类）、加了图标、网址、二级说明和「她眼中的你」小段。
- 验证：`tsc --noEmit` 通过；vitest 用例（settingsCategory 预期）已改，但因本机 sandbox 拦 `child_process.spawn`，`npm test` / `next build` 本地跑不了，交 CI。
