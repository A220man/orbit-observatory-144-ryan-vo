import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.main import create_app
from app.services.database import Base, get_session
from app.models import Session, Message, Fold, User, AuditLog
from app.services.auth import _hash_password
import uuid

pytestmark = pytest.mark.asyncio

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield engine
    import asyncio
    asyncio.run(engine.dispose())


@pytest.fixture(scope="session")
def test_session_maker(test_engine):
    return async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
async def setup_database(test_engine):
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session(test_session_maker):
    async with test_session_maker() as session:
        yield session


@pytest.fixture
async def override_get_session(test_session_maker):
    async def _override():
        async with test_session_maker() as session:
            yield session
    return _override


@pytest.fixture
def client(override_get_session):
    app = create_app()
    app.dependency_overrides[get_session] = override_get_session
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    yield client


@pytest.fixture
async def test_session(db_session):
    sess = Session(id=str(uuid.uuid4()), name="Test Session")
    db_session.add(sess)
    await db_session.commit()
    await db_session.refresh(sess)
    return sess


@pytest.fixture(scope="session")
async def test_user(test_session_maker):
    async with test_session_maker() as session:
        user = User(
            id=str(uuid.uuid4()),
            username="testuser",
            email="test@example.com",
            password_hash=_hash_password("password123"),
            roles=["operator"],
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


class TestHealth:
    async def test_health_check(self, client):
        response = await client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "orbit-observatory"}


class TestCompression:
    async def test_compress_fold_unfold_cycle(self, client, test_session, db_session):
        messages = [
            Message(session_id=test_session.id, ref=f"m{i:05d}", role="user" if i % 2 == 1 else "assistant", content=f"Message {i}", token_count=10)
            for i in range(1, 15)
        ]
        for msg in messages:
            db_session.add(msg)
        await db_session.commit()

        response = await client.post("/api/compress", json={
            "session_id": test_session.id,
            "start_ref": "m00001",
            "end_ref": "m00003",
            "summary": "First three messages"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["consumed_blocks"]
        fold_id = data["consumed_blocks"][0]

        response = await client.post("/api/decompress", json={
            "session_id": test_session.id,
            "ref": fold_id
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "Message 1" in data["content"]
        assert "Message 2" in data["content"]
        assert "Message 3" in data["content"]
        assert data.get("restored_count") == 3

    async def test_compress_dry_run(self, client, test_session, db_session):
        messages = [
            Message(session_id=test_session.id, ref=f"m{i:05d}", role="user" if i % 2 == 1 else "assistant", content=f"Message {i}", token_count=10)
            for i in range(1, 15)
        ]
        for msg in messages:
            db_session.add(msg)
        await db_session.commit()

        response = await client.post("/api/compress", json={
            "session_id": test_session.id,
            "start_ref": "m00001",
            "end_ref": "m00003",
            "summary": "First three messages",
            "dry_run": True
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["ranges"]) == 1
        assert data["ranges"][0]["estimated_tokens_saved"] > 0

    async def test_compress_protected_zone_excluded(self, client, test_session, db_session):
        messages = [
            Message(session_id=test_session.id, ref=f"m{i:05d}", role="user", content=f"Msg {i}", token_count=10)
            for i in range(1, 12)
        ]
        for msg in messages:
            db_session.add(msg)
        await db_session.commit()

        # Try to compress only the protected range (recent-10 + last user message)
        response = await client.post("/api/compress", json={
            "session_id": test_session.id,
            "start_ref": "m00002",
            "end_ref": "m00011",
            "summary": "Protected messages"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "protected" in data["error"].lower()

    async def test_search_context(self, client, test_session, db_session):
        messages = [
            Message(session_id=test_session.id, ref="m00001", role="user", content="Hello world", token_count=10),
            Message(session_id=test_session.id, ref="m00002", role="assistant", content="Goodbye world", token_count=15),
        ]
        for msg in messages:
            db_session.add(msg)
        await db_session.commit()

        response = await client.post("/api/search", json={
            "session_id": test_session.id,
            "query": "hello",
            "limit": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["results"]) == 1
        assert "Hello world" in data["results"][0]["content"]

    async def test_acp_status(self, client, test_session, db_session):
        messages = [
            Message(session_id=test_session.id, ref="m00001", role="user", content="Hello", token_count=10),
            Message(session_id=test_session.id, ref="m00002", role="assistant", content="Hi", token_count=15),
            Message(session_id=test_session.id, ref="m00003", role="user", content="How are you?", token_count=12),
        ]
        for msg in messages:
            db_session.add(msg)
        await db_session.commit()

        response = await client.post("/api/acp_status", json={
            "session_id": test_session.id
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["compressible_spans"]) >= 1
        assert "protected_zones" in data

    async def test_acp_cache(self, client, test_session, db_session):
        fold = Fold(
            session_id=test_session.id,
            start_ref="m00001",
            end_ref="m00002",
            summary="Test fold",
            folded_refs=["m00001", "m00002"],
            token_count=25,
        )
        db_session.add(fold)
        await db_session.commit()

        response = await client.post("/api/acp_cache", json={
            "session_id": test_session.id
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    async def test_preview_compression(self, client, test_session, db_session):
        messages = [
            Message(session_id=test_session.id, ref=f"m{i:05d}", role="user" if i % 2 == 1 else "assistant", content=f"Message {i}", token_count=10)
            for i in range(1, 15)
        ]
        for msg in messages:
            db_session.add(msg)
        await db_session.commit()

        response = await client.post("/api/preview", json={
            "session_id": test_session.id,
            "start_ref": "m00001",
            "end_ref": "m00003",
            "summary": "First three messages"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["ranges"]) == 1
        assert data["ranges"][0]["estimated_tokens_saved"] > 0
        assert data["ranges"][0]["valid"] is True
        assert data["ranges"][0]["errors"] == []
        # Verify no fold was created (dry run)
        folds_res = await client.get(f"/api/sessions/{test_session.id}/folds")
        assert len(folds_res.json()) == 0




class TestAuth:
    async def test_login_success(self, client, test_user):
        response = await client.post("/api/login", json={
            "username": "testuser",
            "password": "password123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data.get("token_type") == "bearer"

    async def test_login_invalid_credentials(self, client, test_user):
        response = await client.post("/api/login", json={
            "username": "testuser",
            "password": "wrongpassword",
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data

    async def test_me_endpoint(self, client, test_user):
        response = await client.post("/api/login", json={
            "username": "testuser",
            "password": "password123",
        })
        token = response.json()["access_token"]
        response = await client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
        assert data["roles"] == ["operator"]

    async def test_refresh_token(self, client, test_user):
        login_resp = await client.post("/api/login", json={
            "username": "testuser",
            "password": "password123",
        })
        refresh_token = login_resp.json()["refresh_token"]
        response = await client.post("/api/refresh", json={"refresh_token": refresh_token})
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

    async def test_unauthorized_without_token(self, client):
        response = await client.get("/api/me")
        assert response.status_code == 401

async def test_oidc_login_init(client):
    """Test /auth/login endpoint returns authorization URL and state."""
    from unittest.mock import patch
    
    # Mock get_authorization_url to return test values
    with patch("app.api.auth.get_authorization_url") as mock_get_auth_url:
        mock_get_auth_url.return_value = ("https://example.com/auth?state=test123", "state_xyz")
        
        response = await client.get("/api/auth/login")
        assert response.status_code == 200
        data = response.json()
        assert "authorization_url" in data
        assert "state" in data
        assert data["authorization_url"] == "https://example.com/auth?state=test123"
        assert data["state"] == "state_xyz"


async def test_oidc_callback_success(client, test_user):
    """Test /auth/callback endpoint with valid code and state."""
    from unittest.mock import patch
    from fastapi import status
    
    # Mock oidc_login to return success
    with patch("app.api.auth.oidc_login") as mock_oidc_login:
        mock_oidc_login.return_value = {
            "success": True,
            "access_token": "mock_access_token",
            "refresh_token": "mock_refresh_token",
            "token_type": "bearer",
            "user_id": test_user.id,
            "username": test_user.username,
            "email": test_user.email,
        }
        
        response = await client.get("/api/auth/callback?code=auth_code_123&state=state_xyz")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["id"] == test_user.id


async def test_oidc_callback_failure(client):
    """Test /auth/callback endpoint with failed token exchange."""
    from unittest.mock import patch
    from fastapi import status
    
    # Mock oidc_login to return failure
    with patch("app.api.auth.oidc_login") as mock_oidc_login:
        mock_oidc_login.return_value = {
            "success": False,
            "error": "invalid_code",
        }
        
        response = await client.get("/api/auth/callback?code=bad_code&state=state_xyz")
        assert response.status_code == 400
        data = response.json()
        assert data["detail"] == "invalid_code"

async def test_trae_intercept_auto_compact_trigger(client, test_session, db_session):
    """Test /api/trae/intercept detects TRAECode auto-compact trigger requests."""
    import json
    
    # Test 1: Detect TRAE auto-compact trigger
    trigger_data = {"action": "trae:compact", "range": {"start": 0, "end": 100}}
    response = await client.post(
        "/api/trae/intercept",
        json={"session_id": test_session.id, "trigger_data": trigger_data}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intercepted"] == True
    assert data["routed_through_acp"] == True
    assert "TRAE auto-compact trigger detected" in data["message"]

    # Test 2: Detect autoCompact trigger
    trigger_data2 = {"action": "autoCompact", "range": {"start": 50, "end": 200}}
    response = await client.post(
        "/api/trae/intercept",
        json={"session_id": test_session.id, "trigger_data": trigger_data2}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intercepted"] == True
    assert data["routed_through_acp"] == True

    # Test 3: No trigger detected
    trigger_data3 = {"action": "normal_action", "range": {"start": 0, "end": 10}}
    response = await client.post(
        "/api/trae/intercept",
        json={"session_id": test_session.id, "trigger_data": trigger_data3}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intercepted"] == False
    assert data["routed_through_acp"] == False

    # Test 4: TRAE compact disabled (via config)
    # This tests the setting check - we'll just verify the endpoint runs
    trigger_data4 = {"action": "normal_action"}
    response = await client.post(
        "/api/trae/intercept",
        json={"session_id": test_session.id, "trigger_data": trigger_data4}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intercepted"] == False
    assert "No TRAE auto-compact trigger" in data["message"]
