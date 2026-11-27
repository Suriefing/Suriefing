import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f'sqlite:///{_tmp}/test.db', INTERNAL_API_KEY='test-key', JWT_SECRET='test-secret-test-secret-test-secret',
                  DEV_LOGIN_ENABLED='true', AI_PROVIDER='heuristic')

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from suriefing.api.main import app  # noqa: E402
from suriefing.shared import models  # noqa: E402,F401
from suriefing.shared.database import Base, engine  # noqa: E402
from suriefing.shared.seed.__main__ import run as seed  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def internal(client):
    return {'X-API-Key': 'test-key'}


@pytest.fixture()
def auth(client):
    token = client.post('/auth/dev-login', params={'nickname': '테스터'}).json()['access_token']
    return {'Authorization': f'Bearer {token}'}
