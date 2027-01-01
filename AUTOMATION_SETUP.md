# 时局通自动简报发布设置

## 已配置
- GitHub Actions 每天 02:00 UTC（马来西亚 10:00）和 07:00 UTC（马来西亚 15:00）运行。
- 收集 BBC、Al Jazeera、CNA 与 Google News RSS 线索。
- 调用 OpenAI Responses API，并启用 web_search 交叉核实。
- 生成简体中文简报、事实/说法/分析分类、马来西亚影响、未来观察及来源链接。
- 更新 data/briefings.json 并部署 GitHub Pages。
- 若没有 OPENAI_API_KEY，脚本会安全跳过 AI 生成并保留现有网页内容。

## 必须完成的一次性设置
1. 在 OpenAI Platform 创建 API key：https://platform.openai.com/api-keys
2. 不要把 API key 发到聊天、写进代码或提交到 GitHub。
3. 打开本仓库 Settings → Secrets and variables → Actions。
4. 点击 New repository secret。
5. Name 填写 OPENAI_API_KEY，Secret 填入刚创建的 API key，然后保存。
6. 可选：在 Variables 标签新增 OPENAI_MODEL，值默认使用 gpt-6.3-astra；不设置也会使用默认模型。

## 费用与安全
- OpenAI API 用量与 ChatGPT 订阅分开计费，请先在 OpenAI Platform 检查 API billing 与 usage limits。
- API key 只存放在 GitHub Actions Secrets，不会放入网页前端或仓库源码。
- 新闻来源可能暂时不可用；模型必须提供 HTTPS 来源链接，若没有通过来源验证的简报，程序不会覆盖现有数据。

## 手动测试
GitHub 仓库 → Actions → Shijutong scheduled briefing and Pages deployment → Run workflow。
