# 作战想定信息提取 API

使用 FastAPI + LangChain 构建的作战想定信息提取服务，可从自然语言文本中自动提取场景信息和作战装备信息。

## 技术栈

- **Python 3** - 编程语言
- **FastAPI** - Web 框架
- **LangChain** - LLM 应用开发框架
- **Pydantic** - 数据验证

## 安装

### 1. 创建虚拟环境（推荐）

```bash
cd scenario-middleware
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置 OpenAI API 密钥：

```
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o
```

## 运行

```bash
# 使用 uvicorn 直接运行
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 或者直接运行
python main.py
```

服务将在 http://localhost:8000 启动

## API 接口

### 1. 健康检查

```
GET /health
```

响应示例：
```json
{
    "status": "healthy",
    "timestamp": "2024-01-01T00:00:00"
}
```

### 2. 从文本提取

```
POST /api/extract
Content-Type: application/json

{
    "text": "红方于 2024 年 3 月 1 日在 A 区域进行军事演习，出动了 5 辆装甲车和 3 架战斗机..."
}
```

响应示例：
```json
{
    "scenario": {
        "createDate": "2024-03-18 09:00:00",
        "startTime": 0,
        "endTime": 0,
        "creator": "",
        "title": "红方军事演习",
        "flowType": "OODA",
        "timeType": "0",
        "domain": "",
        "quoteTemplateId": ""
    },
    "entities": {
        "objId": null,
        "entiesJson": []
    },
    "equipment": [
        {"type": "car", "name": "装甲车"},
        {"type": "fly", "name": "战斗机"}
    ],
    "success": true,
    "message": "提取成功"
}
```

### 3. 从文件提取

```
POST /api/extract/file
Content-Type: multipart/form-data

file: [上传文本文件]
```

## Swagger 文档

启动服务后访问 http://localhost:8000/docs 查看完整的 API 文档。

## 数据结构

### 场景信息 (ScenarioInfo)

| 字段 | 类型 | 说明 |
|------|------|------|
| createDate | string | 创建时间 |
| startTime | integer | 开始时间（时间戳） |
| endTime | integer | 结束时间（时间戳） |
| creator | string | 创建者账号 |
| title | string | 场景名称 |
| flowType | string | 流程类型 (OODA/F2T2EA) |
| timeType | string | 时间类型 (0=绝对，1=相对) |
| domain | string | 领域 |
| quoteTemplateId | string | 模板 ID |

### 装备信息 (EquipmentObject)

| 字段 | 类型 | 说明 |
|------|------|------|
| type | string | 类型 (car/boat/fly/satelite/missile/junb/relationLine) |
| name | string | 名称 |

## 注意事项

1. 需要配置 `OPENAI_API_KEY` 环境变量才能使用 LLM 提取功能
2. 如未配置 API 密钥，服务将返回默认值
3. 生产环境请修改 CORS 配置限制允许的域名
