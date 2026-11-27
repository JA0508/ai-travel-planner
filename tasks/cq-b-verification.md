# CQ-B：机场身份与接驳截止（2026-11-07）

## 2026-11-27 真实输入阻断修复

- 正式浏览器输入重庆三天、Day1 20:30到江北机场、Day3 16:30离开且14:30前到机场、第二天想去洪崖洞、每天10点开始；实际错误地要求确认“每天10点开始”和重复的“第二天想去洪崖洞”。
- 新增该原文失败回归后修复地点查询名称：排除完整的每日开始/出发时间短语，剥离明确的相对日游览前缀后复用名称去重。时间约束编译不变，地点身份仍须provider候选及显式确认。
- 后端全量584通过、3跳过；git diff --check通过。未完成修复后真实生成→修改→刷新复验，因此CQ-B仍不标记全部通过。

## 2026-11-23 Draft 与界面接通

- 新增 set_transfer_endpoint 操作，接收角色、地点查询和用户时刻；服务端查候选，仍需显式确认，客户端不能传坐标。
- 端点身份及时间随 Draft revision 保存，未确认阻止生成；确认后投影到既有 transfer_endpoint 接驳校验。
- 到达/离开表单支持保存、错误提示及同请求重试，显示最晚到达/最早出发时刻，标记非景点。
- 后端全量582通过/3跳过；其后新增真实 Draft API 保存读取测试，定向3通过。前端197通过、typecheck/build通过；新增端点保存刷新浏览器断言1通过。diff检查通过。
- 浏览器使用固定provider；真实重庆全流程、端点确认后生成与修改闭环仍待验收，不据此宣布全部 CQ-B 完成。

## 2026-11-19 后端端点契约交付（界面尚未接通）

- 新增可选 `transfer_endpoint`：明确的 provider 地点和用户时刻。空日可据此校验接驳；有活动时仍以实际活动端点为准。
- 固定数据验证了空日到达/离开、超时、未知交通、端点变化失效，以及生成→序列化恢复→再生成；定向测试31通过。
- 尚缺正式 Draft 的端点编辑/身份确认操作、前端录入及交互验收。此提交只是后端基础，不能标记 CQ-B 完成；没有本轮真实 provider 验收结果。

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

## 2026-11-14 真实 provider 浏览器复验（仍未验收通过）

- 已用现有本地配置启动 FastAPI :8000、Next :3000，无安装、无密钥读取或展示、无推送部署。
- Playwright 实际访问正式 `/trip-compiler`，输入重庆三天、第一天20:30到江北机场、第三天16:30离开且14:30前到机场及原六地点。页面保留三个时刻并显示“接驳待核验”。
- 真实地点服务部分请求返回空候选；机场“重新查找地点”可恢复，返回机场与地铁候选。显式选择两次“重庆江北国际机场”，刷新后到达、离开均显示“已确认”，且保持非景点角色。
- 原案例未进入生成：鹅岭二厂候选为空或商店/餐厅/酒店，山城步道候选为空或建兴坡等，不能擅自确认不匹配地点。其余景点未自动选择。生成按钮保持禁用。未完成生成、修改、保存revision及刷新闭环，不计重庆通过。
- 空到达/离开日仍无安全接驳端点：`HotelInput`仅名称，`HotelStay`仅名称/城市/坐标，没有provider身份确认或接驳时刻契约。不能把默认住宿坐标作为已确认端点或编造时刻。此阻断未修复。
- 本轮定向验证：`cd backend && .venv/bin/python -m pytest tests/test_verified_transfer.py tests/test_boundary_identity.py tests/test_relative_boundary_contract.py -q`：26 passed。
- 临时截图 `/tmp/cq-b-browser.png` 为最终机场确认刷新页面，不纳入仓库。浏览器定位脚本曾因accessible name不匹配超时，修正定位后完成上述观测，不计为应用故障。
- 没有业务代码变更；本记录不替代剩余端点契约实现与完整真实验收。
