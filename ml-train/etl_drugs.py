"""ETL ANVISA SNGPC (vendas de medicamentos controlados) -> cache/drugs_monthly.parquet.

Saída: mun6, year, month, drug_* (unidades = soma de QT_VENDIDA, somando todas as apresentações).
QT_VENDIDA é usada como vem: a unidade é CAIXA (~90% das unidades) ou FRASCO, sem converter
para doses/comprimidos.

O SNGPC só cobre antimicrobianos e psicotrópicos/opioides (Portaria 344); o tratamento das
arboviroses (paracetamol/dipirona) NÃO está nele. Por isso usamos *proxies*:
- drug_total: todas as unidades vendidas -> tamanho/acesso ao varejo (normalização).
- drug_antimicrob: unidades com receita de antimicrobiano (TP_RECEITUARIO 5) -> procura por
  doença infecciosa/febril em geral.
- drug_azitromicina, drug_amoxicilina, drug_cefalexina: antibióticos mais vendidos, muitas
  vezes prescritos (empiricamente) em quadros febris agudos antes do diagnóstico.
- drug_tramadol, drug_codeina (inclui combinações c/ paracetamol): analgésicos opioides usados
  na artralgia intensa/persistente da chikungunya.
- drug_antimicrob_child: antimicrobianos para pacientes < 12 anos -> febre infantil.
- drug_antimicrob_nodent: antimicrobianos exceto receitas de dentista (conselho CRO), que são
  profilaxia odontológica e não doença febril.
- drug_oral_liquid_child: antimicrobianos em suspensão/xarope oral (proxy pediátrico; exclui
  colírio/otológico/injetável/tópico e o granulado de fosfomicina, que é de adulto).
- drug_age_mean: idade média (anos) ponderada por unidades nas vendas de antimicrobiano
  (NU_UNIDADE_IDADE 1 = anos, 2 = meses; idade > 110 anos é descartada como erro).
Descartado: CID-10 de arbovirose (A90/A91/A92/A97) — CO_CID10 vem preenchido em só ~0,13% das
linhas (10.766 de 8,3 mi em 2026-03) e nenhuma com A90–A97. Corticoide sistêmico isolado não
aparece no SNGPC (só em combinações tópicas com antibiótico); oxicodona/morfina são volumes
muito pequenos.
"""

import glob
import re
import time
import unicodedata

import duckdb
import pandas as pd

RAW = "/home/forge/prog/projects/hackathon/dados/data/anvisa/EDA_Industrializados_{}.csv"
OUT = "cache/drugs_monthly.parquet"
# todos os meses presentes de 2017–2021 (2021 vai até out) e 2026 (jan–nov); layout, latin-1 e
# códigos de TP_RECEITUARIO (1–5) iguais em todos os anos
ANOS = (2017, 2018, 2019, 2020, 2021, 2026)

# coluna -> expressão SQL do filtro (pa = princípio ativo, tp = tipo de receituário)
FEATURES = {
    "drug_total": "true",
    "drug_antimicrob": "tp = '5.'",
    "drug_azitromicina": "pa LIKE '%AZITROMICINA%'",
    "drug_amoxicilina": "pa LIKE '%AMOXICILINA%'",
    "drug_cefalexina": "pa LIKE '%CEFALEXINA%'",
    "drug_tramadol": "pa LIKE '%TRAMADOL%'",
    "drug_codeina": "regexp_matches(pa, 'CODE[IÍ]NA')",
    "drug_antimicrob_child": "tp = '5.' AND idade < 12",
    "drug_antimicrob_nodent": "tp = '5.' AND cons IS DISTINCT FROM 'CRO'",
    "drug_oral_liquid_child": "tp = '5.' AND regexp_matches(apr, '\\bSUSP?\\b|XPE|XAROPE|PREP EXT')"
    " AND NOT regexp_matches(apr, 'OFT|OTO|INJ|TOP|DERM|NAS|VAG|BUCAL')",
}
# colunas auxiliares (somadas por mun/mês e depois descartadas)
AUX = {
    "_q_idade": "sum(q * idade) FILTER (WHERE tp = '5.')",
    "_q_com_idade": "sum(q) FILTER (WHERE tp = '5.' AND idade IS NOT NULL)",
    "_n": "count(*)",
    "_n_idade": "count(idade_raw)",
    "_n_sexo": "count(sexo)",
    "_n_cons": "count(cons)",
}
# nomes por posição: o 9º campo chama NO_CONSEITOR ou NO_CONSELHO_PRESCRITOR conforme o ano
COLS = ["ano", "mes", "uf", "mun", "pa", "apr", "qt", "un", "cons", "ufc", "tp", "cid", "sexo",
        "idade_raw", "uidade"]

# shortcut: linhas com QT_VENDIDA acima disso são erro de digitação (ex.: 789xxx = prefixo de
# código de barras GTIN); a maior venda legítima por linha em 2026 (SP capital) fica < 50 mil.
QT_MAX = 50_000

# nomes do SNGPC que diferem do IBGE além de acento/pontuação -> mun6
ALIAS = {
    ("PE", "SÃO CAITANO"): 261310,  # São Caetano
    ("CE", "ITAPAGÉ"): 230630,  # Itapajé
    ("PA", "SANTA ISABEL DO PARÁ"): 150650,  # Santa Izabel do Pará
    ("PE", "BELÉM DE SÃO FRANCISCO"): 260160,  # Belém do São Francisco
    ("MT", "POXORÉO"): 510700,  # Poxoréu
}
BRASILIA = 530010  # DF vem por região administrativa (TAGUATINGA, CEILÂNDIA...); DF = 1 município


def norm(s: str) -> str:
    """Sem acento, maiúsculo, só letras/dígitos separados por um espaço (D'OESTE -> D OESTE)."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", s.upper()).split())


def ler_mes(con: duckdb.DuckDBPyConnection, arq: str) -> pd.DataFrame:
    """Agrega um arquivo mensal por UF + município (um arquivo por vez para poupar RAM)."""
    sums = ",\n".join([f"sum(q) FILTER (WHERE {c}) AS {k}" for k, c in FEATURES.items()]
                      + [f"{e} AS {k}" for k, e in AUX.items()])
    sql = f"""
        WITH t AS (
            SELECT CAST(ano AS INT) AS year, CAST(mes AS INT) AS month, uf, mun, pa, apr,
                   tp, cons, sexo, idade_raw, TRY_CAST(qt AS DOUBLE) q,
                   CASE uidade WHEN '1' THEN 1 WHEN '2' THEN 12 END AS div,
                   TRY_CAST(idade_raw AS DOUBLE) / div AS idade0,
                   CASE WHEN idade0 <= 110 THEN idade0 END AS idade
            FROM read_csv('{arq}', delim=';', header=true, all_varchar=true,
                          encoding='latin-1', names={COLS})
        )
        SELECT year, month, uf, mun, {sums} FROM t WHERE q <= {QT_MAX} GROUP BY ALL
    """
    return con.sql(sql).df()


def build() -> pd.DataFrame:
    con = duckdb.connect()
    con.execute("SET memory_limit='4GB'; SET threads=6")
    t0 = time.time()
    partes = []
    arqs = sorted(f for a in ANOS for f in glob.glob(RAW.format(f"{a}??")))
    for arq in arqs:
        t = time.time()
        try:
            df = ler_mes(con, arq)
        except duckdb.IOException as e:  # ex.: 201801 tem setor ilegível no disco
            print(f"{arq[-10:-4]}: PULADO, erro de leitura ({e})", flush=True)
            continue
        partes.append(df)
        print(f"{arq[-10:-4]}: {len(df)} uf/mun, {df.drug_total.sum():,.0f} un, "
              f"{time.time() - t:.1f}s", flush=True)
    df = pd.concat(partes, ignore_index=True)

    # chave (UF, nome normalizado) -> mun6
    mun = pd.read_csv("ref/municipios.csv")
    est = pd.read_csv("ref/estados.csv", encoding="utf-8-sig")
    mun = mun.merge(est[["codigo_uf", "uf"]], on="codigo_uf")
    chave = {(u, norm(n)): c // 10 for u, n, c in zip(mun.uf, mun.nome, mun.codigo_ibge)}
    assert len(chave) == len(mun), "nome normalizado duplicado dentro de uma UF"
    chave.update({(u, norm(n)): c for (u, n), c in ALIAS.items()})

    df["mun6"] = [BRASILIA if u == "DF" else chave.get((u, norm(n)))
                  for u, n in zip(df.uf, df.mun)]
    ok = df.mun6.notna()
    df["ok"], df["un_ok"] = ok, df.drug_total.where(ok, 0)
    g = df.groupby("year")
    print("match por ano (linhas uf/mun/mês, unidades):\n",
          pd.DataFrame({"linhas": g.ok.mean(), "unid": g.un_ok.sum() / g.drug_total.sum()})
          .round(4).to_string())
    sem = df[~ok].groupby(["uf", "mun"]).drug_total.sum().sort_values(ascending=False)
    print("top 20 sem match:\n", sem.head(20).to_string())

    print("preenchimento por ano (todas as linhas): idade, sexo, conselho prescritor\n",
          (g[["_n_idade", "_n_sexo", "_n_cons"]].sum().div(g._n.sum(), axis=0)).round(3)
          .to_string())

    cols = list(FEATURES)
    out = (df[ok].astype({"mun6": int}).groupby(["mun6", "year", "month"])[cols + list(AUX)]
           .sum().reset_index())
    out[cols] = out[cols].fillna(0).astype("int64")
    out["drug_age_mean"] = out._q_idade / out._q_com_idade.where(out._q_com_idade > 0)
    out = out.drop(columns=list(AUX))
    cols.append("drug_age_mean")
    out.to_parquet(OUT, index=False)
    print(f"{OUT}: {len(out)} linhas, {out.mun6.nunique()} municípios, "
          f"{time.time() - t0:.0f}s total")
    with pd.option_context("display.width", 200):
        print((out.groupby(["year", "month"])[cols[:-1]].sum() // 1000).to_string())
        novas = cols[-4:]
        print("médias por município, por ano/mês (novas colunas):\n",
              out.groupby(["year", "month"])[novas].mean().round(1).to_string())
    return out


if __name__ == "__main__":
    build()
