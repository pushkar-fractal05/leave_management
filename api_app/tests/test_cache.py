def test_cache_is_invalidated_after_create(client, tokens):
    headers = {"Authorization": f"Bearer {tokens['employee']}"}
    first = client.get("/api/leaves", headers=headers)
    assert first.get_json()["source"] == "database"
    second = client.get("/api/leaves", headers=headers)
    assert second.get_json()["source"] == "cache"
    created = client.post("/api/leaves", headers=headers, json={"leave_type":"Sick","start_date":"2027-04-01","end_date":"2027-04-01","reason":"Appointment"})
    assert created.status_code == 201
    refreshed = client.get("/api/leaves", headers=headers)
    assert refreshed.get_json()["source"] == "database"
    assert len(refreshed.get_json()["items"]) == 1
