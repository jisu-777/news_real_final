from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv
import os
from loguru import logger

# 환경변수 로드
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # 기본 설정
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600))
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 604800))
    
    # CORS 설정
    cors_origins = os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')
    CORS(app, origins=cors_origins, supports_credentials=True)
    
    # JWT 설정
    jwt = JWTManager(app)
    
    # 로깅 설정
    logger.add(
        os.getenv('LOG_FILE', 'logs/app.log'),
        level=os.getenv('LOG_LEVEL', 'INFO'),
        rotation="1 day",
        retention="30 days"
    )
    
    # 블루프린트 등록
    from routes.auth import auth_bp
    from routes.news import news_bp
    from routes.user import user_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(news_bp, url_prefix='/api/news')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    
    # 앱 시작 시 기본 사용자 계정 초기화
    with app.app_context():
        try:
            from routes.auth import initialize_default_user
            
            # 기본 사용자 계정 초기화
            initialize_default_user()
            logger.info("기본 사용자 계정 초기화 완료")
            
        except Exception as e:
            logger.error(f"초기화 실패: {str(e)}")
    
    # 헬스체크 엔드포인트
    @app.route('/api/health')
    def health_check():
        return {'status': 'healthy', 'message': 'NewsNext API is running'}
    
    # 에러 핸들러
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return {'error': 'Internal server error'}, 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(debug=debug, host='0.0.0.0', port=5000)
