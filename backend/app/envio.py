"""Envio do relatório (PDF) por e-mail para as farmácias cadastradas.

Por padrão o envio é SIMULADO: o docker compose sobe o Mailpit, um servidor SMTP de testes que
guarda as mensagens sem entregá-las a ninguém (caixa de entrada em http://localhost:8025).
Para enviar de verdade, aponte MAIL_SERVER/MAIL_PORT/MAIL_USERNAME/MAIL_PASSWORD para um SMTP real.

O PDF enviado é o template do relatório preenchido com os dados de exemplo (exemplo.json) e a
identificação da farmácia — ainda não é a previsão do município dela.
"""

from __future__ import annotations

import copy
import json
import smtplib
import threading
from datetime import date
from email.message import EmailMessage
from pathlib import Path

from flask import Flask, current_app

from .relatorios import compilar_pdf, renderizar_tex

EXEMPLO = Path(__file__).parent / "relatorios" / "exemplo.json"


class ErroEnvio(RuntimeError):
    pass


def dados_exemplo(farmacia) -> dict:
    """Dados de exemplo do template com o nome, CNPJ e cidade da farmácia."""
    dados = copy.deepcopy(json.loads(EXEMPLO.read_text(encoding="utf-8")))
    dados["farmacia"] = {
        "nome": farmacia.nome,
        "cnpj": farmacia.cnpj,
        "cidade": farmacia.cidade,
        "estado": farmacia.estado,
    }
    dados["macro_regiao"] = farmacia.macro_regiao or None
    dados["emitido_em"] = date.today().isoformat()
    dados["resumo"] = (
        "RELATÓRIO DE EXEMPLO: este documento mostra o formato do relatório que a sua farmácia vai "
        "receber. Os números são ilustrativos e não representam a situação da sua região."
    )
    return dados


def montar_email(farmacia, pdf: bytes, remetente: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = (
        f"[epidemIA] Relatório de demanda (exemplo) — {farmacia.cidade}/{farmacia.estado}"
    )
    msg["From"] = remetente
    msg["To"] = farmacia.email
    msg.set_content(
        f"Olá, {farmacia.nome}!\n\n"
        "Obrigado por se cadastrar na epidemIA. Em anexo está um RELATÓRIO DE EXEMPLO, com o "
        "formato do relatório de demanda que a sua farmácia vai receber quando o sistema "
        f"identificar sinais de aumento de arboviroses em {farmacia.cidade}/{farmacia.estado}.\n\n"
        "Os números do exemplo são ilustrativos.\n\n"
        "— Equipe epidemIA\n"
    )
    msg.add_attachment(
        pdf,
        maintype="application",
        subtype="pdf",
        filename=f"relatorio-exemplo-{farmacia.cnpj}.pdf",
    )
    return msg


def enviar_relatorio_exemplo(farmacia, config: dict | None = None) -> str:
    """Gera o PDF de exemplo e envia para o e-mail da farmácia. Devolve o destinatário."""
    cfg = config or current_app.config
    pdf = compilar_pdf(renderizar_tex(dados_exemplo(farmacia)))
    msg = montar_email(farmacia, pdf, cfg["MAIL_FROM"])
    try:
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=20) as smtp:
            if cfg.get("MAIL_USE_TLS"):
                smtp.starttls()
            if cfg.get("MAIL_USERNAME"):
                smtp.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException) as exc:
        raise ErroEnvio(f"Falha ao enviar para {farmacia.email}: {exc}") from exc
    return farmacia.email


def enviar_em_segundo_plano(app: Flask, farmacia) -> None:
    """Envia sem segurar a resposta do cadastro (o PDF leva alguns segundos)."""
    copia = type("FarmaciaEnvio", (), {
        c: getattr(farmacia, c) for c in ("nome", "cnpj", "email", "cidade", "estado", "macro_regiao")
    })()  # fmt: skip

    def tarefa():
        with app.app_context():
            try:
                enviar_relatorio_exemplo(copia)
                app.logger.warning("Relatório de exemplo enviado para %s", copia.email)
            except Exception as exc:  # noqa: BLE001 — a thread não pode morrer calada
                app.logger.error("Envio do relatório de exemplo falhou: %s", exc)

    threading.Thread(target=tarefa, name="envio-relatorio", daemon=True).start()
