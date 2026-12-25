# Twice_Learning

面向高中家教老师的 AI 辅助学习系统。

## 智能出题

启动 FastAPI 后，在 /docs 中调用 `POST /api/generate-questions`。
输入 subject、topic、difficulty（简单、中等、困难）和 count（1–5，默认 3）。
成功结果保存在本地 `data/generated_questions/`，该目录不会提交到 Git。

**AI 生成内容需老师复核**，请检查题目条件、答案和解析后再用于教学。
