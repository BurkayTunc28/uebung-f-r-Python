from fastapi.testclient import TestClient
from app.main import app
from sqlmodel import Session, SQLModel, create_engine
from app.database import SessionDep, get_session
from pytest import fixture

import pytest



sqlite_file_name = "database_test.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)

SQLModel.metadata.create_all(engine)

def override_get_session():
    with Session(engine) as session:
        yield session

app.dependency_overrides[get_session] = override_get_session        


client = TestClient(app)

@fixture(scope  = "function", autouse=True)
def clear_database():
   SQLModel.metadata.drop_all(engine)
   SQLModel.metadata.create_all(engine)

def test_get_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the HE24 Blog API"}

def test_create_user():
    response = client.post("/users/", json={"email": "john.doe@example.com", "password": "password123"})
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert "password" not in data

    user_id = data["id"]
    response = client.get("/users/")
    users = response.json()
    assert len(users) == 1
    assert users[0]["id"] == user_id

def test_double_name_user():
    user_data = {"email": "john.example@example.com", "password": "password123"}
    first = client.post("/users/", json=user_data)

    assert first.status_code == 200

    with pytest.raises(Exception):
        second = client.post("/users/", json=user_data)

def test_user_with_password():
    response = client.post("/users/", json={"email": "john.doe@example.com"})

    assert response.status_code == 422  # Validation Error von FastAPI


def test_get_post_found():
    # Erst User erstellen, dann Post (brauchen wir als Vorbereitung)
    user = client.post("/users/", json={"email": "john@example.com", "password": "password123"})
    post = client.post("/posts/", json={"user_id": user.json()["id"], "title": "Hallo", "content": "Welt"})
    post_id = post.json()["id"]

    # Jetzt testen
    response = client.get(f"/posts/{post_id}")
    assert response.status_code == 200

def test_get_post_not_found():
    response = client.get("/posts/99999")  # ID die nicht existiert
    assert response.status_code == 404
        

    


