from sqlalchemy import event


def test_create_and_list(client):
    res = client.post("/tasks", json={"title": "테스트 할 일", "tags": ["개인", "긴급"]})
    assert res.status_code == 201
    body = res.json()
    assert body["title"] == "테스트 할 일"
    assert {t["name"] for t in body["tags"]} == {"개인", "긴급"}

    res = client.get("/tasks")
    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) == 1
    assert tasks[0]["tags"]


def test_list_tasks_query_count_is_constant(client, db_session):
    # selectinload가 빠지면 할 일 개수만큼 태그 쿼리가 늘어나(N+1) 실패합니다.
    for i in range(10):
        client.post("/tasks", json={"title": f"t{i}", "tags": [f"tag{i}", "공통"]})

    engine = db_session.get_bind()
    count = 0

    def on_execute(*args):
        nonlocal count
        count += 1

    event.listen(engine, "before_cursor_execute", on_execute)
    try:
        res = client.get("/tasks")
    finally:
        event.remove(engine, "before_cursor_execute", on_execute)

    assert res.status_code == 200
    assert len(res.json()) == 10
    assert all(len(t["tags"]) == 2 for t in res.json())
    assert count <= 2
