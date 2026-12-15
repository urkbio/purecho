import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.abspath(os.environ.get('DATA_DIR', os.path.join(BASE_DIR, 'data')))
os.makedirs(DATA_DIR, exist_ok=True)

_secret_key = os.environ.get('SECRET_KEY')
_environment = os.environ.get('APP_ENV', '').lower()
_production = _environment == 'production' or os.environ.get('FLASK_DEBUG', '').lower() in {'0', 'false'}
if not _secret_key and _production:
    raise RuntimeError('SECRET_KEY must be configured in production')

class Config:
    # 数据库配置
    DATA_DIR = DATA_DIR
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(DATA_DIR, 'blog.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 应用配置
    SECRET_KEY = _secret_key or 'dev-key-please-change-in-production'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # RSS 配置
    SITE_TITLE = os.environ.get('SITE_TITLE', "PurEcho")  # 从环境变量获取博客名，默认为PurEcho
    SITE_DESCRIPTION = os.environ.get('SITE_DESCRIPTION', "A simple blog powered by Flask")  # 从环境变量获取博客描述
    SITE_URL = os.environ.get('SITE_URL', 'http://localhost:5000')  # 从环境变量获取站点URL，默认为localhost
    
    # Favicon 配置
    FAVICON_URL = os.environ.get('FAVICON_URL', 'https://media.235421.xyz/favicon.ico')  # 从环境变量获取favicon URL
