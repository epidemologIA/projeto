from marshmallow import Schema, fields, pre_load, validate

from .validators import (
    normalizar_telefone,
    somente_digitos,
    validar_cnpj,
    validar_telefone,
    validar_uf,
)

_texto = validate.Length(min=1, max=120)


class _BaseSchema(Schema):
    @pre_load
    def _limpar_textos(self, data, **kwargs):
        if not isinstance(data, dict):
            return data
        limpo = {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}
        if isinstance(limpo.get("estado"), str):
            limpo["estado"] = limpo["estado"].upper()
        return limpo


class _LocalizacaoMixin(Schema):
    cidade = fields.String(required=True, validate=_texto)
    estado = fields.String(required=True, validate=validar_uf)
    macro_regiao = fields.String(allow_none=True, validate=validate.Length(max=120))


class UsuarioSchema(_LocalizacaoMixin, _BaseSchema):
    numero = fields.String(required=True, validate=validar_telefone)
    nome = fields.String(required=True, validate=_texto)
    criado_em = fields.DateTime(dump_only=True)
    atualizado_em = fields.DateTime(dump_only=True)

    @pre_load
    def _normalizar_numero(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("numero"), str):
            data["numero"] = normalizar_telefone(data["numero"])
        return data


class FarmaciaSchema(_LocalizacaoMixin, _BaseSchema):
    cnpj = fields.String(required=True, validate=validar_cnpj)
    nome = fields.String(required=True, validate=validate.Length(min=1, max=200))
    email = fields.Email(required=True, validate=validate.Length(max=254))
    criado_em = fields.DateTime(dump_only=True)
    atualizado_em = fields.DateTime(dump_only=True)

    @pre_load
    def _normalizar(self, data, **kwargs):
        if isinstance(data, dict):
            if isinstance(data.get("cnpj"), str):
                data["cnpj"] = somente_digitos(data["cnpj"])
            if isinstance(data.get("email"), str):
                data["email"] = data["email"].lower()
        return data


class _ItemSimplesSchema(_BaseSchema):
    id = fields.Integer(dump_only=True)


class MedicamentoSchema(_ItemSimplesSchema):
    nome = fields.String(required=True, validate=validate.Length(min=1, max=200))


class DoencaSchema(_ItemSimplesSchema):
    nome = fields.String(required=True, validate=_texto)


class MedicamentoDetalheSchema(MedicamentoSchema):
    doencas = fields.List(fields.Nested(DoencaSchema), dump_only=True)


class DoencaDetalheSchema(DoencaSchema):
    medicamentos = fields.List(fields.Nested(MedicamentoSchema), dump_only=True)
