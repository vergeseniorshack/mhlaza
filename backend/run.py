# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""后端启动入口：uvicorn on 0.0.0.0:26001。"""
import uvicorn

from app.config import BACKEND_HOST, BACKEND_PORT

if __name__ == "__main__":
    uvicorn.run("app.main:app", host=BACKEND_HOST, port=BACKEND_PORT, reload=False)