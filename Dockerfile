FROM python:3.12-slim

WORKDIR /app

# 系統依賴
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Python 依賴
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 複製程式碼
COPY . .

# 建立必要目錄
RUN mkdir -p /app/data /app/logs /app/session

# 非 root 使用者
RUN useradd -m -r teledigest && \
    chown -R teledigest:teledigest /app
USER teledigest

# 預設啟動排程模式
CMD ["python", "main.py"]
