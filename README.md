# Twice_Learning

面向高中家教与学生的AI辅助系统，供家教老师讲题、出题和查询讲义使用，学生进行练习使用。

目前已实现的功能

- 题目讲解，返回分步解析、知识点、易错点和同类题思路。
- 根据学科、知识点和难度生成 1–5 道练习题，包含答案和解析。
- 知识库问答，上传讲义后检索相关片段，回答中返回资料来源。
- 支持 PDF、TXT、Markdown 讲义。PDF 引用包含页码。

前端页面还未实现，目前通过 FastAPI 的 Swagger 页面调用接口。

**AI 生成内容需复核**，使用前请检查题目、答案和讲解。

## 运行步骤

在项目目录的 PowerShell 中创建虚拟环境并安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

在项目目录创建 `.env`，填写自己的模型配置

```env
OPENAI_API_KEY=你的API密钥
OPENAI_BASE_URL=你的兼容接口地址
MODEL_NAME=你的模型名称
```

`.env` 已加入 Git 忽略列表，请勿上传密钥。

启动服务

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

运行成功后打开 http://127.0.0.1:8000/docs

## 接口使用

在 Swagger 中展开接口，点击 Try it out，填写参数后点击 Execute。

### 题目讲解

`POST /api/explain`

```json
{
  "subject": "数学",
  "question": "求 f(x)=x² 的单调区间",
  "grade": "高二",
  "weak_points": ["导数应用"]
}
```

### 智能出题

`POST /api/generate-questions`

```json
{
  "subject": "数学",
  "topic": "函数单调性",
  "difficulty": "中等",
  "count": 3
}
```

难度可选简单、中等、困难。生成结果保存在 `data/generated_questions/`。

### 知识库问答

先通过 `POST /api/documents/upload` 选择讲义文件上传。
PDF 上限 20 MB，TXT 和 Markdown 上限 2 MB，文本文件使用 UTF-8 编码。
扫描版 PDF 需要先做 OCR，暂不支持需要密码的 PDF。

也可以将讲义放到 `knowledge_samples/`，批量建立索引

```powershell
.\.venv\Scripts\python.exe seed_knowledge.py
```

默认使用本地 BGE 中文向量模型，首次建立索引需要联网下载。
如果暂时无法下载，可以在当前终端使用字符向量演示模式

```powershell
$env:EMBEDDING_PROVIDER="hash"
```

演示模式的语义检索能力有限。切换向量模型时，请使用新的
`RAG_DATA_DIR` 目录重新导入资料，问答服务也要使用相同配置。

上传或导入后调用 `POST /api/ask-knowledge`

```json
{
  "question": "如何通过导数判断函数单调性？"
}
```

返回回答和引用片段，PDF 来源包含 `page`。资料不足时会提示无法确定。
资料和 FAISS 索引默认保存在 `data/knowledge/`，不会提交到 Git。
## 演示视频

可以将视频放在 `docs/videos/demo.mp4`，保存后去掉下方示例的注释即可显示链接。

[查看演示视频](docs/videos/demo.mp4)
