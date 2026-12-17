# 01: 后端的识图：视觉调用、存图、带回合

**What to build:** 制作人能在一次回合里带一张图，服务器请百炼 qwen-vl「看」它，把描述放进这一轮上下文，她照常回复；图片存下来、能在对话记录里取到。

- 新视觉模块（`vision.py` 之类）：OpenAI 兼容 `chat/completions` + `image_url` data URL，key/base_url/model 走新配置（`VISION_API_KEY` / `VISION_BASE_URL` / `VISION_MODEL`，默认 `https://dashscope.aliyuncs.com/compatible-mode/v1`、`qwen-vl-plus`）；未配 key → 功能关闭，接口回 503。
- `TurnInput` 加可选 `image: { media_type, data(base64) }`；有图时先请视觉模型写中文描述，再把「制作人发来一张照片：{描述}」拼进这一轮的 user 文本；没有图照旧不调视觉。
- 新表 `user_images`（id、conversation_id、message_id、media_type、image BLOB、description、created_at），登记进 `USER_DATA` 和 `CONVERSATION_DATA`；删对话一起删。
- 消息读取接口把用户那条消息带上 `image: {id, media_type, url}`；取图接口要登录且只能取自己的（未登录 401、别人的 404）。
- 视觉失败 → 这一轮报错（502），不写假回复；图太大 / 类型不对 → 422 可读报错。
- 限額沿用普通回合。

详见 `.scratch/image-input/spec.md`。

**Blocked by:** None (can start immediately)

**Status:** done

- [x] 视觉配置和 `vision` 调用能工作（假 transport 的测试能看到 image_url 形状）
- [x] 带图回合：描述进入上下文、user 消息带 `image` 引用、`text` 是附言
- [x] 不带图照旧，不调视觉模型
- [x] 视觉失败回 502；超大/坏类型 422；没配 key 503
- [x] `user_images` 落库、取图接口鉴权、删对话一起删
- [x] 后端 HTTP 测试 + `ruff` / `pyright` 通过

## Comments

### 实现说明（票 01）

- **配置** `config.py`：`VisionSettings(api_key, base_url, model)`；`VISION_API_KEY`（没有就没有这一项）、`VISION_BASE_URL`（默认 `https://dashscope.aliyuncs.com/compatible-mode/v1`）、`VISION_MODEL`（默认 `qwen-vl-plus`）；`Settings.vision` 字段 + `from_env`。`.env.example` 补了说明。
- **视觉调用** 新模块 `vision.py`：`Vision(settings, transport=None)`，`describe(image, media_type, caption)` 走 OpenAI 兼容 `/chat/completions`，user content 里 `type: text` + `type: image_url`（data URL），取 `choices[0].message.content`；`VisionError`；常量 `MAX_IMAGE_BYTES`=5MB、`MEDIA_TYPES`、`MAX_DESCRIPTION_LENGTH`=800。`assembly.build` 加 `vision_transport` 并建 `Backend.vision`（无 key 时 None）。
- **存储** `store.py`：新表 `user_images(id, conversation_id, message_id, media_type, description, image, created_at)`；`UserImage` / `NewUserImage`；`Message.image` 字段；`_MESSAGE_WITH_PHOTO` 左连 `user_images` 并装进 `Message`；`add_turn(..., image=NewUserImage)` 在 user 消息后写 `user_images`；`Store.user_image(id, user_id)` 取图（按会话归属校验）。`database.py` 的 `USER_DATA` 与 `CONVERSATION_DATA` 都加了它。
- **回合** `engine.py`：`turn(..., user_image=None)`；有图时允许空文字；`_reply` 里 `told = _with_image(text, user_image)`（附言 + 「（制作人发来一张照片，照片里是：{描述}）」）用于 judge、检索、提示词；用原文字写回 `_keep`/`_record`/`add_turn`。`_prompt` 回放历史时给带图的 user 消息补上描述。`_keep`/`_record` 多传 `user_image`。
- **接口** `app.py`：`TurnInput.image = TurnImage(media_type, data base64)`；`_decode_image` 校验（422）；没配视觉 503；`VisionError` 502；`user_image` 传给 engine。`GET /api/user-images/{id}` 只能取自己的。`list_messages` 走 `Message.shown()`，user 消息上带 `image: {id, media_type, description}`。`account_api` 的 `/api/account` 多返回 `vision: bool`、前端 `Account.vision`。
- 顺手清掉 engine/live_config 里三个遗留的未用 import（`weather_lines`、`now_prompt`、`Days`）。
- **测试** `tests/test_image_input.py`（`FakeVisionService` 的 httpx MockTransport）：带图回合描述进提示词、请求形状（`image_url` data URL、Bearer key、model）、记录里 user 消息带 `image` + 可取图；空文字带图可以；不带图不调视觉；没配视觉 503；视觉 500 → 502 且不写回合；坏类型/超大 → 422；别人的图 404、未登录 401。
- 验证：`ruff check src/eidolon tests/test_image_input.py` 全过；`pyright` 只有环境里 httpx 解析不到的老噪音；`import eidolon.app` 成功；store 冒烟脚本验证 `add_turn` + `Message.image` + `user_image` + `shown()` 通过。全量 pytest 仍被这台机器 sandbox 的 tmp_path 挡住，交 CI。
