from datetime import datetime
from typing import Optional, Dict, Any

class User:
    """Supabase users 테이블 모델"""
    
    def __init__(
        self,
        id: str,
        email: str,
        password_hash: str,
        name: str,
        role: str = "user",
        avatar: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        last_login: Optional[datetime] = None
    ):
        self.id = id
        self.email = email
        self.password_hash = password_hash
        self.name = name
        self.role = role
        self.avatar = avatar
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
        self.last_login = last_login
    
    def to_dict(self) -> Dict[str, Any]:
        """사용자 객체를 딕셔너리로 변환"""
        return {
            'id': self.id,
            'email': self.email,
            'password_hash': self.password_hash,
            'name': self.name,
            'role': self.role,
            'avatar': self.avatar,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """딕셔너리에서 사용자 객체 생성"""
        return cls(
            id=data['id'],
            email=data['email'],
            password_hash=data['password_hash'],
            name=data['name'],
            role=data.get('role', 'user'),
            avatar=data.get('avatar'),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None,
            last_login=datetime.fromisoformat(data['last_login']) if data.get('last_login') else None
        )

class News:
    """뉴스 모델 (향후 확장용)"""
    
    def __init__(
        self,
        id: str,
        title: str,
        content: str,
        author_id: str,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id
        self.title = title
        self.content = content
        self.author_id = author_id
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """뉴스 객체를 딕셔너리로 변환"""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'author_id': self.author_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
