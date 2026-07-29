def test_create_task_with_seed_comments_assigns_sequential_ids(client):
    response = client.post(
        "/tasks",
        json={"title": "Task with comments", "comments": [{"text": "first"}, {"text": "second"}]},
    )
    assert response.status_code == 201
    body = response.json()
    assert [c["id"] for c in body["comments"]] == [1, 2]
    assert [c["text"] for c in body["comments"]] == ["first", "second"]
    assert body["comments_count"] == 2


def test_add_comment_returns_201_and_appends(client, created_task):
    task_id = created_task["id"]
    response = client.post(f"/tasks/{task_id}/comments", json={"text": "  hello  "})
    assert response.status_code == 201
    body = response.json()
    assert body["comments"][-1]["text"] == "hello"
    assert body["comments_count"] == 1


def test_add_blank_comment_returns_422(client, created_task):
    task_id = created_task["id"]
    response = client.post(f"/tasks/{task_id}/comments", json={"text": "   "})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("Comment text is required and cannot be blank" in err["msg"] for err in detail)


def test_add_comment_to_missing_task_returns_404(client):
    response = client.post("/tasks/does-not-exist/comments", json={"text": "hi"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Task with id does-not-exist not found"


def test_delete_comment_removes_it_and_keeps_order(client, created_task):
    task_id = created_task["id"]
    client.post(f"/tasks/{task_id}/comments", json={"text": "one"})
    client.post(f"/tasks/{task_id}/comments", json={"text": "two"})
    client.post(f"/tasks/{task_id}/comments", json={"text": "three"})

    response = client.delete(f"/tasks/{task_id}/comments/2")
    assert response.status_code == 200
    remaining = response.json()["comments"]
    assert [c["id"] for c in remaining] == [1, 3]
    assert [c["text"] for c in remaining] == ["one", "three"]


def test_delete_missing_comment_returns_404(client, created_task):
    task_id = created_task["id"]
    response = client.delete(f"/tasks/{task_id}/comments/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Comment with id 999 not found"


def test_delete_comment_on_missing_task_returns_404(client):
    response = client.delete("/tasks/does-not-exist/comments/1")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task with id does-not-exist not found"
