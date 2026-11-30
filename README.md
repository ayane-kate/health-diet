# 饮食健康管理系统 (DietWeb)

一个基于Flask开发的个人饮食健康管理Web应用，帮助用户记录饮食、分析营养成分并提供个性化健康建议。

## 功能特点

- **用户管理**：注册、登录、个人资料管理
- **饮食记录**：添加、查看、编辑、删除食物记录
- **AI营养分析**：自动分析食物营养成分，计算热量和宏量营养素
- **营养报告**：生成每日/每周营养摄入报告，与推荐值对比
- **个性化饮食建议**：根据用户体质、健康目标和饮食习惯提供建议
- **体重记录与跟踪**：记录体重变化，展示趋势图表

## 环境需求

- Python 3.8+
- Flask 2.0+
- SQL数据库(默认SQLite)
- DeepSeek API账号(用于AI分析)
- 现代浏览器(Chrome, Firefox, Edge等)
- 网络连接(用于AI分析和数据获取)

## 技术栈

- **后端**：Python, Flask, SQLAlchemy, Flask-Login
- **前端**：HTML5, CSS3, JavaScript, Bootstrap 5
- **数据库**：SQLite (可配置为PostgreSQL或MySQL)
- **AI分析**：DeepSeek API (可选OpenAI API)
- **部署**：支持Docker部署或直接部署

## 安装步骤

### 1. 获取代码

```bash
git clone https://github.com/your-username/dietweb.git
cd dietweb
```

### 2. 创建并激活虚拟环境

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

创建一个`.env`文件在项目根目录，添加以下内容：

```
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
OPENAI_API_KEY=your_api_key_here
```

或者，您也可以直接设置系统环境变量：

```bash
# Windows
set FLASK_APP=run.py
set FLASK_ENV=development
set SECRET_KEY=your_secret_key_here
set OPENAI_API_KEY=your_api_key_here

# macOS/Linux
export FLASK_APP=run.py
export FLASK_ENV=development
export SECRET_KEY=your_secret_key_here
export OPENAI_API_KEY=your_api_key_here
```

### 5. 初始化数据库

```bash
# 方法1：使用Python脚本
python create_tables.py

# 方法2：使用Flask Shell
flask shell
>>> from app import db, create_app
>>> app = create_app()
>>> with app.app_context():
...     db.create_all()
>>> exit()
```

### 6. 运行应用

```bash
# 开发模式
flask run

# 或者直接运行Python脚本
python run.py
```

默认情况下，应用将在 http://127.0.0.1:5000/ 运行。

## 生产环境部署

### 使用Gunicorn和Nginx (Linux/macOS)

1. 安装Gunicorn:
```bash
pip install gunicorn
```

2. 启动应用:
```bash
gunicorn -w 4 -b 127.0.0.1:8000 "app:create_app()"
```

3. 配置Nginx作为反向代理(nginx配置示例):
```
server {
    listen 80;
    server_name your_domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 使用Docker部署

1. 构建Docker镜像:
```bash
docker build -t dietweb .
```

2. 运行容器:
```bash
docker run -d -p 5000:5000 -e OPENAI_API_KEY=your_key_here dietweb
```

## 使用指南

### 新用户入门

1. **注册与登录**: 访问首页，点击"注册"创建账号，然后登录系统。

2. **完善个人资料**: 登录后，点击右上角用户名，选择"个人资料"，填写您的:
   - 基本信息(性别、年龄)
   - 身体数据(身高、体重、目标体重)
   - 健康目标(活动水平、减重/增重/维持目标)
   - 饮食习惯或限制(如素食、过敏等)

3. **记录食物**: 在首页或导航菜单中点击"添加食物记录"，输入:
   - 食物名称和数量
   - 进食时间和餐类(早餐/午餐/晚餐/加餐)
   - 可选上传食物图片

4. **查看营养报告**: 点击"营养报告"查看您的:
   - 每日热量和营养素摄入统计
   - 与推荐摄入量的对比
   - 营养平衡分析

5. **获取饮食建议**: 点击"饮食建议"获取个性化的:
   - 明日饮食计划建议
   - 营养摄入改进建议
   - 食物替代选项

### 高级功能

- **历史数据分析**: 查看长期饮食趋势和体重变化
- **目标设定与跟踪**: 设置健康目标并跟踪进度
- **导出数据**: 将您的数据导出为CSV或PDF格式

## 常见问题与解决方案

### 安装问题

1. **依赖安装失败**:
   - 确保您的pip已更新: `pip install --upgrade pip`
   - 如果某个包安装失败，可以尝试单独安装: `pip install 包名==版本号`

2. **数据库初始化错误**:
   - 确保您的Python版本兼容(Python 3.8+)
   - 检查数据库配置路径是否正确
   - 尝试删除已存在的数据库文件，重新创建

### 运行问题

1. **应用无法启动**:
   - 检查环境变量是否正确设置
   - 确认端口5000未被其他应用占用
   - 查看日志文件(app/logs/)获取详细错误信息

2. **AI分析功能不工作**:
   - 确认OPENAI_API_KEY环境变量已正确设置
   - 检查网络连接是否正常
   - 确认API账户有足够的余额

3. **页面加载缓慢**:
   - 首次分析食物时可能需要较长时间
   - 缓存机制会使后续分析更快
   - 考虑优化数据库(添加索引)或升级服务器配置

### 数据问题

1. **数据不保存或丢失**:
   - 确保表单完整填写必填字段
   - 检查数据库文件权限
   - 定期备份数据库

2. **营养计算不准确**:
   - 确保食物名称清晰明确
   - 正确填写食物的份量和单位
   - 对于特殊食物，可手动添加营养信息

## 自定义与扩展

### 更改数据库

编辑`app/config.py`文件，修改`SQLALCHEMY_DATABASE_URI`变量:

```python
# SQLite (默认)
SQLALCHEMY_DATABASE_URI = 'sqlite:///dietweb.db'

# PostgreSQL
SQLALCHEMY_DATABASE_URI = 'postgresql://username:password@localhost/dietdb'

# MySQL
SQLALCHEMY_DATABASE_URI = 'mysql://username:password@localhost/dietdb'
```

### 切换AI提供商

编辑`app/utils/ai_analyzer.py`文件中的API配置部分。

### 自定义UI主题

修改`app/static/css/style.css`文件或在`app/templates/base.html`中的样式部分进行调整。

## 项目结构

```
dietweb/
├── app/                        # 应用核心目录
│   ├── models/                 # 数据模型
│   │   ├── food.py             # 食物记录模型
│   │   ├── report.py           # 报告模型
│   │   └── user.py             # 用户模型
│   ├── routes/                 # 路由控制器
│   │   ├── auth.py             # 认证相关路由
│   │   ├── main.py             # 主页路由
│   │   ├── record.py           # 食物记录相关路由
│   │   └── report.py           # 报告和建议相关路由
│   ├── static/                 # 静态文件
│   │   ├── css/                # 样式文件
│   │   ├── js/                 # JavaScript文件
│   │   └── uploads/            # 上传文件存储
│   │       └── food_images/    # 食物图片
│   ├── templates/              # HTML模板
│   │   ├── auth/               # 认证相关模板
│   │   ├── main/               # 主页模板
│   │   ├── record/             # 食物记录相关模板
│   │   ├── report/             # 报告相关模板
│   │   └── base.html           # 基础模板
│   ├── utils/                  # 工具函数
│   │   ├── ai_analyzer.py      # AI分析器
│   │   └── helpers.py          # 辅助函数
│   ├── __init__.py             # 应用初始化
│   ├── config.py               # 配置文件
│   └── forms.py                # 表单定义
├── logs/                       # 日志文件目录
├── migrations/                 # 数据库迁移文件
├── tests/                      # 测试代码
├── .env                        # 环境变量(需自行创建)
├── .gitignore                  # Git忽略文件
├── create_tables.py            # 数据库表创建脚本
├── requirements.txt            # 项目依赖
├── run.py                      # 应用入口
└── README.md                   # 项目说明
```

## 维护与更新

1. **定期更新依赖**:
```bash
pip install -U -r requirements.txt
```

2. **备份数据库**:
```bash
# SQLite
cp app/dietweb.db backup/dietweb_$(date +%Y%m%d).db

# PostgreSQL
pg_dump -U username dietdb > backup/dietdb_$(date +%Y%m%d).sql
```

3. **检查日志文件**:
定期检查`logs`目录中的日志文件，及时发现并解决问题。

## 贡献指南

1. Fork本仓库
2. 创建您的特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交您的更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 发起Pull Request

## 联系与支持

- **项目维护者**: your-email@example.com
- **问题反馈**: 请在GitHub项目页面提交Issue
- **功能建议**: 欢迎通过邮件或Issue提供建议

## 许可证

本项目采用MIT许可证 - 详见 [LICENSE](LICENSE) 文件

## 配置系统

应用使用分层配置系统，支持不同运行环境：

### 配置文件

主配置文件位于 `app/config.py`，包含以下配置类：

- `Config`: 基础配置，包含所有环境共享的默认设置
- `DevelopmentConfig`: 开发环境配置，启用调试和SQL日志
- `TestingConfig`: 测试环境配置，使用内存数据库和禁用CSRF
- `ProductionConfig`: 生产环境配置，增强安全性和性能

### 环境变量配置

关键设置可通过环境变量覆盖，主要包括：

```bash
# 应用环境 - 决定使用哪个配置类(development/testing/production)
# 默认为'default'，会使用DevelopmentConfig
FLASK_ENV=development

# 安全密钥（仅在生产环境必须设置）
SECRET_KEY=your_secure_random_key

# 数据库配置
DATABASE_URL=sqlite:///custom_path.db
# 或使用其他数据库
DATABASE_URL=postgresql://username:password@localhost/dietdb

# AI服务API密钥
OPENAI_API_KEY=your_openai_key
DEEPSEEK_API_KEY=your_deepseek_key
```

> **注意**: 在生产环境(`FLASK_ENV=production`)下运行时，必须设置`SECRET_KEY`环境变量，否则应用会拒绝启动。开发和测试环境会使用默认密钥。

### 自定义配置

如需覆盖默认配置，可在启动应用时传入配置：

```python
from app import create_app

app = create_app({
    'MAX_CONTENT_LENGTH': 32 * 1024 * 1024,  # 修改上传大小限制为32MB
    'RECORDS_PER_PAGE': 20  # 每页显示20条记录
})
``` 