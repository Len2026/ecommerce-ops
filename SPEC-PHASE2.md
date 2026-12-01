# 电商运营助手 · 二期 SPEC 补充

> 本文件是一期 SPEC.md 的补充，只写二期新增与变更。一期未改动的部分（数据模型、页面结构、状态机、红线）继续以 SPEC.md 为准；冲突时以本文件为准。
> 二期目标：把一期的 6 处占位/简化补成真实实现——真文本模型、真生图、真登录权限、xlsx 导入、库存流水、规格平台映射，并补场景 2 演示。

## 1. 供应商决定（2026-12-01 用户拍板）

- 统一使用**阿里云百炼 DashScope（通义全家桶）**：
  - 文本：千问系列，走 DashScope 的 OpenAI 兼容模式接口（base_url 默认 `https://dashscope.aliyuncs.com/compatible-mode/v1`），默认模型 `qwen-plus`（以百炼控制台实际可用为准，可在配置页改）
  - 生图：通义万相文生图（异步任务接口），默认模型以百炼控制台开通的万相模型为准（可在配置页改）
- API Key 只从环境变量 `DASHSCOPE_API_KEY` 读取，**不入库、不进配置页、不进代码仓库**；`.env` 必须在 `.gitignore` 内。
- 生视频二期仍走 Mock（真视频接口慢且贵，任务状态机已预留，接口形态不变），产出素材须能看出是占位（沿用现有 SVG 占位）。
- 生图按配置 model 前缀分发：`qwen-image` 走同步接口分支，`wanx` 走万相异步分支（2026-12-01 用户拍板，用其免费额度验收）。

## 2. 总原则

- **接口签名不变**：`ai_service` 四个生成函数（诊断 / 创意 / 投放 / 复盘）的入参、出参结构与一期完全一致，API 层与前端零改动（M10 鉴权除外）。
- **Mock 开关保留**：环境变量 `AI_MODE=mock|real`（默认 mock）控制文本生成；`ASSET_MODE=mock|real`（默认 mock）控制素材执行器。切回 mock 时一期全部行为不变。
- **配置生效**：一期配置页 `sys_configs` 里的 llm / image 配置（base_url、model、timeout、retry）在二期真正被读取使用；key 不在此处，只读环境变量。
- **结构校验不放松**：真实模型返回的文本必须解析为 JSON 并通过一期已有的 Pydantic 结构模型校验（诊断五块、ImagePlanContent / VideoScriptContent、投放四要素、复盘五段）才允许落库。
- **AI 层拆包（M8 内完成）**：一期 `ai_service.py` 单文件（659 行、5 个生成器）在二期拆为 `app/ai/` 包：`llm_client.py`（调用/重试/JSON 解析）、`prompts.py`（四份模板）、`mock_generators.py`（一期 Mock 原样搬入，逻辑不改）、`real_generators.py`（真调实现）、`__init__.py` 对外转发五个生成函数且签名不变，API 层 import 路径与调用方式零改动；拆完删除原 `ai_service.py`。

## 3. M8 真文本模型

- 新增 `llm_client` 封装：读 sys_configs 的 llm 配置 + 环境变量 key，用 OpenAI 兼容协议调用 chat completions，要求模型返回 JSON（prompt 里明确给出目标 JSON 结构说明）。
- 新增 `prompts` 模块：四个生成场景各一份 prompt 模板，把当前商品 / 竞品 / 最新诊断 / 已通过素材 / 经营数据注入模板；模板里写死结构约束，不许模型自由发挥字段名。
- 失败处理：HTTP 失败、JSON 解析失败、结构校验失败，统一按配置的 retry 次数重试（把校验错误信息回喂给模型纠正）；重试耗尽后接口返回明确错误（502），**不落库、不产生半成品记录**。
- 无 key 或 `AI_MODE` 未开 real 时：real 路径被调用应返回明确错误提示（如「未配置 DASHSCOPE_API_KEY」），不得静默回退到 Mock 冒充真实结果。
- 投放建议中的素材组合仍只能引用已审核通过且未归档的素材：素材清单由服务端查好后作为上下文给模型，模型只能从清单里选 asset_id，服务端落库前再次过滤校验。

## 4. M9 真生图

- `task_runner` 执行器按 `ASSET_MODE` 分发；real 分支只处理 `image` 类型任务，`video_script` 类型在 real 模式下仍走 Mock 执行器（行为与一期一致）。
- real 流程：提交万相异步任务 → 把服务商 task_id 存入任务记录（新增字段 `provider_task_id`）→ 轮询服务商状态并映射到现有六态（PENDING→pending、RUNNING→running、SUCCEEDED→succeeded、FAILED→failed）→ 成功后下载图片到 `backend/data/assets_files/`，新增静态文件路由供前端访问，`Asset.url` 指向本地文件地址。
- 超时沿用现有配置（queue.timeout_seconds / TASK 超时机制）：超过阈值未完成判 timeout，可重试；服务商返回的错误信息落 `task.error`。
- 重启恢复沿用一期规则：running 任务标失败可重试、pending 重新入队；real 任务额外可用 provider_task_id 继续轮询或直接标失败，二选一并在代码注释里写明。

## 5. M10 登录与角色权限

- 新增 `users` 表：`username`（唯一）、`password_hash`（加盐哈希，禁止明文）、`role`（`operator` / `admin`）、`display_name`、时间戳。
- 种子账号（首启自动创建，README 明示为演示账号）：`operator / operator123`（运营人员）、`admin / admin123`（运营主管）。
- JWT：`POST /api/auth/login` 返回 token（HS256，签名密钥读环境变量 `JWT_SECRET`，未配置时用开发默认值并在启动日志警告），有效期 24 小时；前端登录页 + token 存 localStorage + 请求拦截器带 `Authorization`，401 自动跳登录。
- 保护范围：除 `/api/health` 与 `/api/auth/login` 外，业务接口一律需要登录。
  - 仅 admin：投放建议审批（decision）、系统配置保存（settings PUT、平台授权保存）
  - operator 与 admin 均可：其余全部业务操作
- **审批人以服务端为准**：decision 接口不再接受前端传的 reviewer，reviewer 由后端从当前登录用户写入（display_name 或 username）；前端删除一期的假 RoleSwitch 与 useRole 角色切换，顶栏改为显示当前登录用户 + 退出登录。
- 密码相关红线：任何接口不返回 password_hash；登录失败统一返回 401 与模糊提示（不区分用户名不存在/密码错）。

## 6. M11 xlsx 导入

- 导入接口支持 `.xlsx`：用 openpyxl 读取第一个工作表，表头行与现有 CSV 模板一致（中文表头），转成与 CSV 相同的行数据后**复用现有逐行校验、预览、commit 管线**，不另写一套校验。
- preview / commit 按上传文件扩展名分发解析器；错误行明细格式与 CSV 完全一致（行号按表格实际行号，含表头偏移）。
- 前端导入页文件选择接受 `.csv,.xlsx`，其余交互不变；模板下载仍提供 CSV（xlsx 可直接另存使用同一表头）。

## 7. M12 收尾补齐

- **库存流水**：新增 `stock_movements` 表（`sku_id`、`delta`、`stock_before`、`stock_after`、`reason`（create / manual / import / adjust）、`operator`（登录用户名，未登录场景写 system）、时间戳）。SKU 创建、库存修改、导入改库存时在同一事务内写一条流水；新增按 SKU 查流水列表接口，前端在 SKU 行可展开查看。
- **规格平台映射**：新增 `sku_platform_mappings` 表（`sku_id`、`platform`、`platform_spec_name`，`(sku_id, platform)` 唯一）。SKU 编辑区可增删映射（如 淘宝→「颜色分类:雾霾蓝」、京东→「颜色:雾霾蓝」），商品详情接口带回映射。
- **场景 2 演示**：README 增加「场景 2：无线充爆款防守」演示脚本（建档 + 低价新竞品 → 诊断突出安全温控 → 主图对比方案 → 促销投放建议 → 大促数据回填 → 复盘给出备货与定价行动项），数据自拟，并实际走通一遍确认无断点。

## 8. 红线（延续一期）

- key / JWT 密钥只走环境变量；用户密码只存哈希；平台授权只存脱敏标识。
- 投放仍只做建议 + 人工审批，不接任何真实广告平台接口、不自动扣费。
- AI 生成内容仍必须可在线编辑；真实模型产出同样适用。
