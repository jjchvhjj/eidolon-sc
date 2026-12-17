# 02: 前端的识图：输入栏选图、预览、发送、对话里显示

**What to build:** 对话输入栏能选一张图、发之前预览、带图发送；发过的图在对话记录里能看到。

- 输入栏左侧加图片按钮（隐藏 `<input type="file" accept="image/*">`）；选图后草稿上方显示缩略预览 + 移除键。
- 发送时把 `image: {media_type, data(base64)}` 放进 `POST /api/conversations/{id}/turns` 的 body；发送中禁用；成功后清预览。
- 用户消息带图：显示缩略图（可点开看大图，参照 `PhotoViewer`），下面是附言。
- 图片大小上限（5 MB）和类型（jpeg/png/webp）前端先挡，超了给可读提示。
- 没配视觉模型时入口不出现（后端某个接口告诉前端，或收到 503 时隐藏入口）。
- 文案进 `i18n/zh.ts`；DESIGN.md 输入栏一节补上图片按钮。

详见 `.scratch/image-input/spec.md`。

**Blocked by:** 01

**Status:** done

- [x] 输入栏有图片按钮，能选图并预览，能移除
- [x] 带图发送成功；不带图照旧
- [x] 对话记录里能看到自己发的图 + 附言
- [x] 超大 / 坏类型有可读提示
- [x] 没配视觉模型入口不出现
- [x] `tsc --noEmit` 通过

## Comments

### 实现说明（票 02）

- `lib/api.ts`：`Message.image?: UserImage | null`、`UserImage` 类型、`userImageUrl(id)`、`TurnImage`；`sendTurn(conversationId, text, userId, image?)` 把 `image` 放进请求 body。
- `lib/conversationLog.ts`：user 的 Entry 加 `image?: string`（显示用的地址）；`submitted` 动作带 `image`；`toEntry` 把记录里 user 消息的 `image` 换成 `userImageUrl(id)`。
- `lib/liveConversation.ts`：`Ports.sendTurn` 多一个可选 `image`；`submit(image?)` 允许空文字带图（`(!text && !image)` 才拒绝）、`submitted` 用 `data:` URL 先显示、把 image 传给 `sendTurn`；通话中不带图（`this.call && image` 直接 return）。
- `components/conversations/ConversationDirectory.tsx`：`sendTurn` 端口把 image 转给 api。
- `components/conversations/ConversationView.tsx`：组装态（`picture`: mediaType/data/preview）和 `pictureNote`；隐藏的 `<input type="file" accept="image/jpeg,image/png,image/webp">` + `AttachImageIcon` ghost 按钮（`account?.vision` 时才有）；预览 64px 缩略图 + 移除键；`FileReader.readAsDataURL` 取 base64；类型 / 5MB / 读失败给 `role="alert"` 提示；`canSend` 加 `!busy && (draft 或 picture)`；form submit 与回车都走 `send()`，带图调用 `live.submit(image)` 后清预览；`Bubbled` 的 user 分支渲染 `UserPicture`（缩略图 + `ImageViewer` 整屏放大），空附言时不画空气泡；有图无字也能发。
- `theme/icons.ts`：`AttachImageIcon`（Lucide `ImagePlus`）；`i18n/zh.ts`：`conversation.picture`（attach/remove/preview/sent/open/viewer/tooBig/wrongType/readFailed）；`DESIGN.md` 输入栏 + Chat bubbles 补了图片键和「制作人发的图片」一段。
- 测试：`conversationLog.test.ts` 加 3 个（submitted 带图立刻显示、记录里的图映射到 user-image URL、没图不带 image）；`liveConversation.test.ts` 加 1 个（带图 submit 传给 sendTurn 并立刻显示 data URL）。
- 验证：`tsc --noEmit` 通过；vitest 因本机 sandbox 拦 `child_process.spawn` 跑不了，交 CI。
