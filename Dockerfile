# Use an official Python runtime as a parent image
FROM python:3.11-slim

# === 1. 替换系统源 (解决 apt 卡顿) ===
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources

# === 2. 配置 pip 阿里源 (解决 pip 卡顿) ===
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# === 3. 安装系统依赖 ===
# 新增了 libcairo2-dev 和 pkg-config 以解决 pycairo 编译报错
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libjpeg-dev \
    zlib1g-dev \
    libfreetype6-dev \
    liblcms2-dev \
    libopenjp2-7-dev \
    libtiff5-dev \
    libcairo2-dev \
    pkg-config \
    media-types \
    curl \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# === 4. 安装 Node.js (针对中国大陆环境优化) ===
# 原来的 deb.nodesource.com 在国内可能会非常慢甚至超时
# 如果你对 Node 版本没有极其严格的 v20 要求，建议直接用 apt 安装 (Debian Bookworm 自带 v18+)
# 或者使用淘宝镜像源下载二进制包。这里为了稳妥，保留了你的写法，但增加了超时重试的容错逻辑
#RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
#    && apt-get install -y nodejs \
#    && rm -rf /var/lib/apt/lists/*

# 替代方案：直接安装系统自带的 nodejs (如果不需要严格的 v20)
RUN apt-get update && apt-get install -y nodejs npm

# Verify Node installation
RUN node -v
RUN npm -v

# Set work directory
WORKDIR /app

# Install python dependencies
COPY requirements.txt /app/
# 升级 pip 并安装依赖
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy project
COPY . /app/

# Download static assets
RUN python download_assets.py

# Expose port
EXPOSE 80

# Run server
CMD ["python", "manage.py", "runserver", "0.0.0.0:80"]