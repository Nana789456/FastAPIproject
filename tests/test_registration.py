from sqlalchemy import select

from app.database import SessionLocal
from app.models import Role, User


def test_registration_assigns_user_role(client):
    response = client.post(
        "/v1/user/", json={"login": "new_user", "password": "pass1"}
    )
    assert response.status_code == 201, response.text
    assert response.json()["role_name"] == "user"

    with SessionLocal() as session:
        user = session.scalars(select(User).where(User.login == "new_user")).one()
        role = session.get(Role, user.role_id)

        assert role is not None
        assert role.name == "user"
