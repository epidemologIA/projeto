from flask import request
from flask_restx import Namespace, Resource, fields
from sqlalchemy import select

from ..models import Medicamento
from ..schemas import MedicamentoDetalheSchema, MedicamentoSchema
from .common import excluir, ler_json, obter_ou_404, paginacao_parser, paginar, salvar

ns = Namespace("medicamentos", description="Medicamentos monitorados")

medicamento_doc = ns.model(
    "Medicamento", {"nome": fields.String(required=True, example="Paracetamol")}
)

schema = MedicamentoSchema()
schema_detalhe = MedicamentoDetalheSchema()

filtros = paginacao_parser.copy()
filtros.add_argument("nome", location="args", help="Busca parcial pelo nome")


@ns.route("")
class MedicamentoLista(Resource):
    @ns.expect(filtros)
    def get(self):
        """Lista medicamentos."""
        query = select(Medicamento).order_by(Medicamento.nome)
        if nome := request.args.get("nome"):
            query = query.where(Medicamento.nome.ilike(f"%{nome.strip()}%"))
        return paginar(query, schema)

    @ns.expect(medicamento_doc)
    def post(self):
        """Cadastra um medicamento."""
        medicamento = Medicamento(**ler_json(schema))
        salvar(medicamento)
        return schema.dump(medicamento), 201


@ns.route("/<int:id>")
class MedicamentoItem(Resource):
    def get(self, id):
        """Consulta um medicamento e as doenças associadas."""
        return schema_detalhe.dump(obter_ou_404(ns, Medicamento, id, "Medicamento"))

    @ns.expect(medicamento_doc)
    def put(self, id):
        """Renomeia o medicamento."""
        medicamento = obter_ou_404(ns, Medicamento, id, "Medicamento")
        medicamento.nome = ler_json(schema)["nome"]
        salvar()
        return schema.dump(medicamento)

    patch = put

    def delete(self, id):
        """Remove o medicamento (e suas associações com doenças)."""
        excluir(obter_ou_404(ns, Medicamento, id, "Medicamento"))
        return "", 204
