"""Contrato dos dados que o modelo envia para gerar o relatório da farmácia."""

from marshmallow import Schema, fields, validate

NIVEIS = ("baixo", "estavel", "atencao", "alerta", "surto")
PRIORIDADES = ("alta", "media", "baixa")


class _FarmaciaSchema(Schema):
    nome = fields.String(required=True)
    cnpj = fields.String(required=True)
    cidade = fields.String(required=True)
    estado = fields.String(required=True, validate=validate.Length(equal=2))


class _PontoSerieSchema(Schema):
    semana = fields.Integer(required=True, validate=validate.Range(1, 53))
    valor = fields.Float(required=True)
    media = fields.Float(required=True)  # média histórica da mesma semana


class _PontoPrevisaoSchema(_PontoSerieSchema):
    inferior = fields.Float(required=True)  # limite inferior do intervalo de previsão
    superior = fields.Float(required=True)


class _DoencaSchema(Schema):
    nome = fields.String(required=True)
    variacao = fields.Float(required=True)  # % vs. média histórica
    nivel = fields.String(required=True, validate=validate.OneOf(NIVEIS))


class _BuscaSchema(Schema):
    termo = fields.String(required=True)
    indice = fields.Integer(required=True, validate=validate.Range(0, 100))  # Google Trends
    variacao = fields.Float(required=True)  # % nas últimas 4 semanas


class _VendaSchema(Schema):
    categoria = fields.String(required=True)
    # None = sem dado de comparação (o SNGPC é mensal e tem lacunas)
    variacao_semana = fields.Float(required=True, allow_none=True)  # vs. período anterior
    variacao_ano = fields.Float(required=True, allow_none=True)  # vs. mesmo período do ano anterior


class _ClimaSchema(Schema):
    temperatura_media = fields.Float(required=True)
    temperatura_normal = fields.Float(required=True)
    chuva_mm = fields.Float(required=True)
    chuva_normal_mm = fields.Float(required=True)
    umidade = fields.Float(required=True)
    umidade_normal = fields.Float(required=True)


class _HistoricoSchema(Schema):
    ano = fields.Integer(required=True)
    casos = fields.Integer(required=True)  # notificações no mesmo período (SINAN)
    variacao = fields.Float(required=True, allow_none=True)  # % vs. média dos anos anteriores


class _RecomendacaoSchema(Schema):
    produto = fields.String(required=True)
    variacao_demanda = fields.Float(required=True)
    sugestao = fields.String(required=True)
    prioridade = fields.String(required=True, validate=validate.OneOf(PRIORIDADES))


class RelatorioFarmaciaSchema(Schema):
    farmacia = fields.Nested(_FarmaciaSchema, required=True)
    macro_regiao = fields.String(load_default=None, allow_none=True)
    semana = fields.Integer(required=True, validate=validate.Range(1, 53))
    ano = fields.Integer(required=True)
    emitido_em = fields.Date(required=True)
    doenca_principal = fields.String(required=True)
    nivel_alerta = fields.String(required=True, validate=validate.OneOf(NIVEIS))
    confianca = fields.Float(required=True, validate=validate.Range(0, 1))
    resumo = fields.String(required=True)
    serie = fields.List(
        fields.Nested(_PontoSerieSchema), required=True, validate=validate.Length(min=2)
    )
    previsao = fields.List(
        fields.Nested(_PontoPrevisaoSchema), required=True, validate=validate.Length(min=1)
    )
    doencas = fields.List(fields.Nested(_DoencaSchema), load_default=list)
    buscas = fields.List(fields.Nested(_BuscaSchema), load_default=list)
    vendas = fields.List(fields.Nested(_VendaSchema), load_default=list)
    clima = fields.Nested(_ClimaSchema, load_default=None, allow_none=True)
    historico = fields.List(fields.Nested(_HistoricoSchema), load_default=list)
    recomendacoes = fields.List(fields.Nested(_RecomendacaoSchema), load_default=list)
