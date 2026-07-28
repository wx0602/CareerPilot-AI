# B 工作区：后端与数据库接口

本目录由 B 负责。B 完成了 CareerPilot AI 的 FastAPI 服务、数据持久化、权限安全、跨模块集成和服务端测试，为 A 的前端交互、C 的知识能力与 D 的 AI 能力提供统一、稳定的业务入口。

## 个人核心贡献

- **设计并实现后端 API**：覆盖注册登录、游客体验、个人资料、训练会话、材料上传、企业笔试、文本面试、群面/压力面试、报告、收藏题库和岗位推荐等业务模块。
- **建设数据库与迁移体系**：使用 SQLAlchemy 建模用户、令牌、会话、材料、试卷、作答、面试消息、报告、收藏和学习模块等数据，并通过 Alembic 管理数据库版本升级与回退。
- **保障认证和数据安全**：实现 Argon2 密码哈希、数据库令牌、Bearer 鉴权、游客会话限制、上传类型与大小校验，并确保试卷私有答案不会提前返回前端。
- **完成 C/D 能力集成**：通过 Provider 适配层接入知识库的题目检索与材料解析，以及 AI 模块的组卷、评分、追问、模拟面试和报告生成；同时提供真实/开发桩切换及结构化故障响应。
- **实现岗位推荐服务**：构建求职画像、岗位匹配评分与推荐理由，接入实时岗位来源，并在外部服务不可用时使用本地种子岗位兜底。
- **提升服务可靠性**：补充认证、配置、迁移、上传、笔试面试主流程、模拟面试、岗位推荐、Provider 异常和 Serverless 题库等自动化测试，并支持本地与 Vercel 部署。

## 当前能力

| 里程碑 | 状态 | 说明 |
| --- | --- | --- |
| 配置、数据库、迁移 | 已完成 | 4 个 Alembic 版本覆盖核心业务、收藏、学习模块和用户资料 |
| 注册、登录、游客、个人资料 | 已完成 | 数据库令牌、密码哈希、游客会话限制和资料维护 |
| 简历/JD/路演材料上传 | 已完成 | 已接入 C 的真实解析函数，并保留开发桩用于测试 |
| 笔试、批改、错题分析 | 已完成 | 已接入题库检索与 D 的评分能力，私有答案不会提前返回前端 |
| 文本、群面、压力面试与报告 | 已完成 | 已接入 D 的多智能体流程并持久化训练结果 |
| 收藏、学习模块与岗位推荐 | 已完成 | 支持学习模块组卷、收藏题库、求职画像和岗位匹配 |
| 自动化测试 | 已完成 | 覆盖主业务流程、异常路径、数据库迁移和 Serverless 场景 |
| A/C/D 联调 | 已完成 | Provider 层统一对接 C/D，OpenAPI 接口供 A 调用 |

## 本地运行

第一阶段使用本地 SQLite 和本地上传目录验收，不以 Vercel 持久化为目标。

PowerShell：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

`requirements-dev.txt` 会同时安装后端、`ai-core` 和 `knowledge` 的仓库既有依赖。没有配置大模型密钥时，将 `backend/.env` 中的 `PROVIDER_MODE` 改为 `stub` 即可先跑通笔试、数字人面试和报告流程。使用 `PROVIDER_MODE=real` 时，还必须创建 `ai-core/.env`：

```ini
LLM_API_KEY=你的密钥
LLM_BASE_URL=OpenAI兼容接口地址
LLM_MODEL=模型名称
```

AI 依赖或配置不可用时，后端会返回结构化的 `503 ai_provider_unavailable`，不会再产生未处理异常堆栈。

Linux/macOS：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

服务启动后访问：

- Swagger：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`
- 默认演示账号：`demo@careerpilot.local`
- 默认演示密码：`Demo123!`

演示账号仅用于本地开发，可通过 `.env` 修改。密码以 Argon2 哈希保存在数据库中。

## 测试与迁移

```powershell
python -m pytest -q --cov=app --cov-report=term
alembic current
alembic downgrade base
alembic upgrade head
```

## 接口概览

- 认证：登录、游客令牌、退出。
- 训练会话：创建 `job | technical | pitch` 模式会话。
- 材料：上传 `resume | jd`，支持 PDF、DOC、DOCX、TXT，最大 10MB。
- 笔试：生成、提交、自动批改、错题分析、结果读取。
- 面试：首题、回答评分、追问、下一题和幂等重试。
- 报告：根据数据库中的笔试与面试结果生成和读取报告。

详细请求和响应见 [`../docs/API_CONTRACT.md`](../docs/API_CONTRACT.md)，数据库结构见 [`../docs/DATABASE_SCHEMA.md`](../docs/DATABASE_SCHEMA.md)。

## C/D 集成边界

B 只维护 `app/services/providers.py` 中的适配协议：

- C：`parse_material(path, material_type) -> list[ContextChunk]`
- D：`generate_exam`、`grade_exam`、`generate_question`、`evaluate_answer`、`generate_report`

`.env` 默认使用 `PROVIDER_MODE=real`，笔试会从 `knowledge/question_bank/questions.sqlite3` 检索真实题目，并在所选难度题量不足时从同一学习模块的其他难度补足。`PROVIDER_MODE=stub` 仅用于后端自动化测试和接口联调，不应作为本地体验配置。

## 后续可继续优化

- 将本地上传目录迁移到对象存储，增强 Serverless 环境中的大文件持久化能力。
- 扩充生产题库并持续优化外部岗位数据源的稳定性。
- 增加更完整的性能、并发与端到端回归测试。
