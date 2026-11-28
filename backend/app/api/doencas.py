from flask_restx import Namespace, Resource, fields
from sqlalchemy import select

from ..models import Doenca, Medicamento
from ..schemas import DoencaDetalheSchema, DoencaSchema, MedicamentoSchema
from .common import excluir, ler_json, obter_ou_404, paginacao_parser, paginar, salvar

ns = Namespace("doencas", description="Doenças monitoradas e seus medicamentos associados")

doenca_doc = ns.model("Doenca", {"nome": fields.String(required=True, example="Dengue")})

schema = DoencaSchema()
schema_detalhe = DoencaDetalheSchema()
medicamento_schema = MedicamentoSchema()


@ns.route("")
class DoencaLista(Resource):
    @ns.expect(paginacao_parser)
    def get(self):
        """Lista doenças."""
        return paginar(select(Doenca).order_by(Doenca.nome), schema)

    @ns.expect(doenca_doc)
    def post(self):
        """Cadastra uma doença."""
        doenca = Doenca(**ler_json(schema))
        salvar(doenca)
        return schema.dump(doenca), 201


@ns.route("/<int:id>")
class DoencaItem(Resource):
    def get(self, id):
        """Consulta uma doença e os medicamentos associados."""
        return schema_detalhe.dump(obter_ou_404(ns, Doenca, id, "Doença"))

    @ns.expect(doenca_doc)
    def put(self, id):
        """Renomeia a doença."""
        doenca = obter_ou_404(ns, Doenca, id, "Doença")
        doenca.nome = ler_json(schema)["nome"]
        salvar()
        return schema.dump(doenca)

    patch = put

    def delete(self, id):
        """Remove a doença (e suas associações com medicamentos)."""
        excluir(obter_ou_404(ns, Doenca, id, "Doença"))
        return "", 204


@ns.route("/<int:id>/medicamentos")
class DoencaMedicamentos(Resource):
    def get(self, id):
        """Lista os medicamentos associados à doença."""
        doenca = obter_ou_404(ns, Doenca, id, "Doença")
        return medicamento_schema.dump(doenca.medicamentos, many=True)


@ns.route("/<int:id>/medicamentos/<int:medicamento_id>")
class DoencaMedicamentoItem(Resource):
    def put(self, id, medicamento_id):
        """Associa um medicamento à doença (idempotente)."""
        doenca = obter_ou_404(ns, Doenca, id, "Doença")
        medicamento = obter_ou_404(ns, Medicamento, medicamento_id, "Medicamento")
        if medicamento not in doenca.medicamentos:
            doenca.medicamentos.append(medicamento)
            salvar()
        return schema_detalhe.dump(doenca)

    def delete(self, id, medicamento_id):
        """Remove a associação entre a doença e o medicamento."""
        doenca = obter_ou_404(ns, Doenca, id, "Doença")
        medicamento = obter_ou_404(ns, Medicamento, medicamento_id, "Medicamento")
        if medicamento not in doenca.medicamentos:
            ns.abort(404, "Medicamento não está associado a esta doença.")
        doenca.medicamentos.remove(medicamento)
        salvar()
        return "", 204
