from flask import Response, request
from flask_restx import Namespace, Resource, reqparse
from marshmallow import ValidationError

from ..envio import ErroEnvio, enviar_relatorio_exemplo
from ..models import Farmacia
from ..previsoes import mun6_de
from ..relatorios import ErroCompilacao, compilar_pdf, renderizar_tex
from ..relatorios.montagem import montar_relatorio
from ..relatorios.schemas import RelatorioFarmaciaSchema
from ..validators import somente_digitos
from .common import ler_json, obter_ou_404
from .previsoes import prever

ns = Namespace("relatorios", description="Relatórios de demanda para farmácias (JSON e PDF)")

schema = RelatorioFarmaciaSchema()

relatorio_parser = reqparse.RequestParser()
relatorio_parser.add_argument("semana", type=int, location="args", help="YYYYWW (padrão: a última)")
relatorio_parser.add_argument("formato", choices=("json", "pdf"), default="json", location="args")


def _pdf(dados: dict, nome: str) -> Response:
    # shortcut: compila na própria requisição (segundos a minutos); mover para fila se houver volume.
    try:
        pdf = compilar_pdf(renderizar_tex(dados))
    except ErroCompilacao as exc:
        ns.abort(503, f"Não foi possível gerar o PDF: {exc}")
    return Response(
        pdf,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nome}"'},
    )


@ns.route("/farmacias/<path:cnpj>")
@ns.param("cnpj", "CNPJ da farmácia cadastrada; termine com .pdf (ou use ?formato=pdf) para o PDF")
class RelatorioFarmacia(Resource):
    @ns.expect(relatorio_parser)
    def get(self, cnpj):
        """Relatório da farmácia a partir da previsão do município dela (JSON ou PDF)."""
        args = relatorio_parser.parse_args()
        formato = args["formato"]
        if cnpj.endswith(".pdf"):
            cnpj, formato = cnpj.removesuffix(".pdf"), "pdf"
        farmacia = obter_ou_404(ns, Farmacia, somente_digitos(cnpj), "Farmácia")

        mun6 = mun6_de(farmacia.cidade, farmacia.estado)
        if mun6 is None:
            ns.abort(404, f"Município {farmacia.cidade}/{farmacia.estado} não encontrado no IBGE.")
        dados = montar_relatorio(farmacia, prever("mun", mun6, args["semana"]))
        try:
            schema.load(dados)
        except ValidationError as exc:
            erro = "Dados do modelo insuficientes para o relatório."
            return {"message": erro, "errors": exc.messages}, 422

        if formato == "pdf":
            return _pdf(dados, f"relatorio-{farmacia.cnpj}-{dados['ano']}SE{dados['semana']}.pdf")
        return dados


@ns.route("/envios/<string:cnpj>")
@ns.param("cnpj", "CNPJ da farmácia cadastrada (com ou sem pontuação)")
class EnvioRelatorio(Resource):
    def post(self, cnpj):
        """Envia o relatório de EXEMPLO (template) para o e-mail da farmácia.

        Com a configuração padrão o envio é simulado (Mailpit): a mensagem fica na caixa de
        testes em http://localhost:8025 e não é entregue a ninguém.
        """
        farmacia = obter_ou_404(ns, Farmacia, somente_digitos(cnpj), "Farmácia")
        try:
            destino = enviar_relatorio_exemplo(farmacia)
        except ErroCompilacao as exc:
            ns.abort(503, f"Não foi possível gerar o PDF: {exc}")
        except ErroEnvio as exc:
            ns.abort(502, str(exc))
        return {"enviado_para": destino, "tipo": "exemplo"}


@ns.route("/pdf")
class RelatorioPdf(Resource):
    def post(self):
        """Gera o PDF a partir de um relatório JSON completo (pré-visualização no frontend)."""
        ler_json(schema)  # valida; 400 se inválido
        return _pdf(request.get_json(), "relatorio.pdf")
