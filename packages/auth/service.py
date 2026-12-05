"""
Authentication service for Quantum Gateway.
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from packages.database.models import User, APIKey, Organization
from .keys import generate_api_key, hash_api_key


class AuthService:
    """Authentication service."""

    def __init__(self, db: AsyncSession):
        self.db = db
    
    # User management
    async def create_user(
        self,
        email: str,
        password_hash: str,
        name: Optional[str] = None,
        organization_id: Optional[str] = None,
    ):
        from packages.database.models import User
        user = User(
            email=email,
            password_hash=password_hash,
            name=name,
            organization_id=organization_id,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def get_user(self, user_id: str):
        from packages.database.models import User
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, email: str):
        from packages.database.models import User
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def update_user(self, user_id: str, **kwargs):
        from packages.database.models import User
        user = await self.get_user(user_id)
        if not user:
            return None
        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)
        user.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    # API Key management
    async def create_api_key(
        self,
        user_id: str,
        name: str,
        scopes: Optional[List[str]] = None,
        expires_at: Optional[datetime] = None,
        organization_id: Optional[str] = None,
    ):
        from packages.database.models import APIKey
        from .keys import generate_api_key, hash_api_key
        plaintext, prefix = generate_api_key()
        key_hash = hash_api_key(plaintext)
        
        api_key = APIKey(
            prefix=prefix,
            hash=key_hash,
            name=name,
            user_id=user_id,
            scopes=scopes or ["chat:write", "models:read"],
            expires_at=expires_at,
            organization_id=organization_id,
        )
        self.db.add(api_key)
        await self.db.commit()
        await self.db.refresh(api_key)
        return api_key, plaintext
    
    async def get_api_key_by_prefix(self, prefix: str):
        from packages.database.models import APIKey
        result = await self.db.execute(
            select(APIKey).where(APIKey.prefix == prefix)
        )
        return result.scalar_one_or_none()
    
    async def get_user_api_keys(self, user_id: str):
        from packages.database.models import APIKey
        result = await self.db.execute(
            select(APIKey).where(APIKey.user_id == user_id).order_by(APIKey.created_at.desc())
        )
        return list(result.scalars().all())
    
    async def revoke_api_key(self, key_id: str, user_id: str):
        from packages.database.models import APIKey
        result = await self.db.execute(
            update(APIKey)
            .where(APIKey.id == key_id, APIKey.user_id == user_id)
            .values(revoked_at=datetime.utcnow())
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def update_api_key_last_used(self, key_id: str):
        from packages.database.models import APIKey
        await self.db.execute(
            update(APIKey)
            .where(APIKey.id == key_id)
            .values(last_used=datetime.utcnow())
        )
        await self.db.commit()
    
    # Organization management
    async def create_organization(
        self,
        name: str,
        slug: str,
        owner_id: str,
    ):
        from packages.database.models import Organization
        org = Organization(
            name=name,
            slug=slug,
        )
        self.db.add(org)
        await self.db.flush()
        
        # Update user's organization
        await self.db.execute(
            update(User)
            .where(User.id == owner_id)
            .values(organization_id=org.id)
        )
        await self.db.commit()
        await self.db.refresh(org)
        return org
    
    async def get_organization(self, org_id: str):
        from packages.database.models import Organization
        result = await self.db.execute(
            select(Organization).where(Organization.id == org_id)
        )
        return result.scalar_one_or_none()
