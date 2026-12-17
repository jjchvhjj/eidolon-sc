# 04: 世界线

**What to build:** 多条「世界线」（平行世界）：可新建、改名、切换、归档。不同世界线的聊天、记忆、动态互不可见。当前世界线存在服务器上（多设备一致）。

范围（eidolon-sc 的「用户的那些东西」里要隔离的）：conversations（含 messages / events / reach_outs / calls / photos / user_images）、memories（含 vectors）、moments（含点赞评论等）、以及由它们派生的 affinities / producer_views / her_diaries / her_day_plans 等看实现时的清单。档案（producer profile）和账号层设置不隔离。

**Blocked by:** None

**Status:** ready-for-agent

- [ ] `worldlines` 表（id, user_id, name, created_at, archived_at）；一条默认线「主线」
- [ ] 各用户数据表带世界线字段 / 或等价隔离办法（实现时定）
- [ ] 现有数据归到默认线
- [ ] API：列出、新建、改名、切换、归档（+ 未归档）；未登录 401
- [ ] 前端：切换入口（顶栏 / 设置），新世界线后数据清空可见的隔离
- [ ] 测试：两条线的会话/记忆/动态互不可见；切换恢复各自数据；归档后看不到

## Comments

（待实现时补）
