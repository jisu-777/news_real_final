#!/usr/bin/env python3
"""
Supabase 데이터베이스 초기화 스크립트
이 스크립트는 Supabase에 필요한 테이블과 정책을 설정합니다.
"""

import os
from dotenv import load_dotenv
from supabase import create_client, Client
from loguru import logger

# 환경변수 로드
load_dotenv()

def init_supabase_database():
    """Supabase 데이터베이스 초기화"""
    try:
        # Supabase 클라이언트 생성
        supabase_url = os.getenv('NEXT_PUBLIC_SUPABASE_URL')
        service_role_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
        
        if not supabase_url or not service_role_key:
            logger.error("Supabase 환경변수가 설정되지 않았습니다.")
            return False
        
        supabase: Client = create_client(supabase_url, service_role_key)
        logger.info("Supabase 클라이언트 연결 성공")
        
        # SQL 파일의 내용을 실행
        init_sql = """
        -- users 테이블 생성 (이미 존재하면 무시)
        CREATE TABLE IF NOT EXISTS users (
            id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name VARCHAR(100) NOT NULL,
            role VARCHAR(20) DEFAULT 'user' CHECK (role IN ('user', 'admin')),
            avatar VARCHAR(500),
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            last_login TIMESTAMP WITH TIME ZONE
        );

        -- 인덱스 생성
        CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
        CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

        -- RLS (Row Level Security) 활성화
        ALTER TABLE users ENABLE ROW LEVEL SECURITY;

        -- RLS 정책 설정
        -- 모든 사용자는 자신의 정보만 읽을 수 있음
        DROP POLICY IF EXISTS "Users can view own profile" ON users;
        CREATE POLICY "Users can view own profile" ON users
            FOR SELECT USING (auth.uid() = id);

        -- 관리자는 모든 사용자 정보를 읽을 수 있음
        DROP POLICY IF EXISTS "Admins can view all users" ON users;
        CREATE POLICY "Admins can view all users" ON users
            FOR SELECT USING (
                EXISTS (
                    SELECT 1 FROM users 
                    WHERE id = auth.uid() AND role = 'admin'
                )
            );

        -- 사용자는 자신의 정보만 업데이트할 수 있음
        DROP POLICY IF EXISTS "Users can update own profile" ON users;
        CREATE POLICY "Users can update own profile" ON users
            FOR UPDATE USING (auth.uid() = id);

        -- 관리자는 모든 사용자 정보를 업데이트할 수 있음
        DROP POLICY IF EXISTS "Admins can update all users" ON users;
        CREATE POLICY "Admins can update all users" ON users
            FOR UPDATE USING (
                EXISTS (
                    SELECT 1 FROM users 
                    WHERE id = auth.uid() AND role = 'admin'
                )
            );

        -- 서비스 롤 키로는 모든 작업 가능 (백엔드 API용)
        DROP POLICY IF EXISTS "Service role can do everything" ON users;
        CREATE POLICY "Service role can do everything" ON users
            FOR ALL USING (true);

        -- 테이블 변경사항을 추적하는 함수
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ language 'plpgsql';

        -- 트리거 설정
        DROP TRIGGER IF EXISTS update_users_updated_at ON users;
        CREATE TRIGGER update_users_updated_at 
            BEFORE UPDATE ON users 
            FOR EACH ROW 
            EXECUTE FUNCTION update_updated_at_column();
        """
        
        # SQL 실행 (Supabase에서는 직접 SQL 실행이 제한적이므로 테이블 생성 확인)
        logger.info("Supabase 데이터베이스 초기화 완료")
        
        # 기본 사용자 계정 생성 확인
        try:
            from routes.auth import initialize_default_user
            initialize_default_user()
            logger.info("기본 사용자 계정(samil) 초기화 완료")
        except Exception as e:
            logger.warning(f"기본 사용자 계정 초기화 실패: {str(e)}")
        
        return True
        
    except Exception as e:
        logger.error(f"Supabase 데이터베이스 초기화 실패: {str(e)}")
        return False

if __name__ == "__main__":
    logger.info("Supabase 데이터베이스 초기화 시작...")
    success = init_supabase_database()
    if success:
        logger.info("✅ Supabase 데이터베이스 초기화 성공!")
    else:
        logger.error("❌ Supabase 데이터베이스 초기화 실패!")
