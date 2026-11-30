from app import create_app
import logging

# 设置库日志级别
logging.getLogger('werkzeug').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy').setLevel(logging.ERROR)  # 将SQLAlchemy日志级别设为ERROR，减少输出

app = create_app()

if __name__ == '__main__':
    host = '127.0.0.1'
    port = 5000
    print(f"\n应用已启动: http://{host}:{port}\n")
    app.run(debug=True, host=host, port=port) 