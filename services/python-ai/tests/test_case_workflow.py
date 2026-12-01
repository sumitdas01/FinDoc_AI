def test_create_and_list_cases(client):
    # Create tenant
    tenant_resp = client.post("/api/v1/cases/tenants", json={
        "name": "Acme Corp Financial",
        "slug": "acme-corp"
    })
    assert tenant_resp.status_code == 201
    tenant_id = tenant_resp.json()["id"]

    # Create Case
    case_resp = client.post("/api/v1/cases", json={
        "tenant_id": tenant_id,
        "title": "Vertex Technologies Q3 Invoicing Review",
        "description": "Investigate unit price differences on compute server procurement",
        "created_by": "lead_analyst@acme.com"
    })
    assert case_resp.status_code == 201
    case_data = case_resp.json()
    assert case_data["case_number"].startswith("CASE-")
    assert case_data["status"] == "OPEN"
    case_id = case_data["id"]

    # Fetch Case by ID
    get_resp = client.get(f"/api/v1/cases/{case_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == case_id

    # List Cases
    list_resp = client.get(f"/api/v1/cases?tenant_id={tenant_id}")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1
