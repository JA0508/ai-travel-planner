# CQ-B：机场身份与接驳截止（2026-11-07）

范围仅为 CQ-B；不代表重庆闭环、四城真实 provider 或朋友测试完成。

## 已接入

- 到达/离开地点独立候选，显式确认；前后端均阻止未确认身份生成，不加入景点列表。
- 正式 Draft → TravelIntent → ItineraryRequest 传递确认后的 provider ID 与坐标；relative legacy handoff 只有身份已核验才放行。
- 最终排程及自动补全之后，以机场→首项、末项→机场的高德驾车结果校验边界。独立 arrive-by 截止优先；未知、缺端点、超时返回可恢复错误，候选生成不会吞掉接驳错误。
- 保存历史核验时间、端点、时长和截止。再生成保留约束并重新查询；局部修改复用历史证据时必须端点一致且仍满足截止，否则拒绝。改变机场/目的地须重新确认。
- 新字段均为可选或默认空，旧保存模型仍可读取；没有数据库迁移。

## 验证（固定数据，真实密钥置空）

- 后端 `.venv/bin/python -m pytest -q --tb=short`：574 passed / 3 skipped；之后包含新增截止冲突 schema 回归的三组定向测试 20 passed。
- `npm run test:workspace`：195 passed；`npm run test:browser-smoke`：92 passed；`npm run typecheck`、`npm run build` 通过。
- Playwright `Relative travel windows persist`：1 passed，验证机场待确认、生成禁用及刷新保留。
- Playwright `Reloading after a lost route-save response recovers the saved route`：1 passed，既有保存恢复回归，不是 CQ-B 真实地图闭环。
- `npm audit --omit=dev`：0 vulnerabilities；`git diff --check` 通过。
- 已有环境没有 coverage 模块，未安装工具，不能声称覆盖率达到 80%。

## 未关闭的验收

- 尚未跑真实重庆 provider 生成→修改→刷新闭环，不标记 CQ-B 实际验收通过。
- 接驳按驾车核验，包含时长不包含值机、排队、班次；UI 明示此范围。
- 到达日没有活动端点或离开日没有活动端点时安全阻断；尚未自动以已确认住宿补建接驳段。
- 历史端点检查不等于实时路况刷新；新端点必须重新生成核验。
- 本地提交，不推送、不部署；原有 plan.md/todo.md 未提交改动保留。
