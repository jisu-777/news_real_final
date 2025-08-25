# NewsNext Backend API

Flask 기반의 뉴스 애플리케이션 백엔드 API입니다.

## 🚀 기술 스택

- **Framework**: Flask 3.0.0
- **Database**: Supabase (PostgreSQL)
- **Authentication**: JWT + Supabase Auth
- **CORS**: Flask-CORS
- **Logging**: Loguru

## 📋 요구사항

- Python 3.8+
- Supabase 계정 및 프로젝트

## 🛠️ 설치 및 설정

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경변수 설정

`.env` 파일을 생성하고 다음 내용을 추가하세요:

**중요**: `env_example.txt` 파일을 참고하여 `.env` 파일을 생성하세요.

```env
# Flask 서버 설정
FLASK_APP=app.py
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here

# Supabase 설정
NEXT_PUBLIC_SUPABASE_URL=your-supabase-url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-supabase-service-role-key

# JWT 설정
JWT_SECRET_KEY=your-jwt-secret-key
JWT_ACCESS_TOKEN_EXPIRES=3600
JWT_REFRESH_TOKEN_EXPIRES=604800

# 기타 설정
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
CORS_ORIGINS=http://localhost:3000
```

### 3. Supabase 데이터베이스 초기화

```bash
python init_supabase.py
```

### 4. 서버 실행

```bash
python app.py
```

서버는 `http://localhost:5000`에서 실행됩니다.

## 🗄️ 데이터베이스 구조

### Users 테이블

- `id`: UUID (Primary Key)
- `email`: VARCHAR(255) (Unique, 아이디로 사용)
- `password_hash`: TEXT
- `name`: VARCHAR(100)
- `role`: VARCHAR(20) (user/admin)
- `avatar`: VARCHAR(500)
- `created_at`: TIMESTAMP
- `updated_at`: TIMESTAMP
- `last_login`: TIMESTAMP

## 🔐 API 엔드포인트

### 인증 (Authentication)
- `POST /api/auth/register` - 사용자 회원가입 (아이디 기반)
- `POST /api/auth/login` - 사용자 로그인 (아이디 기반)
- `POST /api/auth/refresh` - 토큰 갱신
- `POST /api/auth/logout` - 로그아웃
- `GET /api/auth/profile` - 사용자 프로필 조회
- `PUT /api/auth/profile` - 사용자 프로필 수정

## 👤 기본 테스트 계정

- **아이디**: `samil`
- **비밀번호**: `samil`
- **권한**: 관리자 (admin)

### 뉴스 (News)
- `GET /api/news` - 뉴스 목록 조회
- `GET /api/news/<id>` - 뉴스 상세 조회
- `POST /api/news` - 뉴스 생성 (관리자만)
- `PUT /api/news/<id>` - 뉴스 수정 (관리자만)
- `DELETE /api/news/<id>` - 뉴스 삭제 (관리자만)

### 사용자 관리 (User Management)
- `GET /api/user/users` - 사용자 목록 조회 (관리자만)
- `GET /api/user/<id>` - 사용자 상세 조회 (관리자만)
- `PUT /api/user/<id>` - 사용자 정보 수정 (관리자만)
- `DELETE /api/user/<id>` - 사용자 삭제 (관리자만)

## 🔒 보안

- Row Level Security (RLS) 활성화
- JWT 토큰 기반 인증
- 비밀번호 해시화 (bcrypt)
- CORS 설정으로 프론트엔드와 통신

## 📝 로깅

Loguru를 사용하여 구조화된 로깅을 제공합니다:
- 로그 레벨: INFO, WARNING, ERROR
- 로그 파일: `logs/app.log`
- 로그 로테이션: 일별, 30일 보관

## 🧪 테스트

```bash
pytest
```

## 🚀 배포

Gunicorn을 사용하여 프로덕션 배포:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📞 지원

문제가 발생하면 로그를 확인하고 이슈를 등록해주세요.
