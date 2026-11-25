def login(client, password="desk-pass"):
    return client.post("/desk/login", data={"username": "maplebot", "password": password}, follow_redirects=True)


ENTRY = {"application_id": "MPL-260001", "customer_id": "C10001", "amount": "$120,000.00",
         "decision": "AutoApproved", "risk_score": "30", "notes": "robot"}


def test_login_required(client):
    r = client.get("/desk/entry", follow_redirects=True)
    assert 'id="btnLogin"' in r.text


def test_bad_password(client):
    assert 'id="loginError"' in login(client, "wrong").text


def test_entry_returns_confirmation_and_is_idempotent(client):
    assert 'id="homeHeader"' in login(client).text
    assert 'id="btnSave"' in client.get("/desk/entry").text
    first = client.post("/desk/entry", data=ENTRY).text
    assert 'id="confirmationNumber">LD-' in first
    conf = first.split('id="confirmationNumber">')[1][:9]
    again = client.post("/desk/entry", data=ENTRY).text
    assert 'id="noticeMessage"' in again and conf in again


def test_server_side_validation(client):
    login(client)
    r = client.post("/desk/entry", data={**ENTRY, "amount": "abc"})
    assert 'id="errorMessage"' in r.text


def test_desk_chaos(client):
    client.post("/admin/chaos", json={"desk_rate": 1}, headers={"X-API-Key": "test-admin"})
    login(client)
    assert 'id="systemError"' in client.get("/desk/entry").text
