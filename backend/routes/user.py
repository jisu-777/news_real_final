from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from supabase import create_client, Client
import os
from loguru import logger
from datetime import datetime

user_bp = Blueprint('user', __name__)

# Supabase 클라이언트 초기화
supabase: Client = create_client(
    os.getenv('NEXT_PUBLIC_SUPABASE_URL'),
    os.getenv('SUPABASE_SERVICE_ROLE_KEY')
)

@user_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    """사용자 프로필 조회"""
    try:
        current_user_id = get_jwt_identity()
        
        result = supabase.table('users').select('id, email, name, role, created_at, last_login').eq('id', current_user_id).execute()
        
        if not result.data:
            return jsonify({'error': '사용자를 찾을 수 없습니다'}), 404
        
        user = result.data[0]
        return jsonify({
            'user': user
        }), 200
        
    except Exception as e:
        logger.error(f"프로필 조회 오류: {str(e)}")
        return jsonify({'error': '프로필을 불러올 수 없습니다'}), 500

@user_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_user_profile():
    """사용자 프로필 업데이트"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        # 업데이트 가능한 필드들
        allowed_fields = ['name', 'avatar']
        update_data = {}
        
        for field in allowed_fields:
            if field in data:
                update_data[field] = data[field]
        
        if not update_data:
            return jsonify({'error': '업데이트할 내용이 없습니다'}), 400
        
        update_data['updated_at'] = datetime.utcnow().isoformat()
        
        result = supabase.table('users').update(update_data).eq('id', current_user_id).execute()
        
        if result.data:
            return jsonify({
                'message': '프로필이 성공적으로 업데이트되었습니다',
                'user': result.data[0]
            }), 200
        else:
            return jsonify({'error': '프로필 업데이트에 실패했습니다'}), 500
            
    except Exception as e:
        logger.error(f"프로필 업데이트 오류: {str(e)}")
        return jsonify({'error': '프로필 업데이트에 실패했습니다'}), 500

@user_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """비밀번호 변경"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data.get('current_password') or not data.get('new_password'):
            return jsonify({'error': '현재 비밀번호와 새 비밀번호가 필요합니다'}), 400
        
        # 현재 사용자 정보 조회
        result = supabase.table('users').select('password_hash').eq('id', current_user_id).execute()
        
        if not result.data:
            return jsonify({'error': '사용자를 찾을 수 없습니다'}), 404
        
        user = result.data[0]
        
        # 현재 비밀번호 검증
        from werkzeug.security import check_password_hash, generate_password_hash
        if not check_password_hash(user['password_hash'], data['current_password']):
            return jsonify({'error': '현재 비밀번호가 올바르지 않습니다'}), 400
        
        # 새 비밀번호 해시화 및 업데이트
        new_password_hash = generate_password_hash(data['new_password'])
        
        update_result = supabase.table('users').update({
            'password_hash': new_password_hash,
            'updated_at': datetime.utcnow().isoformat()
        }).eq('id', current_user_id).execute()
        
        if update_result.data:
            return jsonify({'message': '비밀번호가 성공적으로 변경되었습니다'}), 200
        else:
            return jsonify({'error': '비밀번호 변경에 실패했습니다'}), 500
            
    except Exception as e:
        logger.error(f"비밀번호 변경 오류: {str(e)}")
        return jsonify({'error': '비밀번호 변경에 실패했습니다'}), 500
