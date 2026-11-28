"""Funções compartilhadas pelos recursos CRUD."""

from flask import request
from flask_restx import Namespace, reqparse
from marshmallow import Schema, ValidationError
from sqlalchemy.exc import IntegrityError

from ..extensions import db


class ConflitoError(Exception):
    """Violação de unicidade (registro duplicado)."""


class DadosInvalidosError(Exception):
    """Corpo da requisição não passou na validação.

    Não reutilizamos o ValidationError do marshmallow direto porque o flask-restx
    usa o atributo `.data` da exceção como resposta (e ali estão os dados enviados).
    """

    def __init__(self, erros: dict):
        super().__init__("Dados inválidos.")
        self.erros = erros


paginacao_parser = reqparse.RequestParser()
paginacao_parser.add_argument("page", type=int, default=1, location="args")
paginacao_parser.add_argument("per_page", type=int, default=20, location="args")


def ler_json(schema: Schema, *, partial: bool = False) -> dict:
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise DadosInvalidosError({"_corpo": ["Envie um objeto JSON no corpo da requisição."]})
    try:
        return schema.load(dados, partial=partial)
    except ValidationError as exc:
        raise DadosInvalidosError(exc.messages) from exc


def salvar(objeto=None) -> None:
    if objeto is not None:
        db.session.add(objeto)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflitoError("Registro duplicado ou viola uma restrição do banco.") from exc


def excluir(objeto) -> None:
    db.session.delete(objeto)
    db.session.commit()


def obter_ou_404(ns: Namespace, modelo, chave, nome: str):
    objeto = db.session.get(modelo, chave)
    if objeto is None:
        ns.abort(404, f"{nome} não encontrado(a).")
    return objeto


def paginar(query, schema: Schema) -> dict:
    args = paginacao_parser.parse_args()
    per_page = max(1, min(args["per_page"], 100))
    pagina = db.paginate(query, page=max(1, args["page"]), per_page=per_page, error_out=False)
    return {
        "itens": schema.dump(pagina.items, many=True),
        "pagina": pagina.page,
        "por_pagina": pagina.per_page,
        "total": pagina.total,
        "paginas": pagina.pages,
    }


def aplicar_filtros_localizacao(query, modelo):
    """Filtros opcionais ?estado=PB&cidade=João Pessoa&macro_regiao=..."""
    estado = request.args.get("estado")
    cidade = request.args.get("cidade")
    macro = request.args.get("macro_regiao")
    if estado:
        query = query.where(modelo.estado == estado.strip().upper())
    if cidade:
        query = query.where(modelo.cidade.ilike(cidade.strip()))
    if macro:
        query = query.where(modelo.macro_regiao.ilike(macro.strip()))
    return query
