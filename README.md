# Twice_Learning

面向高中家教老师的 AI 辅助学习系统。

## 智能出题

启动 FastAPI 后，在 /docs 中调用 `POST /api/generate-questions`。
输入 subject、topic、difficulty（简单、中等、困难）和 count（1–5，默认 3）。
成功结果保存在本地 `data/generated_questions/`，该目录不会提交到 Git。

**AI 生成内容需老师复核**，请检查题目条件、答案和解析后再用于教学。

## 讲义知识库

安装依赖并启动服务

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

默认使用本地中文向量模型 BAAI/bge-small-zh-v1.5，首次使用需要联网下载。
模型缓存、上传资料和 FAISS 索引保存在 `data/knowledge/`，由 Git 忽略。
如果下载困难，可以在当前 PowerShell 中设置轻量演示模式

```powershell
$env:EMBEDDING_PROVIDER = "hash"
```

此模式使用字符特征，语义检索能力有限。也可设置
`EMBEDDING_PROVIDER=openai` 和 `EMBEDDING_MODEL`，使用兼容服务商支持的嵌入模型。
切换向量模型后请使用新的索引目录，或重新索引全部资料。

在同一个终端中导入示例资料

```powershell
.\.venv\Scripts\python.exe seed_knowledge.py
```

然后打开 http://127.0.0.1:8000/docs 。通过 `POST /api/ask-knowledge`
发送 `{"question":"如何通过导数判断函数单调性？"}`，返回回答和引用片段。
资料不足时返回“根据现有资料无法确定”。

正式资料可以在 Swagger 的 `POST /api/documents/upload` 上传 PDF、UTF-8 编码的
TXT 或 Markdown 文件。PDF 上限 20 MB，文本文件上限 2 MB。同名文件会替换原索引。
PDF 按页提取文字，问答引用中的 `page` 为从 1 开始的页码。
扫描版 PDF 需先进行 OCR，暂不支持需要密码的 PDF。
也可以将允许共享的资料放进 `knowledge_samples/`，再运行导入命令。
需要提交到 Git 时，使用 `git add knowledge_samples/文件名.md`，
然后执行 `git commit -m "添加讲义资料"`。上传后的索引和原文副本不会自动提交。
