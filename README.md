# OCR 学习讲解网站

一个前后端分离项目：上传或粘贴截图后，先做 OCR，再调用 DeepSeek 输出中文学习讲解（词义、语法、句子拆解、全文翻译），并支持复制和 Markdown 导出。

## 项目结构

- `backend/` FastAPI 服务
- `frontend/` React + Vite 前端

## 1) 后端启动（推荐 uv）

```bash
cd backend
# 先安装 uv（macOS）
brew install uv

# 创建虚拟环境并安装依赖
uv venv
source .venv/bin/activate
uv sync

# 首次配置环境变量
cp .env.example .env

# 启动服务
uv run uvicorn app.main:app --reload --port 8000
```

### 依赖管理工作流（避免双清单漂移）

- `pyproject.toml` 是依赖唯一来源（source of truth）。
- 需要兼容 `pip install -r requirements.txt` 时，不手改 `requirements.txt`，统一导出生成。

```bash
cd backend
make export-requirements
```

上面的命令实际会执行：

```bash
uv lock
uv export --format requirements-txt --no-hashes --output-file requirements.txt
```

如果你暂时不想装 uv，也可以继续使用：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

后端依赖 OCR 引擎 Tesseract（本机安装）：

```bash
brew install tesseract tesseract-lang
```

> 如未安装中文语言包，可手动安装 `chi_sim` 对应数据。

## 2) 前端启动

```bash
cd frontend
npm install
npm run dev
```

默认调用 `http://localhost:8000`，如需改地址，新建 `frontend/.env`：

```bash
VITE_API_BASE_URL=http://localhost:8000
```

## 3) 关键接口

- `POST /api/analyze-image`：上传图片并返回 OCR + 中文讲解
- `POST /api/export-markdown`：将当前结果导出为 `.md`
- `POST /api/batches/upload`：上传文件夹图片并批量处理
- `GET /api/batches`：批次列表
- `GET /api/batches/{batch_id}`：批次明细
- `GET /api/batches/{batch_id}/export-markdown`：导出整个批次为一个 Markdown

## 4) 注意事项

- 支持图片格式：`jpg/png/webp`
- 默认图片大小上限：`8MB`（可在 `MAX_IMAGE_SIZE_MB` 配置）
- `DEEPSEEK_API_KEY` 必须配置在后端环境变量中
