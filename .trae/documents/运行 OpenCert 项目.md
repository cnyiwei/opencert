# 运行 OpenCert 项目

## 项目分析

* 这是一个基于 Django 的证书管理系统

* 项目使用 SQLite 数据库

* 已配置虚拟环境 `venv`

* 依赖包包括：Django、Pillow、reportlab、qrcode\[pil]、xhtml2pdf

* 当前处于开发模式（DEBUG=True）

## 运行步骤

### 1. 激活虚拟环境

* 在项目根目录执行：`venv\Scripts\Activate.ps1`（PowerShell）

### 2. 验证依赖

* 检查依赖是否已正确安装

* 如需要，执行：`pip install -r requirements.txt`

### 3. 运行开发服务器

* 执行：`python manage.py runserver`

* 服务器将在 <http://127.0.0.1:8000> 启动

### 4. 访问项目

* 打开浏览器访问 <http://127.0.0.1:8000>

* 查看项目首页和功能

## 注意事项

* 项目已配置为使用中文界面

* 数据库已存在（db.sqlite3），无需初始化

* 开发服务器仅用于本地测试，不适合生产环境

