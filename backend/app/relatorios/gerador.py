"""Gera o relatório de demanda (LaTeX → PDF) a partir dos dados enviados pelo modelo.

Uso:
    tex = renderizar_tex(dados)            # dados = dict no formato de exemplo.json
    pdf = compilar_pdf(tex, motor="auto")  # bytes do PDF

Motores de compilação:
    tectonic  — local, baixa os pacotes sob demanda (recomendado no Docker)
    latexmk   — local, TeX Live instalado
    olcli     — remoto, no Overleaf (npm i -g @aloth/olcli). Requer OVERLEAF_SESSION
                (cookie de sessão) e OLCLI_PROJETO (nome ou ID de um projeto já criado).
    auto      — o primeiro disponível entre tectonic, latexmk e olcli
"""

from __future__ import annotations

import hashlib
import math
import os
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from .schemas import RelatorioFarmaciaSchema

PASTA_TEMPLATES = Path(__file__).parent / "templates"
PASTA_IMAGENS = Path(__file__).parent / "imagens"  # logos usadas pelo template
TEMPLATE = "relatorio_farmacia.tex.j2"

CONTATO = {
    "site": os.getenv("EPIDEMIA_SITE", "epidemia.app.br"),
    "email": os.getenv("EPIDEMIA_EMAIL", "contato@epidemia.app.br"),
    "whatsapp": os.getenv("EPIDEMIA_WHATSAPP", "(83) 0000-0000"),
}

# nível: (rótulo, cor de fundo, cor do texto no selo, cor como texto sobre fundo claro)
NIVEIS = {
    "baixo": ("Baixo", "nivelbaixo", "nivelalerta", "textobaixo"),
    "estavel": ("Estável", "nivelestavel", "nivelalerta", "textoestavel"),
    "atencao": ("Atenção", "nivelatencao", "white", "textoatencao"),
    "alerta": ("Alerta", "nivelalerta", "white", "textoalerta"),
    "surto": ("Surto", "nivelsurto", "white", "textosurto"),
}
PRIORIDADES = {
    "alta": ("Alta", "nivelsurto", "white"),
    "media": ("Média", "nivelatencao", "white"),
    "baixa": ("Baixa", "nivelbaixo", "nivelalerta"),
}


class ErroCompilacao(RuntimeError):
    def __init__(self, mensagem: str, log: str = ""):
        super().__init__(mensagem)
        self.log = log


# --------------------------------------------------------------------------- LaTeX


class Latex(str):
    """Texto que já é LaTeX válido e não deve ser escapado."""


_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "<": r"\textless{}",
    ">": r"\textgreater{}",
}
_RE_ESCAPE = re.compile("|".join(re.escape(c) for c in _ESCAPES))


def escapar(texto: str) -> Latex:
    return Latex(_RE_ESCAPE.sub(lambda m: _ESCAPES[m.group()], str(texto)))


def _finalizar(valor):
    if valor is None:
        return ""
    if isinstance(valor, Latex):
        return valor
    if isinstance(valor, str):
        return escapar(valor)
    return valor


def _num(v: float, casas: int = 1) -> Latex:
    s = f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return Latex(s)


def _inteiro(v: float) -> Latex:
    return _num(v, 0)


def _pct(v: float, colorir: bool = True) -> Latex:
    s = f"{'+' if v > 0 else ''}{_num(v, 0)}\\%"
    if not colorir or abs(v) < 5:
        return Latex(s)
    return Latex(rf"\textcolor{{{'sobe' if v > 0 else 'desce'}}}{{\bfseries {s}}}")


def _delta(v: float, unidade: str = "", casas: int = 1) -> Latex:
    return Latex(f"{'+' if v > 0 else ''}{_num(v, casas)}{escapar(unidade)}")


def _data(d: date) -> Latex:
    return Latex(d.strftime("%d/%m/%Y"))


def _cnpj(c: str) -> Latex:
    d = re.sub(r"\D", "", c)
    if len(d) != 14:
        return escapar(c)
    return Latex(rf"\mbox{{{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}}}")  # não quebra a linha


def _selo_nivel(n: str) -> Latex:
    rotulo, fundo, texto, _ = NIVEIS[n]
    return Latex(rf"\selo{{{fundo}}}{{{texto}}}{{{rotulo}}}")


def _selo_prioridade(p: str) -> Latex:
    rotulo, fundo, texto = PRIORIDADES[p]
    return Latex(rf"\selo{{{fundo}}}{{{texto}}}{{{rotulo}}}")


def _ambiente() -> Environment:
    env = Environment(
        loader=FileSystemLoader(PASTA_TEMPLATES),
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
        finalize=_finalizar,
        undefined=StrictUndefined,
    )
    env.filters.update(
        num=_num,
        inteiro=_inteiro,
        pct=_pct,
        delta=_delta,
        data=_data,
        cnpj=_cnpj,
        selo_nivel=_selo_nivel,
        selo_prioridade=_selo_prioridade,
    )
    return env


# ------------------------------------------------------------------ cálculos


def _grafico(serie: list[dict], previsao: list[dict], largura=15.9, altura=6.0) -> dict:
    """Coordenadas TikZ (em cm) do gráfico observado + previsto."""
    pontos = serie + previsao
    n = len(pontos)
    vmax = max(max(p["valor"], p["media"], p.get("superior", 0)) for p in pontos)
    passo = _passo_eixo(vmax)
    topo = max(math.ceil(vmax / passo), 1) * passo  # série toda zerada ainda tem eixo

    def x(i):
        return round(i * largura / (n - 1), 3)

    def y(v):
        return round(v / topo * altura, 3)

    def caminho(pares):
        return Latex(" -- ".join(f"({a},{b})" for a, b in pares))

    ih = len(serie) - 1  # índice do "hoje"
    hist = [(x(i), y(p["valor"])) for i, p in enumerate(serie)]
    prev = [hist[-1]] + [(x(ih + 1 + i), y(p["valor"])) for i, p in enumerate(previsao)]
    sup = [hist[-1]] + [(x(ih + 1 + i), y(p["superior"])) for i, p in enumerate(previsao)]
    inf = [hist[-1]] + [(x(ih + 1 + i), y(p["inferior"])) for i, p in enumerate(previsao)]
    media = [(x(i), y(p["media"])) for i, p in enumerate(pontos)]

    return {
        "largura": largura,
        "altura": altura,
        "historico": caminho(hist),
        "previsao": caminho(prev),
        "media": caminho(media),
        "faixa": caminho(sup + inf[::-1]),
        "hoje_x": hist[-1][0],
        "hoje_y": hist[-1][1],
        "xticks": [
            {"x": x(i), "rotulo": f"SE {p['semana']}"}
            for i, p in enumerate(pontos)
            if i % 2 == (ih % 2) or i == n - 1
        ],
        "yticks": [{"y": y(v), "rotulo": _num(v, 0)} for v in range(0, int(topo) + 1, int(passo))],
    }


def _passo_eixo(vmax: float) -> float:
    bruto = max(vmax / 4, 0.25)
    mag = 10 ** math.floor(math.log10(bruto))
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= bruto:
            return max(1, m * mag)
    return 10 * mag


def _capa(semente: str, nivel: str) -> dict:
    """Grade de pontos (estilo mapa de calor) no topo da capa, determinística por farmácia."""
    h = hashlib.sha256(semente.encode()).digest()
    cx, cy = 4 + h[0] / 255 * 13, -(1.5 + h[1] / 255 * 4.5)  # centro do "foco"
    forca = {"baixo": 0.35, "estavel": 0.5, "atencao": 0.7, "alerta": 0.85, "surto": 1.0}[nivel]
    cores = ["fio", "destaque!25", "destaque!55", "destaque", "marinho"]
    pontos = []
    for j in range(16):
        for i in range(27):
            px, py = 0.55 + i * 0.78, -(0.5 + j * 0.62)
            ruido = h[(i * 7 + j * 3) % 32] / 255
            d = math.hypot(px - cx, (py - cy) * 1.3)
            v = forca * math.exp(-(d**2) / 30) + 0.25 * ruido
            k = min(len(cores) - 1, int(v * len(cores)))
            pontos.append(
                {
                    "x": round(px, 2),
                    "y": round(py, 2),
                    "r": round(0.07 + 0.13 * min(v, 1), 3),
                    "cor": Latex(cores[k]),
                }
            )
    return {"pontos": pontos}


def montar_contexto(dados: dict) -> dict:
    d = RelatorioFarmaciaSchema().load(dados)
    previsao = d["previsao"]
    for p in previsao:
        p["variacao"] = (p["valor"] - p["media"]) / p["media"] * 100 if p["media"] else 0.0
    pico = max(previsao, key=lambda p: p["valor"])
    rotulo, _, _, cor = NIVEIS[d["nivel_alerta"]]

    return {
        **d,
        "f": d["farmacia"],
        "contato": CONTATO,
        "nivel": {"rotulo": rotulo, "cor": Latex(cor)},
        "kpi": {
            "variacao": pico["variacao"],
            "pico_semana": pico["semana"],
            "confianca": round(d["confianca"] * 100),
        },
        "manchete": (
            f"{rotulo}: a previsão indica {_texto_variacao(pico['variacao'])} nos casos de "
            f"{d['doenca_principal'].lower()} em {d['farmacia']['cidade']} até a SE {pico['semana']}."
        ),
        "recomendacoes_altas": [r for r in d["recomendacoes"] if r["prioridade"] == "alta"][:4],
        "grafico": _grafico(d["serie"], previsao),
        "capa": _capa(d["farmacia"]["cnpj"], d["nivel_alerta"]),
    }


def _texto_variacao(v: float) -> str:
    if v >= 5:
        return f"aumento de {round(v)}% em relação à média histórica"
    if v <= -5:
        return f"queda de {abs(round(v))}% em relação à média histórica"
    return "estabilidade em relação à média histórica"


def renderizar_tex(dados: dict) -> str:
    return _ambiente().get_template(TEMPLATE).render(**montar_contexto(dados))


# ---------------------------------------------------------------- compilação


def compilar_pdf(tex: str, motor: str = "auto", timeout: int = 180) -> bytes:
    motor = motor if motor != "auto" else _motor_disponivel()
    with tempfile.TemporaryDirectory(prefix="relatorio-") as pasta:
        pasta = Path(pasta)
        (pasta / "main.tex").write_text(tex, encoding="utf-8")
        for imagem in PASTA_IMAGENS.glob("*.png"):
            shutil.copy(imagem, pasta / imagem.name)
        if motor == "tectonic":
            _rodar(["tectonic", "--keep-logs", "main.tex"], pasta, timeout)
        elif motor == "latexmk":
            _rodar(
                ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                pasta,
                timeout,
            )
        elif motor == "olcli":
            _compilar_olcli(pasta, timeout)
        else:
            raise ErroCompilacao(f"Motor desconhecido: {motor}")
        pdf = pasta / "main.pdf"
        if not pdf.exists():
            raise ErroCompilacao("A compilação terminou sem gerar main.pdf.", _ler_log(pasta))
        return pdf.read_bytes()


def _motor_disponivel() -> str:
    for motor in ("tectonic", "latexmk"):
        if shutil.which(motor):
            return motor
    if shutil.which("olcli") and os.getenv("OLCLI_PROJETO"):
        return "olcli"
    raise ErroCompilacao(
        "Nenhum compilador encontrado. Instale o tectonic ou o TeX Live (latexmk), "
        "ou configure o olcli (OVERLEAF_SESSION e OLCLI_PROJETO)."
    )


def _compilar_olcli(pasta: Path, timeout: int) -> None:
    """Envia main.tex para um projeto do Overleaf e baixa o PDF compilado.

    O projeto (OLCLI_PROJETO) é reutilizado: cada relatório sobrescreve o main.tex.
    Por isso as compilações via olcli devem ser feitas uma de cada vez (fila).
    """
    projeto = os.getenv("OLCLI_PROJETO")
    if not projeto:
        raise ErroCompilacao("Defina OLCLI_PROJETO com o nome ou ID do projeto no Overleaf.")
    for imagem in sorted(pasta.glob("*.png")):
        _rodar(["olcli", "upload", imagem.name, projeto], pasta, timeout)
    _rodar(["olcli", "upload", "main.tex", projeto], pasta, timeout)
    _rodar(["olcli", "pdf", projeto, "-r", "main.tex", "-o", "main.pdf"], pasta, timeout)


def _rodar(cmd: list[str], pasta: Path, timeout: int) -> None:
    try:
        r = subprocess.run(
            cmd,
            check=False,
            cwd=pasta,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise ErroCompilacao(f"Comando não encontrado: {cmd[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise ErroCompilacao(f"Tempo esgotado ao executar {cmd[0]}") from exc
    if r.returncode != 0:
        raise ErroCompilacao(
            f"{cmd[0]} terminou com código {r.returncode}",
            (r.stdout + r.stderr)[-4000:] + _ler_log(pasta),
        )


def _ler_log(pasta: Path) -> str:
    log = pasta / "main.log"
    return log.read_text(encoding="utf-8", errors="replace")[-4000:] if log.exists() else ""
