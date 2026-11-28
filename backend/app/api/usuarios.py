from flask_restx import Namespace, Resource, fields
from sqlalchemy import select

from ..models import Usuario
from ..schemas import UsuarioSchema
from ..validators import normalizar_telefone
from .common import (
    aplicar_filtros_localizacao,
    excluir,
    ler_json,
    obter_ou_404,
    paginacao_parser,
    paginar,
    salvar,
)

ns = Namespace("usuarios", description="Pessoas cadastradas para alertas via WhatsApp")

usuario_doc = ns.model(
    "Usuario",
    {
        "numero": fields.String(required=True, example="83999990000"),
        "nome": fields.String(required=True, example="Maria Silva"),
        "cidade": fields.String(required=True, example="João Pessoa"),
        "estado": fields.String(required=True, example="PB"),
        "macro_regiao": fields.String(example="1ª Macrorregião"),
    },
)

schema = UsuarioSchema()
schema_atualizacao = UsuarioSchema(exclude=("numero",))

filtros = paginacao_parser.copy()
for campo in ("estado", "cidade", "macro_regiao"):
    filtros.add_argument(campo, location="args")


@ns.route("")
class UsuarioLista(Resource):
    @ns.expect(filtros)
    def get(self):
        """Lista usuários (paginado, com filtros por localização)."""
        query = aplicar_filtros_localizacao(select(Usuario), Usuario).order_by(Usuario.nome)
        return paginar(query, schema)

    @ns.expect(usuario_doc)
    def post(self):
        """Cadastra um usuário."""
        dados = ler_json(schema)
        usuario = Usuario(**dados)
        salvar(usuario)
        return schema.dump(usuario), 201


@ns.route("/<string:numero>")
@ns.param("numero", "Número de WhatsApp (com ou sem 55)")
class UsuarioItem(Resource):
    def _buscar(self, numero):
        return obter_ou_404(ns, Usuario, normalizar_telefone(numero), "Usuário")

    def get(self, numero):
        """Consulta um usuário."""
        return schema.dump(self._buscar(numero))

    @ns.expect(usuario_doc)
    def put(self, numero):
        """Substitui os dados do usuário (o número não muda)."""
        return self._atualizar(numero, partial=False)

    @ns.expect(usuario_doc)
    def patch(self, numero):
        """Atualiza parcialmente o usuário."""
        return self._atualizar(numero, partial=True)

    def delete(self, numero):
        """Remove o usuário (descadastro)."""
        excluir(self._buscar(numero))
        return "", 204

    def _atualizar(self, numero, partial):
        usuario = self._buscar(numero)
        for campo, valor in ler_json(schema_atualizacao, partial=partial).items():
            setattr(usuario, campo, valor)
        salvar()
        return schema.dump(usuario)
