"""Validações e normalizações de dados brasileiros (UF, CNPJ, WhatsApp)."""

import re

from marshmallow import ValidationError

UFS = frozenset(
    [
        "AC",
        "AL",
        "AP",
        "AM",
        "BA",
        "CE",
        "DF",
        "ES",
        "GO",
        "MA",
        "MT",
        "MS",
        "MG",
        "PA",
        "PB",
        "PR",
        "PE",
        "PI",
        "RJ",
        "RN",
        "RS",
        "RO",
        "RR",
        "SC",
        "SP",
        "SE",
        "TO",
    ]
)


def somente_digitos(valor: str) -> str:
    return re.sub(r"\D", "", valor or "")


def normalizar_telefone(valor: str) -> str:
    """Aceita '(83) 99999-0000', '+55 83 99999-0000' etc. e devolve '5583999990000'."""
    digitos = somente_digitos(valor)
    if len(digitos) in (10, 11):  # sem código do país
        digitos = "55" + digitos
    return digitos


def validar_telefone(valor: str) -> None:
    if not re.fullmatch(r"55[1-9]{2}\d{8,9}", valor):
        raise ValidationError("Número de WhatsApp inválido. Use DDD + número, ex.: 83999990000.")


def validar_uf(valor: str) -> None:
    if valor not in UFS:
        raise ValidationError(f"UF inválida: {valor!r}.")


def cnpj_valido(cnpj: str) -> bool:
    if len(cnpj) != 14 or not cnpj.isdigit() or len(set(cnpj)) == 1:
        return False

    def digito(base: str) -> str:
        pesos = list(range(len(base) - 7, 1, -1)) + list(range(9, 1, -1))
        resto = sum(int(d) * p for d, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    dv1 = digito(cnpj[:12])
    dv2 = digito(cnpj[:12] + dv1)
    return cnpj[12:] == dv1 + dv2


def validar_cnpj(valor: str) -> None:
    if not cnpj_valido(valor):
        raise ValidationError("CNPJ inválido.")
