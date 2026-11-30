from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime

# 创建数据库实例
db = SQLAlchemy()
login_manager = LoginManager()

def create_app(config=None):
    app = Flask(__name__)
    
    # 配置应用
    from app.config import get_config
    app_config = get_config()
    app.config.from_object(app_config)
    
    # 应用自定义配置
    if config:
        app.config.update(config)
    
    # 设置日志
    if not app.debug:
        # 确保日志目录存在
        log_dir = app.config['LOG_DIR']
        os.makedirs(log_dir, exist_ok=True)
        
        try:
            # 创建日志文件处理器 - 使用当前日期命名，避免文件冲突
            current_date = datetime.now().strftime('%Y%m%d_%H%M%S')
            log_file = os.path.join(log_dir, f'dietweb_{current_date}.log')
            
            # 使用RotatingFileHandler
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=app.config['LOG_MAX_SIZE'],
                backupCount=app.config['LOG_BACKUP_COUNT']
            )
            file_handler.setFormatter(logging.Formatter(app.config['LOG_FORMAT']))
            file_handler.setLevel(getattr(logging, app.config['LOG_LEVEL']))
            
            # 添加到应用和根日志器
            app.logger.addHandler(file_handler)
            app.logger.setLevel(getattr(logging, app.config['LOG_LEVEL']))
            
            # 设置库日志级别
            logging.getLogger('werkzeug').setLevel(logging.WARNING)
            logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
            
            # 单独设置AI分析器的日志级别为INFO
            ai_logger = logging.getLogger('app.utils.ai_analyzer')
            ai_logger.setLevel(logging.INFO)
            ai_logger.addHandler(file_handler)
            
            app.logger.info('应用启动')
        except Exception as e:
            print(f"日志设置出错: {str(e)}")
            # 错误不影响应用启动
    
    # 初始化扩展
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录后再访问此页面'
    login_manager.login_message_category = 'info'
    
    # 无论是否为调试模式，都降低SQLAlchemy日志级别
    logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    
    # 导入和注册蓝图
    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.record import record
    from app.routes.report import report
    
    app.register_blueprint(main, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/auth')
    app.register_blueprint(record, url_prefix='/record')
    app.register_blueprint(report, url_prefix='/report')
    
    # 创建上传目录
    with app.app_context():
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'food_images'), exist_ok=True)
        
        # 创建数据库
        db.create_all()
    
    # 添加应用全局变量
    @app.context_processor
    def inject_current_time():
        return {'now': datetime.now()}
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))
    
    return app 