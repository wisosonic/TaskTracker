# POST /tasks

def test_create_task_valid_returns_201_with_full_body(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Write tests",
            "description": "Cover the task routes",
            "status": "ToDo",
            "priority": "High",
            "assignee": "wassim",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Write tests"
    assert body["description"] == "Cover the task routes"
    assert body["status"] == "ToDo"
    assert body["priority"] == "High"
    assert body["assignee"] == "wassim"
    assert "id" in body
    assert "created_at" in body
    assert "updated_at" in body


def test_create_task_missing_title_returns_422(client):
    response = client.post("/tasks", json={})
    assert response.status_code == 422


def test_create_task_blank_title_returns_422(client):
    response = client.post("/tasks", json={"title": "   "})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("Title is required and cannot be blank" in err["msg"] for err in detail)


def test_create_task_invalid_priority_returns_422(client):
    response = client.post("/tasks", json={"title": "Task", "priority": "Urgent"})
    assert response.status_code == 422


def test_create_task_overlong_title_returns_422(client):
    response = client.post("/tasks", json={"title": "x" * 201})
    assert response.status_code == 422


def test_create_task_title_at_200_chars_is_accepted(client):
    response = client.post("/tasks", json={"title": "x" * 200})
    assert response.status_code == 201
    assert response.json()["title"] == "x" * 200


def test_create_task_unknown_field_returns_422(client):
    response = client.post("/tasks", json={"title": "Task", "extra_field": "nope"})
    assert response.status_code == 422


# GET /tasks

def test_list_tasks_empty_returns_200_and_empty_list(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_list_tasks_filter_by_status_no_match_returns_200_and_empty_list(client, created_task):
    response = client.get("/tasks", params={"status": "Done"})
    assert response.status_code == 200
    assert response.json() == []


def test_list_tasks_filter_by_priority_returns_only_matches(client):
    client.post("/tasks", json={"title": "Low one", "priority": "Low"})
    client.post("/tasks", json={"title": "High one", "priority": "High"})

    response = client.get("/tasks", params={"priority": "High"})
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["title"] == "High one"
    assert body[0]["priority"] == "High"


# GET /tasks/{id}

def test_get_task_by_id_returns_task(client, created_task):
    response = client.get(f"/tasks/{created_task['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created_task["id"]


def test_get_task_by_id_not_found_returns_404_with_detail(client):
    response = client.get("/tasks/does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task with id does-not-exist not found"


# PATCH /tasks/{id}

def test_patch_partial_update_keeps_other_fields(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"description": "updated description"})
    assert response.status_code == 200
    body = response.json()
    assert body["description"] == "updated description"
    assert body["title"] == created_task["title"]
    assert body["status"] == created_task["status"]
    assert body["priority"] == created_task["priority"]


def test_patch_not_found_returns_404(client):
    response = client.patch("/tasks/does-not-exist", json={"description": "x"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Task with id does-not-exist not found"


def test_patch_explicit_null_title_returns_422_not_500(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"title": None})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("Title is required and cannot be blank" in err["msg"] for err in detail)


def test_patch_explicit_null_description_returns_422_not_500(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"description": None})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("Description cannot be set to null" in err["msg"] for err in detail)


def test_patch_explicit_null_status_returns_422_not_500(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"status": None})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("Status cannot be set to null" in err["msg"] for err in detail)


def test_patch_explicit_null_priority_returns_422_not_500(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"priority": None})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("Priority cannot be set to null" in err["msg"] for err in detail)


def test_patch_null_field_rejection_does_not_corrupt_task_or_board(client, created_task):
    task_id = created_task["id"]

    client.patch(f"/tasks/{task_id}", json={"title": None})

    # the rejected request must not have mutated the task or broken the list endpoint
    get_response = client.get(f"/tasks/{task_id}")
    assert get_response.status_code == 200
    assert get_response.json()["title"] == created_task["title"]

    list_response = client.get("/tasks")
    assert list_response.status_code == 200


def test_patch_empty_body_is_noop(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == created_task["title"]
    assert body["description"] == created_task["description"]
    assert body["status"] == created_task["status"]
    assert body["priority"] == created_task["priority"]
    assert body["updated_at"] == created_task["updated_at"]


def test_patch_null_assignee_and_due_date_are_allowed(client):
    create = client.post(
        "/tasks", json={"title": "Nullable fields", "assignee": "wassim", "due_date": "2026-01-01"}
    )
    task_id = create.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={"assignee": None, "due_date": None})
    assert response.status_code == 200
    assert response.json()["assignee"] is None
    assert response.json()["due_date"] is None


def test_patch_valid_transition_todo_to_inprogress_returns_200(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"status": "InProgress"})
    assert response.status_code == 200
    assert response.json()["status"] == "InProgress"


def test_patch_invalid_transition_todo_to_done_returns_422(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"status": "Done"})
    assert response.status_code == 422
    assert "Invalid status transition" in response.json()["detail"]


def test_patch_same_status_returns_422(client, created_task):
    response = client.patch(f"/tasks/{created_task['id']}", json={"status": created_task["status"]})
    assert response.status_code == 422
    assert "Invalid status transition" in response.json()["detail"]


def test_patch_invalid_transition_done_to_inprogress_returns_422(client, created_task):
    task_id = created_task["id"]
    client.patch(f"/tasks/{task_id}", json={"status": "InProgress"})
    client.patch(f"/tasks/{task_id}", json={"status": "Done"})

    response = client.patch(f"/tasks/{task_id}", json={"status": "InProgress"})
    assert response.status_code == 422
    assert "Invalid status transition" in response.json()["detail"]


# DELETE /tasks/{id}

def test_delete_existing_returns_204_no_body(client, created_task):
    response = client.delete(f"/tasks/{created_task['id']}")
    assert response.status_code == 204
    assert response.content == b""


def test_delete_missing_returns_404(client):
    response = client.delete("/tasks/does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task with id does-not-exist not found"
