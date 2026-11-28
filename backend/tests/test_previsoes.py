from app import previsoes


def test_previsao_municipio_e_estado(ml_client):
    r = ml_client.get("/api/previsoes/municipios/250400")
    assert r.status_code == 200, r.json
    assert r.json["semana"] == 202647
    assert len(r.json["serie"]) == 12 and len(r.json["previsao"]) == 4

    assert ml_client.get("/api/previsoes/municipios/250400?semana=202640").json["semana"] == 202640
    assert ml_client.get("/api/previsoes/estados/pb").json["codigo"] == "PB"


def test_previsao_erros(ml_client):
    assert ml_client.get("/api/previsoes/municipios/999999").status_code == 404
    assert ml_client.get("/api/previsoes/estados/XX").status_code == 404  # UF inválida
    r = ml_client.get("/api/previsoes/municipios/111111")
    assert r.status_code == 422
    assert "insuficientes" in r.json["message"]


def test_previsao_modelo_indisponivel(app, client, tmp_path):
    app.config["ML_DIR"] = str(tmp_path)  # pasta sem inference.py
    r = client.get("/api/previsoes/municipios/250400")
    assert r.status_code == 503
    assert "indisponível" in r.json["message"]
    previsoes._preditores.clear()


def test_busca_municipio_por_nome(ml_client):
    r = ml_client.get("/api/previsoes/municipios?nome=joao pessoa&uf=pb")
    assert r.json == [{"mun6": 250750, "nome": "João Pessoa", "uf": "PB"}]
    assert len(ml_client.get("/api/previsoes/municipios?nome=e").json) == 3
    assert ml_client.get("/api/previsoes/municipios").status_code == 400  # nome obrigatório


def test_normalizar_nome():
    assert previsoes.normalizar_nome("  Olho-d'Água  ") == "olho d agua"
