from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from supabase import create_client, Client
import os
from loguru import logger
from datetime import datetime
import uuid

auth_bp = Blueprint('auth', __name__)

# Supabase 클라이언트 초기화
supabase: Client = create_client(
    os.getenv('NEXT_PUBLIC_SUPABASE_URL'),
    os.getenv('SUPABASE_SERVICE_ROLE_KEY')
)

def initialize_default_user():
    """기본 사용자 계정 초기화 (samil 계정)"""
    try:
        # samil 계정이 이미 존재하는지 확인
        existing_user = supabase.table('users').select('id').eq('email', 'samil').execute()
        
        if not existing_user.data:
            # samil 계정 생성
            user_data = {
                'id': str(uuid.uuid4()),
                'email': 'samil',
                'password_hash': generate_password_hash('samil'),
                'name': 'samil',
                'role': 'admin',
                'created_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat()
            }
            
            result = supabase.table('users').insert(user_data).execute()
            if result.data:
                logger.info("기본 사용자 계정(samil)이 성공적으로 생성되었습니다.")
            else:
                logger.error("기본 사용자 계정 생성 실패")
        else:
            logger.info("기본 사용자 계정(samil)이 이미 존재합니다.")
            
    except Exception as e:
        logger.error(f"기본 사용자 계정 초기화 오류: {str(e)}")

@auth_bp.route('/init', methods=['POST'])
def initialize_database():
    """데이터베이스 초기화 및 기본 사용자 생성"""
    try:
        initialize_default_user()
        return jsonify({
            'message': '데이터베이스가 성공적으로 초기화되었습니다.',
            'default_account': {
                'email': 'samil',
                'password': 'samil',
                'name': 'samil'
            }
        }), 200
    except Exception as e:
        logger.error(f"데이터베이스 초기화 오류: {str(e)}")
        return jsonify({'error': '데이터베이스 초기화 실패'}), 500

@auth_bp.route('/register', methods=['POST'])
def register():
    """사용자 회원가입"""
    try:
        data = request.get_json()
        
        # 필수 필드 검증
        required_fields = ['email', 'password', 'name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        name = data['name'].strip()
        
        # 아이디 형식 검증 (최소 3자 이상)
        if len(email) < 3:
            return jsonify({'error': '아이디는 최소 3자 이상이어야 합니다'}), 400
        
        # 비밀번호 길이 검증
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        # 기존 사용자 확인
        existing_user = supabase.table('users').select('id').eq('email', email).execute()
        if existing_user.data:
            return jsonify({'error': 'User already exists'}), 409
        
        # 비밀번호 해시화
        hashed_password = generate_password_hash(password)
        
        # 사용자 생성
        user_data = {
            'id': str(uuid.uuid4()),
            'email': email,
            'password_hash': hashed_password,
            'name': name,
            'role': 'user',
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }
        
        result = supabase.table('users').insert(user_data).execute()
        
        if result.data:
            user = result.data[0]
            # JWT 토큰 생성
            access_token = create_access_token(identity=user['id'])
            refresh_token = create_refresh_token(identity=user['id'])
            
            return jsonify({
                'message': 'User registered successfully',
                'user': {
                    'id': user['id'],
                    'email': user['email'],
                    'name': user['name'],
                    'role': user['role']
                },
                'access_token': access_token,
                'refresh_token': refresh_token
            }), 201
        else:
            return jsonify({'error': 'Failed to create user'}), 500
            
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """사용자 로그인"""
    try:
        data = request.get_json()
        
        # 필수 필드 검증
        if not data.get('email') or not data.get('password'):
            return jsonify({'error': '아이디와 비밀번호가 필요합니다'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        # 사용자 조회
        result = supabase.table('users').select('*').eq('email', email).execute()
        
        if not result.data:
            return jsonify({'error': '잘못된 로그인 정보입니다'}), 401
        
        user = result.data[0]
        
        # 비밀번호 검증
        if not check_password_hash(user['password_hash'], password):
            return jsonify({'error': '잘못된 로그인 정보입니다'}), 401
        
        # JWT 토큰 생성
        access_token = create_access_token(identity=user['id'])
        refresh_token = create_refresh_token(identity=user['id'])
        
        # 마지막 로그인 시간 업데이트
        supabase.table('users').update({
            'last_login': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }).eq('id', user['id']).execute()
        
        return jsonify({
            'message': '로그인 성공',
            'user': {
                'id': user['id'],
                'email': user['email'],
                'name': user['name'],
                'role': user['role']
            },
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 200
        
    except Exception as e:
        logger.error(f"로그인 오류: {str(e)}")
        return jsonify({'error': '서버 내부 오류'}), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """토큰 갱신"""
    try:
        current_user_id = get_jwt_identity()
        new_access_token = create_access_token(identity=current_user_id)
        
        return jsonify({
            'access_token': new_access_token
        }), 200
        
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        return jsonify({'error': 'Token refresh failed'}), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """사용자 프로필 조회"""
    try:
        current_user_id = get_jwt_identity()
        
        result = supabase.table('users').select('id, email, name, role, created_at, last_login').eq('id', current_user_id).execute()
        
        if not result.data:
            return jsonify({'error': 'User not found'}), 404
        
        user = result.data[0]
        return jsonify({
            'user': user
        }), 200
        
    except Exception as e:
        logger.error(f"Profile fetch error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """로그아웃 (클라이언트에서 토큰 삭제)"""
    return jsonify({'message': 'Logout successful'}), 200
