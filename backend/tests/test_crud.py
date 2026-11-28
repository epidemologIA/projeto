from app.validators import cnpj_valido

USUARIO = {
    "numero": "(83) 99999-0000",
    "nome": "Maria Silva",
    "cidade": "João Pessoa",
    "estado": "pb",
    "macro_regiao": "1ª Macrorregião",
}

FARMACIA = {
    "cnpj": "11.222.333/0001-81",
    "nome": "Farmácia Central",
    "email": "Contato@FarmaciaCentral.com.br",
    "cidade": "Campina Grande",
    "estado": "PB",
}


# ---------- Usuários ----------


def test_usuario_crud_completo(client):
    r = client.post("/api/usuarios", json=USUARIO)
    assert r.status_code == 201, r.json
    assert r.json["numero"] == "5583999990000"
    assert r.json["estado"] == "PB"

    assert client.get("/api/usuarios/83999990000").json["nome"] == "Maria Silva"

    r = client.patch("/api/usuarios/5583999990000", json={"cidade": "Cabedelo"})
    assert r.status_code == 200
    assert r.json["cidade"] == "Cabedelo"
    assert r.json["nome"] == "Maria Silva"

    r = client.put("/api/usuarios/5583999990000", json={"nome": "Maria"})
    assert r.status_code == 400  # PUT exige todos os campos

    assert client.delete("/api/usuarios/5583999990000").status_code == 204
    assert client.get("/api/usuarios/5583999990000").status_code == 404


def test_usuario_duplicado_e_invalido(client):
    assert client.post("/api/usuarios", json=USUARIO).status_code == 201
    assert client.post("/api/usuarios", json=USUARIO).status_code == 409

    r = client.post("/api/usuarios", json={**USUARIO, "numero": "123", "estado": "XX"})
    assert r.status_code == 400
    assert set(r.json["errors"]) == {"numero", "estado"}

    assert client.post("/api/usuarios", data="nada").status_code == 400


def test_usuario_lista_filtros_paginacao(client):
    for i, uf in enumerate(["PB", "PB", "PE"]):
        client.post("/api/usuarios", json={**USUARIO, "numero": f"8399999000{i}", "estado": uf})

    r = client.get("/api/usuarios?estado=pb")
    assert r.json["total"] == 2

    r = client.get("/api/usuarios?per_page=1&page=2")
    assert r.json["total"] == 3
    assert len(r.json["itens"]) == 1
    assert r.json["paginas"] == 3


# ---------- Farmácias ----------


def test_farmacia_crud_completo(client):
    r = client.post("/api/farmacias", json=FARMACIA)
    assert r.status_code == 201, r.json
    assert r.json["cnpj"] == "11222333000181"
    assert r.json["email"] == "contato@farmaciacentral.com.br"

    assert client.get("/api/farmacias/11.222.333/0001-81").status_code == 200

    r = client.patch("/api/farmacias/11222333000181", json={"nome": "Drogaria Central"})
    assert r.json["nome"] == "Drogaria Central"

    assert client.delete("/api/farmacias/11222333000181").status_code == 204
    assert client.get("/api/farmacias/11222333000181").status_code == 404


def test_farmacia_cnpj_e_email_invalidos(client):
    r = client.post("/api/farmacias", json={**FARMACIA, "cnpj": "11222333000182", "email": "x"})
    assert r.status_code == 400
    assert set(r.json["errors"]) == {"cnpj", "email"}


def test_validador_cnpj():
    assert cnpj_valido("11222333000181")
    assert cnpj_valido("11444777000161")
    assert not cnpj_valido("11111111111111")
    assert not cnpj_valido("1122233300018")


# ---------- Doenças, medicamentos e associação ----------


def test_doenca_medicamento_associacao(client):
    dengue = client.post("/api/doencas", json={"nome": "Dengue"}).json
    para = client.post("/api/medicamentos", json={"nome": "Paracetamol"}).json
    repel = client.post("/api/medicamentos", json={"nome": "Repelente"}).json

    url = f"/api/doencas/{dengue['id']}/medicamentos"
    assert client.put(f"{url}/{para['id']}").status_code == 200
    r = client.put(f"{url}/{repel['id']}")
    r = client.put(f"{url}/{repel['id']}")  # idempotente
    assert [m["nome"] for m in r.json["medicamentos"]] == ["Paracetamol", "Repelente"]

    r = client.get(f"/api/medicamentos/{para['id']}")
    assert [d["nome"] for d in r.json["doencas"]] == ["Dengue"]

    assert client.delete(f"{url}/{para['id']}").status_code == 204
    assert client.delete(f"{url}/{para['id']}").status_code == 404
    assert [m["nome"] for m in client.get(url).json] == ["Repelente"]

    # excluir o medicamento remove a associação
    assert client.delete(f"/api/medicamentos/{repel['id']}").status_code == 204
    assert client.get(url).json == []


def test_doenca_e_medicamento_crud(client):
    d = client.post("/api/doencas", json={"nome": "Zika"}).json
    assert client.post("/api/doencas", json={"nome": "Zika"}).status_code == 409
    assert client.put(f"/api/doencas/{d['id']}", json={"nome": "Zika vírus"}).json["nome"] == (
        "Zika vírus"
    )
    assert client.get("/api/doencas").json["total"] == 1
    assert client.delete(f"/api/doencas/{d['id']}").status_code == 204
    assert client.get(f"/api/doencas/{d['id']}").status_code == 404

    m = client.post("/api/medicamentos", json={"nome": "Dipirona"}).json
    assert client.get("/api/medicamentos?nome=dip").json["total"] == 1
    assert client.patch(f"/api/medicamentos/{m['id']}", json={"nome": ""}).status_code == 400
    assert client.put("/api/medicamentos/999", json={"nome": "X"}).status_code == 404


def test_swagger_disponivel(client):
    assert client.get("/api/swagger.json").status_code == 200
    assert client.get("/health").json == {"status": "ok"}
