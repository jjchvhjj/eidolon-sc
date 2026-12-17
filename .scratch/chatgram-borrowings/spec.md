# 从 283-chatgram 借鉴的五件

Status: ready-for-agent

来源：https://github.com/PuDichotomy/283-chatgram （只有 README + APK release，没有源码）的 v1.3.2 / DLC1–2 更新日志。eidolon-sc 已有的不重做（好感判官、五档关系、朋友圈、主动搭话、礼物、成就、热力图、标题……）。

## Problem Statement

读书笔记里挑了五样 eidolon-sc 还没有、值得做的：

1. **判官自测 + 失败诊断**：现在判官好不好用只能看聊天结果或日志；没有「测一下判官」的按钮，判官失败（超时/空响应/格式错/网络错）也没留一份能看的中文原因。
2. **升档朋友圈**：关系真正升一档时，没有「里程碑」的痕迹（chatgram：升档时角色发一条相关动态）。
3. **关键词延时搭话**：像「我要去忙了」这类话，之后没人追问；chatgram 会两小时后接一句。
4. **世界线**：没有并行世界——聊天、记忆、动态全都是一份。chatgram 可以新建/改名/切换/归档世界线，不同世界线的聊天、记忆、动态互不可见。
5. **恋爱模式**：没有；chatgram 可按角色（和世界线）单独开关，开了之后聊天和主动消息带恋爱向的提示。

## Solution

按顺序一张票一件；每张票自带接口、前端、测试、文档。**World line（世界线）会碰很多表，是五件里最大的一件，放在最后。**

## Implementation Decisions

- 各票的细节写在 `issues/NN-*.md`。
- 判官自测、失败诊断走 admin：`POST /api/admin/judge/test`；`GET /api/admin/judge/health`（或合进 `/api/admin/config` 的判官项返回）——见票 01。
- 升档朋友圈挂到 `affinity` 的 tier 变化处（票 02 定）。
- 关键词延时段挂在 `reach_outs` 的到期队列上（票 03 定）。
- 世界线与恋爱模式的隔离范围 / 开关粒度见票 04、05。
- 文案进 `i18n/zh.ts`，设计规范进 `DESIGN.md`（引 `GLOSSARY.md`）。

## Testing Decisions

- 后端 HTTP 测试用 `make_client`；判官用 `FakeJudge` / 假判官服务，模型提示词断言看 `context_of(llm.prompts[-1])`。
- 前端只测 `lib/` 纯逻辑（若有）。

## Out of Scope

- 群聊（chatgram 也还没做）。
- 剧情包 `.283lore` 的导入（eidolon-sc 的剧情回忆已经配好，先不做导入入口）。
- 不照抄 chatgram 的 Android 本地形态（Key 存手机、无服务器、WorkManager）。
