from datetime import date, timedelta


def _iso(delta_days: int) -> str:
    return (date.today() + timedelta(days=delta_days)).isoformat()


def test_create_task_with_invalid_due_date_returns_422(client):
    response = client.post("/tasks", json={"title": "Bad date", "due_date": "not-a-date"})
    assert response.status_code == 422


def test_past_due_date_with_open_status_is_overdue(client):
    response = client.post("/tasks", json={"title": "Late task", "due_date": _iso(-1)})
    assert response.status_code == 201
    body = response.json()
    assert body["due_date"] == _iso(-1)
    assert body["overdue"] is True


def test_future_due_date_is_not_overdue(client):
    response = client.post("/tasks", json={"title": "Future task", "due_date": _iso(5)})
    assert response.json()["overdue"] is False


def test_task_without_due_date_is_not_overdue(client, created_task):
    assert created_task["due_date"] is None
    assert created_task["overdue"] is False


def test_overdue_filter_returns_only_overdue_tasks(client):
    client.post("/tasks", json={"title": "Overdue one", "due_date": _iso(-2)})
    client.post("/tasks", json={"title": "Future one", "due_date": _iso(2)})
    client.post("/tasks", json={"title": "No date one"})

    response = client.get("/tasks", params={"overdue": "true"})
    assert response.status_code == 200
    titles = [task["title"] for task in response.json()]
    assert titles == ["Overdue one"]


def test_task_moved_to_done_is_no_longer_overdue(client):
    create = client.post("/tasks", json={"title": "Will finish late", "due_date": _iso(-3)})
    task_id = create.json()["id"]
    assert create.json()["overdue"] is True

    client.patch(f"/tasks/{task_id}", json={"status": "InProgress"})
    done = client.patch(f"/tasks/{task_id}", json={"status": "Done"})
    assert done.status_code == 200
    assert done.json()["overdue"] is False


def test_overdue_field_is_not_persisted_on_disk(client):
    from app import storage

    client.post("/tasks", json={"title": "Check persistence", "due_date": _iso(-1)})
    with storage.DATA_FILE.open() as f:
        raw = f.read()
    assert '"overdue"' not in raw
