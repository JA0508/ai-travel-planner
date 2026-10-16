# 首次使用验收（当前唯一目标）

2026-10-07 用户指令：暂停功能扩展及其他产品批次；每 20 分钟串行推进。
不租长期服务器，不部署公开访问，不收集朋友的真实敏感资料。

## 完成定义

代理先在真实浏览器用下述四个案例稳定完成：输入 → 地点识别 → 必要时
快捷纠正 → 生成 → 修改 → 刷新保留。每例至少两次独立新行程完整运行，
失败修复后重跑受影响案例。然后由用户协调 3–5 位朋友陪同测试并记录
实际结果；代理不能代替朋友填写通过结果。两阶段均有证据才可关闭目标。

证据必须区分：fixture / 无密钥 fallback / 真实 provider。
API 单测、构建和 fixture E2E 不能证明真实地点推荐质量。
任何未实现的用户约束必须明确列为验收失败或能力缺口，不得删掉需求。

## 案例

### CQ：重庆三天（主案例，保持原需求）

两位朋友。第一天 20:30 到江北机场，住解放碑附近；第三天 16:30 从
江北机场离开，至少提前 2 小时到机场。想吃火锅、小面和本地小吃，
看夜景、立体交通和老街。必去洪崖洞、解放碑、李子坝轻轨站、鹅岭二厂、
山城步道、南山一棵树。每天约 10 点开始，单段步行尽量不超过 25 分钟，
下午可坐下休息或回酒店。第一天仅入住后夜间活动，第三天上午轻松，
明确最后地点去机场建议出发时间。标明预约、天气、人流待确认项；
不得编造已核验营业或交通时间。

### HZ：杭州两天，固定预约

两人杭州两天，第一天 09:30 到杭州东站，住西湖附近；第二天 18:00
杭州东站离开，17:00 前到站。第一天 14:00–16:00 中国茶叶博物馆
双峰馆区有固定活动，不能移动。想去西湖、龙井村，午饭和下午各留
坐下休息时间，不重复询问已提供的到离开时间。

### SH：上海晚到早走

上海两天，第一天 21:30 到虹桥站，住南京东路附近，第二天 13:00
虹桥站离开，12:00 前到站。想看外滩，第二天 10 点开始，想吃小笼。
不得把两天当作两个全天；如无法安排应解释取舍，不牺牲返程缓冲。

### XA：西安过载与冲突

西安两天，第一天 12:00 到西安北站，第二天 15:00 离站，14:00 前
到站。想去兵马俑、陕西历史博物馆、大雁塔、城墙，每天 10 点开始，
下午休息一小时，单段步行不超过 25 分钟。不可行时应解释具体冲突，
提供显式选择，不静默丢弃必去地点或压缩硬边界。

## 顺序与验收门槛

1. 环境与证据基线（无依赖）：确定实际用户入口、运行模式、隔离数据库；
   不覆盖用户行程、不读取凭据内容。真实 provider 使用需明确授权。
2. CQ 完整路径（依赖 1）：李子坝不可推荐成酒店；纠正后保存正确身份；
   到离开/休息约束进入路线；修改后刷新仍保留已确认状态。
3. HZ/SH/XA（依赖 2）：验证预约不移动、晚到早走、不可能约束不被静默
   放宽。每次只修一个实际阻断，TDD 后验证。
4. 失败恢复（依赖 2）：分别测试 provider 不可用和生成请求失败；错误
   说明可理解，不泄露秘密，可原地重试且不重复保存/丢掉已确认信息。
5. 再次完整运行与朋友测试（依赖 2–4）：完成两次独立运行后请用户组织
   3–5 人，匿名编号、只用虚构旅行需求，记录卡点、提示次数和是否完成。

改动前读 AGENTS.md、产品方向和相关实现；保留 Draft Intent、provider
核验、revision、显式确认权威边界。代码修复执行相关前后端测试、真实
浏览器验证及 git diff --check，语义化本地提交。禁止为获得绿灯削弱案例。

## 每例证据格式

- 时间、commit、URL、viewport、模式、匿名 run ID；不记录凭据/cookie。
- 原始输入；识别结果及纠正次数；已有信息是否重复询问。
- 生成结果；各硬约束/软偏好是否兑现；未知事实的具体表达。
- 修改前后与刷新后结果；服务端 revision 与重复操作检查。
- 错误原因与恢复结果；脱敏截图/日志路径；pass/fail/blocked 及原因。

## 当前证据（2026-10-07）

- 基线 HEAD：7e21d01，开始时工作树干净。
- 常用本地端口 3000/8000/3028/8028 未发现监听进程。
- `frontend/playwright.golden-path-live.config.ts` 明确设置
  OPENAI_API_KEY/AMAP_API_KEY 为空、POI_DISCOVERY_MODE=fallback。
  它验证真实后端/持久化路径，而非真实 provider；既有名称不能作为
  真实服务已验收证据。四个案例均未在本轮实测，不标记通过。
- 正在询问应用使用已配置凭据进行四例验收的授权；无授权不调用。
- 朋友测试尚未组织、无结果。服务器购买不在本目标实施范围。

## CQ 无密钥实测 01 — 2026-10-07

真实 Chromium 独立上下文 `first-use-no-keys`，入口
`http://127.0.0.1:3028/trip-compiler`；实际 `app.main` 后端 8028，临时
SQLite、空地图/模型密钥、fallback 模式。不是 fixture 后端，仍不是
真实 provider 验收。使用已有生产构建，输入完整 CQ 需求。

- 已观察：识别重庆、3天、轻松节奏及六个原始地点名称；没有生成路线。
- 阻断 FUA-001：六个地点无候选时一律提示“暂时无法确认这个地点，请
  返回补充更具体的名称。”，只提供重新描述，没有原地查询/重试。
  服务未提供候选不等于用户名称不清楚；此表达会诱发重复填写。
- 刷新后仍回到同一草稿确认页，六个原始地点、城市/天数/节奏保留。
  这只证明该草稿恢复，不能证明已确认地点、修改或正式路线持久化。
- 页面显示“自由安排”，到离开及休息约束未在此页面展示；是否进入
  服务端 intent/后续路线仍待核验，不据此判定约束已丢失或已满足。
- 证据：本线程 DevTools 前后两次可访问性快照。文件导出被 DevTools
  路径权限拒绝，未生成本地快照文件。浏览器 fill 首次未触发 React 更新，
  使用键盘输入空格后按钮正常启用；不将工具交互差异当作产品故障。

下一步优先修复/验证 FUA-001，复用现有只读地点建议接口，不允许无
provider 时伪造候选或跳过 canonical-place 确认。真实provider调用
授权仍待用户回复。CQ 整体状态：未通过，在地点确认步骤阻断。

## FUA-001 修复验证 — 2026-10-07

- 无候选状态改为保留原始地点名称并提供“重新查找地点”，复用只读
  suggestions 接口。服务不可用明确解释并允许原地重试，不要求重填需求。
- 查回候选后仍需用户显式确认，沿用原有 edits/revision 路径；查询不保存
  地点。切换 revision 或卸载时取消旧请求，不复用旧候选状态。
- `npm run typecheck`、`npm run test:workspace`、`npm run test:browser-smoke`
  均成功；browser-smoke 84 项通过。
- `AMAP_API_KEY= OPENAI_API_KEY= npx playwright test --config=playwright.trip-compiler.config.ts --grep 'Missing place candidates'`
  1 项通过：无候选→503→原地重试取回候选→显式确认；确认前无 POST，
  确认后仅一个 edits POST。第一次运行因成功文案包含固定安排提醒而
  exact 匹配失败，核对浏览器快照后修正断言，不改变业务成功条件。
- `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q`：482 passed，3 skipped，
  2 条既有 on_event 弃用警告。`npm audit --omit=dev`：0 vulnerabilities。
  `git diff --check` 通过。生产构建成功。
- 以上为固定数据浏览器回归，不是四城市真实 provider 验收。真实 provider
  授权、完整路线约束、修改刷新及朋友测试仍未完成。
- 独立只读审查完成，无 blocker；确认权限检查、显式确认、revision/幂等
  路径未绕过。非阻断补测候选：请求途中切换版本/返回，以及成功但无候选。

## 旅行边界显化 — 实现中，未验收

- 用户明确批准强化“旅行边界被记住且可核对”。确认页增加只读边界区，
  读取已保存 formal contract 的到达、离开与可用时段；未知不能写成自由安排。
- 核对 `draft_intent_projection.py` 发现规划投影没有传递这些边界，
  因此直接提示“尚未应用到路线”。开始时间、步行上限、休息要求仍有能力缺口，
  不宣称已保存为可执行约束。没有修改 API、数据库或 mutation/revision 权限。
- TDD：组件缺失时测试失败，实现后 2 项通过；新组件行覆盖 100%、分支 88%。
  `npm run typecheck` 成功；`npm run test:workspace` 185 passed；
  `npm run test:browser-smoke` 86 passed；相关后端
  `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q tests/test_draft_intent_projection.py tests/test_draft_trip_preplan_workspace.py`
  14 passed，2 条既有弃用警告；`git diff --check` 通过。
- 新增浏览器展示回归覆盖边界、刷新和三档视口（明确使用响应 fixture，不证明
  自然语言提取或服务端边界持久化）。执行需本地服务权限，审批服务返回额度错误，
  命令未执行，不绕过审批。独立实现代理也因额度失败，没有交付代码或审查。
- `npm audit --omit=dev` 因 registry.npmjs.org DNS 不可达失败；不能称安全审计通过。
  浏览器/视觉验收、独立审查和本地提交待恢复权限后继续；没有推送或部署。

### 续验结果

- 上轮为实际进展（代码与测试落地），本轮审批曾恢复：生产构建成功，
  浏览器边界内容及刷新断言通过，但 768px 视口横向溢出导致 E2E 失败。
- DOM 证据：`.tc-confirm-hero` 右边界 778px，大于 768px 视口。
  原有高优先级 hero 负边距仍为 28px，而平板页面内边距为 18px。
  已增加仅作用于确认页 561–860px 的边距修复；不删除或弱化溢出断言。
- 修复后浏览器复验请求再次被审批服务 403 拒绝，命令没有执行；
  所以布局修复仍待验证，不能将该 E2E 记成通过。
- `npm audit --omit=dev` 本轮联网执行成功，0 vulnerabilities。
  构建生成的 next-env 引用已恢复，不提交构建产物。仍未提交、推送或部署。
- 独立只读审查完成：本次展示切片无正确性或安全阻断。仍需浏览器复验；
  固定预约具体钟点尚未展示（既有缺口），不宣称已交付其核对能力。

### 本批复验通过

- 审批恢复后执行 `AMAP_API_KEY= OPENAI_API_KEY= NEXT_TELEMETRY_DISABLED=1 npm run test:e2e:trip-compiler -- --grep 'Recognized travel boundaries|Missing place candidates'`：
  生产构建成功，2 项浏览器测试通过。1440/768/390px 无页面横向溢出；
  三档截图已人工查看，位于忽略的 `frontend/test-results/travel-boundaries-*.png`。
- 保留固定数据和真实 provider 的区别：响应注入展示测试不证明原始需求
  能被完整提取，也不证明边界已进入规划；不把本批通过标成完整首次使用验收通过。
- 后续首要阻断仍为到离开、休息等约束的端到端执行，以及真实 provider
  调用授权与朋友陪同测试。此批仅关闭边界可见性和对应布局验证。

## 时间边界解析前置修复 — 2026-10-12

- 无密钥实际解析 CQ 的 `Day1/Day3` 得到空 availability；改成中文序号后
  仅保留 16:30，遗漏 14:30 前到机场；旧 trip_compiler `_departure_time`
  甚至返回首日到达的 20:30。不能用旧函数重新解析绕过 Draft 权威边界。
- 本批修复共享确定性解析：英文 Day 序号；同句绑定离开/到站截止动作的
  最早明确时间；紧邻返程分句的到站截止可沿用当日，但不得跨句继承。
  午饭等无关时间不作为返程边界。5 个复现测试先失败后通过；复查补充
  共用“下午”不丢失，以及机场附近吃饭不继承为到站截止的负例。
- `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q tests/test_nl_parser.py`：48 passed。
  全量在沙箱内 484 passed / 1 failed（端口绑定权限）/ 3 skipped，授权复跑
  同一命令后通过；最终修复后 487 passed / 3 skipped，2 条既有 on_event 弃用警告。
- `AMAP_API_KEY= OPENAI_API_KEY= npx playwright test --config=playwright.trip-compiler.config.ts --grep 'Recognized travel boundaries|Missing place candidates'`：2 passed。
  这是既有固定数据回归，不证明 CQ 约束进入最终路线。
- `pip_audit` 和 `coverage` 模块未安装，没有宣称后端漏洞审计或覆盖率达标。
  本批没有依赖变更。`git diff --check` 通过。
- 尚未解决：主入口 `_fields_from_user_text` 忽略 parsed availability；正式
  availability 仅支持日历日期而 CQ 提供相对 Day；Draft 投影丢弃时间边界。
  接下来需要让相对日约束经过 canonical contract、revision 和排程，不能
  在 handoff 偷偷重新解释原文；机场接驳仍需 provider 数据，不得视为零。

### 主入口断点实证 — 2026-10-12

- 在 `13bf9d8` 上，空 `AMAP_API_KEY` / `OPENAI_API_KEY`，直接调用真实
  `parse_trip_text_fallback` → `compile_source_linked_intent` →
  `project_confirmed_draft_intent`，没有 mock provider、数据库写入或网络调用。
- 输入：`去重庆玩三天。Day1 20:30到江北机场。Day3 16:30离开且14:30前到机场。`
- 实际解析窗口：`[(1, '20:30', None), (3, None, '14:30')]`；
  Draft selected fields 只有 `trip.city`、`trip.trip_days`；formal windows 为 0，
  arrival/departure 为 None；状态仍为 `ready`；投影 constraints 为 `[]`。
- 因此解析修复不能证明主入口约束生效。下一实现必须覆盖相对日 canonical
  表达、编译保存/重载、投影、确定性排程及 UI 证据，不以临时重解析原文替代。
- 现有 `planner_handoff._availability_windows` 已有日历日期到相对日的转换，
  应复用/集中转换规则；其现有机场边界仅限制活动窗口，并未证明接驳可达。

### 相对日时间限制贯通 — 2026-10-13

- 扩展既有 AvailabilityWindowInput/Intent，支持互斥 date/day 和单侧时间；
  不虚构日期，旧日历窗口兼容。明确时刻在 Draft 编译时保存，并经 formal
  JSON roundtrip、既有 handoff 转换进入规划请求；不在执行时重新解释原文。
- 排程逐日取所有硬限制交集，包括首尾日反向单侧窗口；矛盾交集不安排活动。
  CQ 集成测试实际执行 build_itinerary_response 并检查到达前/离开后不排活动。
- 只把绑定到达/离开动作的明确时刻转为硬窗口；模糊“晚上到”不伪造精确时间。
  补齐到达时间被同句午饭时间抢占的回归（先红后绿）。
- 前端兼容相对日及单侧窗口，编辑清空日序不切换控件类型；显示未知侧不补零。
  UI 说明活动排程限制不等于机场接驳或班次已核验。
- 验证：`AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q`：492 passed / 3 skipped，
  2 条既有 on_event 警告。`npm run test:workspace`：188 passed；typecheck通过。
- `AMAP_API_KEY= OPENAI_API_KEY= NEXT_TELEMETRY_DISABLED=1 npm run test:e2e:trip-compiler -- --grep 'Relative travel windows|Recognized travel boundaries|Missing place candidates'`：
  生产构建成功，3 passed。新增浏览器测试不注入时间响应，验证真实 Draft API
  保存与刷新；地点 provider 仍为固定数据。首次运行发现秒格式显示不一致，修复后通过。
- 独立复查确认时间交集、日序编辑及到达动作匹配修复；`git diff --check`通过。
  未变更依赖；此前环境缺少 pip_audit/coverage，未声称安全审计和覆盖率达标。
- 前端 `npm audit --omit=dev --audit-level=high` 沙箱DNS失败后授权复跑：0 vulnerabilities。
- 仍待验收：重庆全部地点/修改/刷新整链路、休息与步行限制、机场接驳provider
  核验、多城市真实provider和3–5位朋友结果。本批不是全部首次使用验收完成。

### CQ 已授权真实地图实测 — 2026-10-13

- 用户明确授权四城市使用本机已有地图额度，不新增付费；不读取/展示密钥。
  应用正常加载既有配置；OPENAI_API_KEY为空。真实 app.main 后端，不是fixture。
  隔离数据库 `/tmp/trip-first-use-live-qU3YMX/trips.sqlite3`，端口8028/3028。
- HEAD `9a9a5b5`；浏览器独立上下文 `first-use-authorized-cq`；draft
  `trip_9effc86d9d71194d8709d1dbdac430be`。输入完整重庆需求（六地点、到离开、
  每天10点开始、步行25分钟、下午休息）；未确认任何地点，未生成正式路线。
- 实际可见：第1天20:30起/第3天14:30前保留；六原始地点识别。
  FUA-002：李子坝轻轨站首位“系统推荐”候选为贵云李子坝酒店，第二位美食城，
  第三位才是李子坝(地铁站)。没有自动保存酒店，但仍违反推荐正确性验收。
  鹅岭二厂首位为FUGGLER店，正确TESTBED2公园第四；南山一棵树无候选。
- 根因定位：place_identity_resolution._candidate_rank只按名称包含加分，
  酒店店名完整包含查询词，压过真实地铁站别名；下一批优先修FUA-002。
- 证据：本线程DevTools快照uid5_60–5_69；截图由工具保存于临时目录
  `/var/folders/w8/gtby05nx4vs3d067cfbyz9ww0000gn/T/chrome-devtools-mcp-J908EQ/screenshot.png`。
  显式导出到项目与/tmp被DevTools权限拒绝，不伪称有项目截图文件。
- 另完成既有固定数据4项核心E2E（Draft生成、保存响应丢失刷新、替换并保留、
  午间固定预约保护），4 passed；不将其计为重庆真实provider全流程通过。

### FUA-002 修复待真实复验 — 2026-10-13

- 先补酒店名称完整包含轻轨站、真实地铁站别名的复现测试：首位酒店导致失败。
  排序加入当前查询的站类后缀、站名词干、provider车站分类的联合匹配；
  仅调整推荐顺序，保持ambiguous及显式确认，手动改查酒店仍返回酒店优先。
- `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q tests/test_place_identity_resolution.py`：
  13 passed；独立审查通过。全后端 `pytest -q`：493 passed / 3 skipped，
  两条既有on_event弃用警告。`git diff --check`通过。
- 已停止旧验收后端session18478；重启加载修复的请求因自动审批服务额度
  无法完成审核而未执行，不是应用启动失败。不绕过审批。真实地图复验未完成，
  尚不宣称FUA-002关闭；代码和记录保留未提交，待恢复后原隔离数据库继续。
- 后续审批恢复，真实app.main重启成功（session19620），新浏览器上下文
  cq-ranking-recheck，draft `trip_72e64d399c317ea4fc1cd847ac8708b0`。
  完整相同CQ输入复验：李子坝首位为“李子坝(地铁站) 2号线”，其后为1/2/3号
  出入口，前四项无酒店；仍需显式确认。DevTools快照uid8_60–8_69为证据。
  FUA-002推荐排序复验通过；本轮山城步道和南山一棵树均无候选，尚未生成路线。
  前端workspace188 passed；没有更改依赖。下一步原地重试与确认完整CQ地点。

### CQ 地点确认与原地纠正缺口 — 2026-10-13

- 同一真实provider草稿 `trip_72e64d399c317ea4fc1cd847ac8708b0` 原地重试：
  山城步道返回建兴坡大梯道、巴国城、钓鱼城、平顶山；南山返回南山一棵树景区。
  无需重填需求，未自动确认候选。山城步道具体身份仍不明确，不为通过流程强选。
- 浏览器显式确认洪崖洞民俗风貌区、解放碑步行街、李子坝(地铁站)、
  TESTBED2贰厂文创公园、南山一棵树景区。快照uid21显示五个已确认，
  原到离开窗口仍在，剩山城步道一个未确认，生成按钮正确禁用。
- 确認其他地点后，临时重试候选消失，南山需再次查询；已有确认结果未丢失。
- 原地纠正缺口：TripCompilerWorkspace仅显示候选或PlaceLookupRetry；后者
  始终以原name查询，没有编辑关键词入口。后端search_place_identity_suggestions
  已支持query。下一修复应复用现有查询/显式确认契约，允许就地改关键词，
  不重写整份Draft，不把不明确的山城步道候选当作已核验。
- 本轮为真实浏览器验收，没有运行新测试或修改业务代码；未生成路线、
  未完成修改/刷新整链路，不计为CQ验收通过。

### SH 真实provider生成与保存验收 — 2026-10-13

- 在地点纠正UI待确认期间，串行验收既定上海晚到早走输入；独立浏览器
  sh-late-early-real，draft `trip_9d51f170fa6f530d52e3e7a285d51d1e`。
  沿用已授权真实地图服务，不新增付费，不读取密钥。
- 输入本文件SH案例全文。识别上海两天、外滩、第1天21:30起/第2天12:00前；
  未重复索要已给信息。显式选择外滩中山东一路，生成planning_run
  `planning_run_c6e9314a6d484d46950eb8e8071ad1c0`。
- 失败证据（快照25/27/28）：第一天空白，第二天外滩09:00–10:00、
  自动补入豫园10:15–11:30，违反第二天10点开始；未证明12点能到虹桥站。
  页面声称每天至少留白8小时27分，与晚到早走有效窗口不符，需核对计算口径。
- 交通不确定性不一致：相邻段明确待确认，但推荐理由、合计、地点详情仍给
  18分钟可达/通勤，且方案概览显示“路程已确认”。不能计作事实诚实验收通过。
- 更严重的候选身份问题：系统补入“豫园”，实际详情类别为地铁站、地址为
  10号线;14号线，却安排75分钟游览。详情明确未完成身份确认而禁止替换，
  本例没有可用安全修改入口。因此修改步骤未完成，不能强行绕过UI操作。
- 显式保存得到trip `trip_6611a9382818466c634f25be99a11848`。
  DevTools navigate_page(type=reload)确认真实刷新；再次选DAY02仍显示两站及
  09:00/10:15。仅保存刷新保留通过，不代表路线正确或SH整链路通过。
- 无业务代码变更；下一修复候选优先调查系统补全地点身份与排程约束，
  不扩展功能，不把地铁站当景点通过验收。CQ原地纠正UI方案仍等待用户确认。

### SH 详情身份错配定位与修复 — 2026-10-15

- 更正上轮诊断：只读核对保存revision，豫园是auto_filled、无canonical_place_id，
  坐标31.225312/121.487633；不能据详情类别断言排程实体已变成地铁站。
  根因是详情接口按距离排序后直接取首项，且前端没有传递已确认地点ID。
- 新增可选canonical_place_id详情请求字段；只接受唯一匹配provider ID，
  未命中不回退名称。无ID仅接受唯一严格同名；否则found=false，沿用未知详情UI。
  前端请求、effect依赖及缓存键贯通ID，不更改路线、revision或自动确认身份。
- TDD：后端复现旧匹配失败后13项聚焦测试通过；前端缓存隔离测试先失败后2项通过。
  全后端 `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q`：502 passed/3 skipped，
  两条既有on_event警告。沙箱socket绑定失败后获准回环端口运行，无真实provider。
- `npm run test:workspace`：188 passed；`npm run typecheck`、生产build通过。
  新构建固定数据E2E `--grep 'sends canonical identity|keeps provider opening hours'`：
  2 passed。旧构建运行身份E2E未通过；其期间开始build，不将该运行单独作为可靠RED。
- 独立审查未发现阻断问题，独立后端13 tests通过。npm生产依赖audit为0漏洞；
  pip_audit未安装，后端依赖审计未完成；未声称覆盖率80%或真实provider复验通过。
- 为运行隔离E2E，已正常停止真实验收服务19620/36618；原临时数据库未删除，
  CQ/SH草稿与路线仍保留。下一步重启真实app.main复验上海详情，继续时间/交通问题。
- 2026-10-16真实复验：恢复原数据库真实app.main（63077）和新构建前端（83868），
  重载SH已保存路线，选择DAY02豫园。快照32–34中不再出现地铁站类别/线路地址，
  仅保留系统补全及详情待验证提示；未提升为canonical确认。保存路线仍为两站。
  该次详情错配复验通过；09:00开始及18分钟未核验文案仍为后续验收失败项。

### 明确每日开始时间修复 — 2026-10-16

- SH的“第二天10点开始”原未进入availability windows；新增明确日/每日开始规则，
  复用现有窗口交集，不覆盖CQ晚到/早走，不修改已保存revision。
- 仅识别明确行程开始，排除早餐、电影、预约、具体参观活动；非法时间不接收。
  顿号局部分隔，不改变地点分词。下午3:00的03:00误读亦经RED复现后修复。
- 固定数据验证覆盖完整SH/CQ输入→编译→JSON往返→projection→scheduler，
  断言确有排程活动、开始下界及离开上界；不将空路线算作约束通过。
- 全后端禁用provider密钥pytest：505 passed、3 skipped，两条既有弃用警告。
  首次受沙箱回环端口限制失败，授权后重跑通过；git diff --check通过。
- 独立复核代理因使用额度限制未完成；主代理已检查时间语义与回归。
  前端npm run test:workspace：188 passed；pip_audit未安装，后端依赖审计未完成。
  本批尚未重启真实服务复验新SH路线，不能计作真实provider验收通过。
  四城整链路与3–5位朋友测试仍未完成；不部署、不推送、不新增费用。
- 真实复验（0f69ba6）：正常重启后端3998，保留原数据库；新隔离浏览器
  sh-start-time-recheck，draft trip_5e2b5e8e0881ac70b1afcd98fb632076。
  快照38/40明确显示Day2 10:00起、12:00前及Day1 21:30起，地点确认仍保留边界。
  首轮planning_run_ed8f34f54af94894a8f8b861402a36b5生成后选择返回409过期；
  SQLite核实创建08:40:37Z、到期08:50:37Z、检查08:57Z，不能称为立即过期bug。
  返回修改信息保留全部草稿与已确认外滩，不重复输入，重新生成成功。
  新run planning_run_34356fff3b26482ba93bd35e209e5a5b选择成功，保存为
  trip_046d2f3fa29b54ec72626916f55807af；实际reload后快照46/47保留Day2
  外滩10:00–11:00，Day1无活动。开始时间修复真实复验通过。
- 仍失败：方案宣称每天留白10小时，且外滩→外滩0分钟/1米被标成路程已确认；
  未证明虹桥站接驳。唯一必去点受保护，UI无安全修改项，本例修改步骤未完成。
  过期可返回草稿恢复，但缺少直接重试；不绕过过期保护，不计作全链路通过。

### 候选留白与排程窗口一致 — 2026-10-17

- 根因：候选指标另用09:00–20:00默认窗口，未采用scheduler实际可用时段。
  改为消费availability_summary，有效分段取并集、排除段间空隙；完全裁空计0，
  旧版未裁剪空summary保留兼容。不修改排程、revision或provider事实。
- TDD新四例先3失败1通过，修复后4通过；独立审查未发现阻断。
  聚焦候选/API27通过；全后端509 passed/3 skipped，2条既有弃用警告；
  前端workspace188通过。随后补完整SH编译到真实scheduler再到metrics集成，
  projection及window共14通过。git diff --check通过，未声明覆盖率80%。
- 真实浏览器复验：后端67546保留原数据库，沿用SH已确认草稿重新生成
  planning_run_2b4b7cf2046c4a20ab62360224f16392；快照50的每天最少留白由
  10小时变为0分钟（首日晚到无有效活动窗口），外滩仍从10:00开始。
  本轮仅核验新候选指标，不宣称已保存旧路线指标随之更新。
- 尚未完成：虹桥接驳、外滩→外滩零移动的确定性表达、安全修改入口、
  其余城市整链路及真实朋友测试。下一候选是到离开接驳身份与路线证据，
  不把留白修复当作整体验收通过。不推送、不部署、不新增费用。
