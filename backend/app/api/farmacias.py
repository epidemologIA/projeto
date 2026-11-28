from flask import current_app
from flask_restx import Namespace, Resource, fields
from sqlalchemy import select

from ..envio import enviar_em_segundo_plano
from ..models import Farmacia
from ..schemas import FarmaciaSchema
from ..validators import somente_digitos
from .common import (
    aplicar_filtros_localizacao,
    excluir,
    ler_json,
    obter_ou_404,
    paginacao_parser,
    paginar,
    salvar,
)

ns = Namespace("farmacias", description="Farmácias cadastradas para relatórios de demanda")

farmacia_doc = ns.model(
    "Farmacia",
    {
        "cnpj": fields.String(required=True, example="11.222.333/0001-81"),
        "nome": fields.String(required=True, example="Farmácia Central"),
        "email": fields.String(required=True, example="contato@farmaciacentral.com.br"),
        "cidade": fields.String(required=True, example="Campina Grande"),
        "estado": fields.String(required=True, example="PB"),
        "macro_regiao": fields.String(example="2ª Macrorregião"),
    },
)

schema = FarmaciaSchema()
schema_atualizacao = FarmaciaSchema(exclude=("cnpj",))

filtros = paginacao_parser.copy()
for campo in ("estado", "cidade", "macro_regiao"):
    filtros.add_argument(campo, location="args")


@ns.route("")
class FarmaciaLista(Resource):
    @ns.expect(filtros)
    def get(self):
        """Lista farmácias (paginado, com filtros por localização)."""
        query = aplicar_filtros_localizacao(select(Farmacia), Farmacia).order_by(Farmacia.nome)
        return paginar(query, schema)

    @ns.expect(farmacia_doc)
    def post(self):
        """Cadastra uma farmácia e envia o relatório de exemplo para o e-mail dela."""
        farmacia = Farmacia(**ler_json(schema))
        salvar(farmacia)
        if current_app.config.get("ENVIAR_RELATORIO_NO_CADASTRO"):
            enviar_em_segundo_plano(current_app._get_current_object(), farmacia)
        return schema.dump(farmacia), 201


@ns.route("/<path:cnpj>")
@ns.param("cnpj", "CNPJ (com ou sem pontuação)")
class FarmaciaItem(Resource):
    def _buscar(self, cnpj):
        return obter_ou_404(ns, Farmacia, somente_digitos(cnpj), "Farmácia")

    def get(self, cnpj):
        """Consulta uma farmácia."""
        return schema.dump(self._buscar(cnpj))

    @ns.expect(farmacia_doc)
    def put(self, cnpj):
        """Substitui os dados da farmácia (o CNPJ não muda)."""
        return self._atualizar(cnpj, partial=False)

    @ns.expect(farmacia_doc)
    def patch(self, cnpj):
        """Atualiza parcialmente a farmácia."""
        return self._atualizar(cnpj, partial=True)

    def delete(self, cnpj):
        """Remove a farmácia."""
        excluir(self._buscar(cnpj))
        return "", 204

    def _atualizar(self, cnpj, partial):
        farmacia = self._buscar(cnpj)
        for campo, valor in ler_json(schema_atualizacao, partial=partial).items():
            setattr(farmacia, campo, valor)
        salvar()
        return schema.dump(farmacia)
