# 百度搜索工具 - 安装文档

## 环境要求

- Python 3.8+
- 网络连接

## 安装步骤

### 方法一：一键安装（推荐）

双击运行 `install.bat` 文件，等待安装完成。

### 方法二：手动安装

打开命令行，进入项目目录，依次执行：

```bash
pip install -r requirements.txt
playwright install chromium
```

## 使用方式

### 命令行模式

```bash
python search_scraper.py --cli
```

### API服务模式

```bash
python search_scraper.py
```

**访问地址：**
- API接口: http://localhost:8000/search
- API文档: http://localhost:8000/docs

## API参数

```json
{
    "query": "搜索关键词",
    "max_results": 10,
    "time_range": "week"
}
```

## 常见问题

### 1. pip安装慢

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2. 端口被占用

```bash
netstat -ano | findstr :8000
taskkill /PID <进程ID> /F
```
