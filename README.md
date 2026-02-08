# AI 资讯聚合推送系统

这是一个基于 GitHub Actions 的 AI 资讯聚合推送系统，每日北京时间早上 8 点自动抓取中英文 AI 渠道信息，提取热点并通过飞书机器人推送。

## 功能特性
- **多渠道聚合**：涵盖 Hugging Face, arXiv, OpenAI, 机器之心, 36氪等中英文优质源。
- **智能翻译**：集成百度翻译 API，将英文内容统一翻译为中文，确保术语准确、通顺。
- **自动推送**：通过 GitHub Actions 定时触发，飞书 Webhook 实时接收。
- **内容精炼**：严格遵循「主体 + 核心动作 + 核心结果/亮点」结构，每条资讯 100-300 字。

## 部署说明
1. **仓库配置**：将代码上传至 GitHub 仓库 `summer-4869/AI`。
2. **Secrets 设置**：在 GitHub 仓库的 `Settings > Secrets and variables > Actions` 中添加以下变量：
   - `BAIDU_APPID`: 20260202002551271
   - `BAIDU_SECRET`: ScfkS7_NqfZ8AeTQE8b1
   - `FEISHU_WEBHOOK`: https://open.feishu.cn/open-apis/bot/v2/hook/2420a4cd-8c88-435c-b986-459d7a492b11
3. **启用 Actions**：确保仓库的 Actions 功能已开启，系统将按 `.github/workflows/daily_push.yml` 中的配置运行。

## 渠道分布
- **英文 (60%)**: Hugging Face, arXiv, GitHub, Reddit, OpenAI 等。
- **中文 (40%)**: 机器之心, 36氪, V2EX 等。

## 注意事项
- 每日 8:00 推送，若无新增热点将推送“今日无新增热点”。
- 翻译服务使用百度 API，请确保额度充足。
