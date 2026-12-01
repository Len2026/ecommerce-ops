# 电商运营助手 · 二期里程碑清单（M8–M12）

> 规则与一期相同：一次只做一个里程碑，做完实际起服务自测、push、等验收放行再开下一个。提交信息以里程碑号开头。二期总纲见 SPEC-PHASE2.md。

## M8 真文本模型接入（千问）

- [ ] **先拆包**：`ai_service.py` 拆为 `app/ai/` 包（`llm_client.py` / `prompts.py` / `mock_generators.py` / `real_generators.py` / `__init__.py` 转发），五个生成函数签名不变、API 层零改动，Mock 逻辑原样搬家不改写，拆完删原文件
- [ ] `llm_client` 封装：OpenAI 兼容协议调 DashScope，配置读 sys_configs.llm，key 读环境变量 `DASHSCOPE_API_KEY`
- [ ] `prompts` 模块：诊断 / 创意 / 投放 / 复盘四份模板，注入商品/竞品/诊断/素材/经营数据，写明目标 JSON 结构
- [ ] 五个生成函数按 `AI_MODE=mock|real` 分发，函数签名与出参结构与一期一致
- [ ] real 输出先 JSON 解析 + 一期 Pydantic 结构校验，失败带错误信息回喂重试（次数读配置），耗尽返回 502 且不落库
- [ ] 投放素材组合：模型只能从服务端给的已通过未归档素材清单里选，落库前服务端再过滤一次

**验收**：`AI_MODE=mock` 时一期行为全回归；本机配好 key 切 real 后，用自拟冷门商品（如「手摇磨豆机」+ 自拟竞品）生成诊断与创意，内容随输入变化且结构合格；故意配错 key 生成时得到明确错误且库里无半成品记录。
**说明**：real 的真调自测在用户本机完成（key 不进聊天、不进仓库），验收方另验 mock 回归、错 key 错误路径与校验/重试代码。

**本步 Prompt**
```
先只出计划不要写代码：读 SPEC.md、SPEC-PHASE2.md 与 TASKS-PHASE2.md 的 M8，
给我 ai_service 拆包方案（app/ai/ 各文件职责与对外签名如何保持不变）、
llm_client / prompts / mock 与 real 分发的改造清单、四个场景的 prompt 结构设计、
校验与重试流程、需要新增的环境变量与依赖，指出与一期代码的冲突点，等我确认后再开工。
```

## M9 真生图接入（万相）

- [ ] `asset_tasks` 加 `provider_task_id` 字段；执行器按 `ASSET_MODE=mock|real` 分发，real 只处理 image 任务，video_script 仍走 Mock
- [ ] real 流程：提交万相任务 → 轮询状态映射六态 → 成功下载图片到 `backend/data/assets_files/` + 静态路由 → Asset.url 指向本地文件
- [ ] 超时/失败沿用现有机制：超阈值判 timeout、服务商错误落 task.error、可重试；重启恢复规则在注释里写明
- [ ] 配置页 image 配置（base_url/model/timeout/retry）真实生效

**验收**：mock 模式 M4 状态机四条路全回归；real 模式发起一个生图任务，走完 pending→running→succeeded，素材库里能打开真实图片（非 SVG 占位）；故意配错 key 时任务落 failed 且 error 可读。

**本步 Prompt**
```
M8 已验收通过。只实现 M9（见 TASKS-PHASE2.md）：task_runner 按 ASSET_MODE 分发，
real 分支接通义万相异步生图：提交、provider_task_id 落库、轮询映射现有六态、
成功后下载图片到 backend/data/assets_files 并提供静态访问，Asset.url 指向本地文件；
video_script 任务在 real 模式下仍走 Mock。超时、失败、重试、重启恢复沿用一期机制。
不要动文本生成与鉴权。完成后实际起服务自测再交付，提交信息写 M9: 开头。
```

## M10 登录与角色权限

- [ ] `users` 表 + 种子账号 operator/admin（密码加盐哈希），`POST /api/auth/login` 发 JWT（密钥读 `JWT_SECRET`）
- [ ] 后端鉴权依赖：除 health/login 外业务接口都要登录；decision、settings 保存仅 admin
- [ ] decision 的 reviewer 改为服务端从当前用户写入，请求体不再接受 reviewer
- [ ] 前端：登录页、token 存储与请求拦截、401 跳登录、顶栏显示当前用户 + 退出；删除假 RoleSwitch/useRole

**验收**：无 token 调业务接口 401；错密码 401；operator 登录后审批被 403、admin 审批通过且记录里的 reviewer 是登录用户；operator 能正常走其余业务；退出后 token 失效（前端清除即可，后端无状态）。

**本步 Prompt**
```
M9 已验收通过。只实现 M10（见 TASKS-PHASE2.md）：新增 users 表与种子账号（密码加盐哈希）、
JWT 登录接口与后端鉴权依赖；除 health/login 外业务接口都要登录，
投放审批与系统配置保存仅 admin；decision 的 reviewer 改为服务端从当前登录用户写入；
前端加登录页与请求拦截，删除一期的假角色切换。不要动 AI 生成逻辑。
完成后实际起服务自测再交付，提交信息写 M10: 开头。
```

## M11 xlsx 导入

- [ ] 导入解析层加 xlsx 分发：openpyxl 读第一个工作表，按 CSV 模板同一组中文表头转行数据
- [ ] 预览/校验/错误行明细/commit 全部复用现有管线，行号与表格实际行号一致
- [ ] 前端文件选择接受 .csv,.xlsx

**验收**：把 M7 验收用过的商品 CSV 另存为 xlsx（含 1 行错误）上传，预览错误行与行号同 CSV 版一致，commit 后 created/skipped 数字一致；CSV 路径回归正常。

**本步 Prompt**
```
M10 已验收通过。只实现 M11（见 TASKS-PHASE2.md）：导入支持 .xlsx，
openpyxl 解析后复用现有逐行校验与预览/commit 管线，不另写校验逻辑；
前端文件选择接受 .csv,.xlsx。不要动其他模块。
完成后实际起服务自测再交付，提交信息写 M11: 开头。
```

## M12 收尾补齐（库存流水 + 规格映射 + 场景 2）

- [ ] `stock_movements` 表：SKU 创建/改库存/导入时同事务写流水（delta、前后库存、reason、operator），按 SKU 查流水接口 + 前端展开查看
- [ ] `sku_platform_mappings` 表与增删接口：SKU 编辑区维护平台规格映射，商品详情带回
- [ ] README 增加场景 2（无线充爆款防守）演示脚本并实际走通

**验收**：改一次 SKU 库存，流水里出现一条前后数对得上的记录；给 seed SKU 加淘宝/京东两条映射能读回；按 README 场景 2 脚本完整走一遍无断点。

**本步 Prompt**
```
M11 已验收通过。只实现 M12（见 TASKS-PHASE2.md）：库存流水表与查询、
SKU 平台规格映射、README 场景 2 演示脚本并走通。不要动 AI 与鉴权。
完成后实际起服务自测再交付，提交信息写 M12: 开头。
```
