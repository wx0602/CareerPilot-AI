# A 工作区：前端与数字人展示

本目录由 A 负责。A 完成了 CareerPilot AI 的前端产品设计与 Vue 3 页面实现，并将后端、知识库和 AI 能力整合成用户可以直接操作的完整求职训练流程。

## 个人核心贡献

- **搭建完整前端应用**：负责 Vue 3、Vue Router 和 Vite 工程，实现登录、场景选择、学习计划、企业笔试、材料上传、文本面试、群面/压力面试、数字人面试、报告、收藏题库、岗位推荐和个人中心等页面。
- **打通核心业务闭环**：把身份认证、训练会话、材料上传、组卷答题、AI 面试、报告生成、题目收藏和岗位推荐串成可连续操作的产品流程，而不只是静态页面展示。
- **完成前后端接口接入**：封装统一 API Client，处理令牌、用户信息和训练会话的本地状态，接入认证、材料、笔试、面试、模拟面试、报告、收藏及岗位推荐接口。
- **实现数字人交互体验**：完成面试官形象、题目朗读、浏览器语音输入、摄像头预览、麦克风与朗读控制，并加入本地非语言表现分析和容错降级，保证分析不可用时面试仍可继续。
- **统一产品界面与交互**：实现应用外壳、品牌标识、页面标题、图标等复用组件，统一响应式布局、视觉样式、加载状态、错误提示和空状态。
- **支持测试与交付**：为非语言分析和评分逻辑补充前端测试，并完成 Vercel 构建部署配置。

## 主要页面

- 登录 / 游客模式：`src/pages/LoginPage.vue`
- 场景选择：`src/pages/DashboardPage.vue`
- 学习计划与企业笔试：`src/pages/StudyPlanPage.vue`、`src/pages/CompanyExamPage.vue`
- 材料上传与文本面试：`src/pages/UploadPage.vue`、`src/pages/TextInterviewPage.vue`
- 群面 / 压力面试：`src/pages/SimulationInterviewPage.vue`
- 数字人面试：`src/pages/AvatarPage.vue`
- 综合报告与收藏题库：`src/pages/ReportPage.vue`、`src/pages/FavoritesPage.vue`
- 岗位推荐与个人中心：`src/pages/JobRecommendationsPage.vue`、`src/pages/SettingsPage.vue`

## 对接约定

- 接口字段先看 `../docs/API_CONTRACT.md`
- 报告结构先看 `../docs/REPORT_SCHEMA.md`
- 假数据建议统一放在 `../shared/mock-data/`

## 本地运行

从仓库根目录运行：

```bash
npm install
npm run dev
```
