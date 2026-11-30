import os
from datetime import timedelta

class Config:
    """基础配置类，包含所有环境共享的配置项"""
    # Flask 基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev_key_for_testing')  # 应用密钥，用于session等加密
    SESSION_COOKIE_SECURE = False  # 是否只通过HTTPS发送cookie
    PERMANENT_SESSION_LIFETIME = timedelta(days=31)  # session持久化时间
    
    # 数据库配置
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///diet.db')  # 数据库连接URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # 关闭FSADeprecationWarning
    SQLALCHEMY_ECHO = False  # 是否输出SQL语句
    
    # 文件上传配置
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 最大上传文件大小(16MB)
    UPLOAD_FOLDER = os.path.join('app', 'static', 'uploads')  # 上传文件存储目录
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}  # 允许上传的文件格式
    
    # AI分析服务配置
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')  # OpenAI API密钥
    DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', '')  # DeepSeek API密钥，通过环境变量提供
    ENABLE_FOOD_ANALYSIS = True  # 是否启用食物分析功能
    AI_REQUEST_TIMEOUT = 30  # AI请求超时时间(秒)
    
    # 缓存配置
    CACHE_TYPE = "SimpleCache"  # 缓存类型: SimpleCache, FileSystemCache, RedisCache等
    CACHE_DEFAULT_TIMEOUT = 86400  # 缓存默认超时时间(秒)，设为一天
    
    # 日志配置
    LOG_DIR = os.path.join('app', 'logs')  # 日志存储目录
    LOG_LEVEL = 'INFO'  # 日志级别
    LOG_FORMAT = '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'  # 日志格式
    LOG_MAX_SIZE = 10 * 1024 * 1024  # 单个日志文件最大大小(10MB)
    LOG_BACKUP_COUNT = 10  # 保留的日志文件数量
    
    # 营养分析配置
    DEFAULT_CALORIES_MALE = 2500  # 默认男性每日推荐热量(kcal)
    DEFAULT_CALORIES_FEMALE = 2000  # 默认女性每日推荐热量(kcal)
    PROTEIN_PERCENT_RANGE = (15, 25)  # 蛋白质占总热量百分比范围
    CARBS_PERCENT_RANGE = (45, 65)  # 碳水占总热量百分比范围
    FAT_PERCENT_RANGE = (20, 35)  # 脂肪占总热量百分比范围
    
    # 分页配置
    RECORDS_PER_PAGE = 10  # 每页显示的记录数量


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    SQLALCHEMY_ECHO = False  # 开发模式下不打印SQL语句，减少输出
    TEMPLATES_AUTO_RELOAD = True  # 模板自动重载
    
    # 如果需要使用自己的测试数据库
    # SQLALCHEMY_DATABASE_URI = "sqlite:///dev.db"


class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    WTF_CSRF_ENABLED = False  # 测试时禁用CSRF保护
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"  # 使用内存数据库进行测试
    SERVER_NAME = "localhost.localdomain"  # 测试服务器名称
    PRESERVE_CONTEXT_ON_EXCEPTION = False  # 异常时不保留上下文
    ENABLE_FOOD_ANALYSIS = False  # 测试时禁用AI分析


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True  # 生产环境强制使用HTTPS cookie
    
    # 日志配置
    LOG_LEVEL = 'WARNING'  # 生产环境提高日志级别
    
    # 可以根据需要配置数据库连接池
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10,  # 连接池大小
        "max_overflow": 20,  # 最大溢出连接数
        "pool_recycle": 1800  # 连接回收时间(30分钟)
    }


# 根据环境变量选择配置
config_map = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

def get_config():
    """获取当前环境的配置"""
    env = os.environ.get('FLASK_ENV', 'default')
    config = config_map.get(env, DevelopmentConfig)
    
    # 如果是生产环境，检查必要的环境变量
    if env == 'production':
        if not os.environ.get('SECRET_KEY'):
            raise ValueError("生产环境必须设置SECRET_KEY环境变量")
    
    return config 