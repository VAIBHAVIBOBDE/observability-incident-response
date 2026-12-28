import pytest

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    return create_app(f"sqlite:///{tmp_path}/test.db").test_client()


def test_task_lifecycle(client):
    created = client.post("/api/tasks", json={"title": "  ship it "})
    assert created.status_code == 201
    assert created.json == {"id": 1, "title": "ship it", "done": False}

    assert client.patch("/api/tasks/1", json={"done": True}).status_code == 200
    assert client.get("/api/tasks").json == [{"id": 1, "title": "ship it", "done": True}]

    assert client.delete("/api/tasks/1").status_code == 204
    assert client.get("/api/tasks").json == []


@pytest.mark.parametrize("body", [{}, {"title": "  "}, {"title": 5}, {"title": "x" * 201}, ["title"]])
def test_rejects_bad_title(client, body):
    assert client.post("/api/tasks", json=body).status_code == 400


def test_rejects_bad_update(client):
    assert client.patch("/api/tasks/1", json={"done": "yes"}).status_code == 400


def test_missing_task_returns_404(client):
    assert client.patch("/api/tasks/99", json={"done": True}).status_code == 404
    assert client.delete("/api/tasks/99").status_code == 404


def test_health_and_readiness(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_database_outage_fails_readiness_but_not_liveness():
    client = create_app("sqlite:////no/such/folder/test.db").test_client()
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 503
    assert client.get("/api/tasks").status_code == 503


def test_metrics_use_route_patterns(client):
    client.delete("/api/tasks/12345")
    body = client.get("/metrics").text
    assert 'route="/api/tasks/<int:task_id>",status="404"' in body
    assert "12345" not in body
