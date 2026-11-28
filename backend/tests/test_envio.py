from typing import ClassVar

import pytest

from app import envio
from app.envio import dados_exemplo

FARMACIA = {
    "cnpj": "11.222.333/0001-81",
    "nome": "Farmácia Teste & Cia",
    "email": "compras@farmaciateste.com.br",
    "cidade": "Campina Grande",
    "estado": "PB",
}


class SMTPFalso:
    enviados: ClassVar[list] = []

    def __init__(self, host, port, timeout=None):
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def send_message(self, msg):
        SMTPFalso.enviados.append(msg)


@pytest.fixture
def smtp(monkeypatch):
    SMTPFalso.enviados = []
    monkeypatch.setattr(envio.smtplib, "SMTP", SMTPFalso)
    monkeypatch.setattr(envio, "compilar_pdf", lambda tex: b"%PDF-1.4 exemplo")
    return SMTPFalso


def test_dados_exemplo_usam_a_farmacia():
    f = type("F", (), {**FARMACIA, "cnpj": "11222333000181", "macro_regiao": None})()
    d = dados_exemplo(f)
    assert d["farmacia"] == {
        "nome": "Farmácia Teste & Cia", "cnpj": "11222333000181",
        "cidade": "Campina Grande", "estado": "PB",
    }  # fmt: skip
    assert d["resumo"].startswith("RELATÓRIO DE EXEMPLO")


def test_envia_relatorio_para_email_da_farmacia(client, smtp):
    assert client.post("/api/farmacias", json=FARMACIA).status_code == 201
    r = client.post("/api/relatorios/envios/11222333000181")
    assert r.status_code == 200, r.json
    assert r.json == {"enviado_para": "compras@farmaciateste.com.br", "tipo": "exemplo"}
    (msg,) = smtp.enviados
    assert msg["To"] == "compras@farmaciateste.com.br"
    assert "exemplo" in msg["Subject"].lower()
    anexo = next(msg.iter_attachments())
    assert anexo.get_content_type() == "application/pdf"
    assert anexo.get_content().startswith(b"%PDF")


def test_envio_para_farmacia_inexistente(client, smtp):
    assert client.post("/api/relatorios/envios/11222333000181").status_code == 404
    assert smtp.enviados == []
