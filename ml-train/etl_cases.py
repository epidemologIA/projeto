"""ETL de casos SINAN (dengue, chikungunya, zika) -> cache/cases_weekly.parquet.

Saída: colunas mun6 (int, município de residência ID_MN_RESI), epiweek (int YYYYWW, SEM_PRI =
semana de início dos sintomas), dengue, chik, zika (contagens int) + features extras somadas
nas 3 doenças: n_hosp, n_obito, n_grave, n_lab_tested, n_lab_pos, n_denv1..4, n_artralgia,
n_exantema, n_febre, n_child, n_imported (contagens) e delay_mean_days (média de
DT_NOTIFIC - DT_SIN_PRI em dias, cortada em 0..60). Taxas de preenchimento das colunas-fonte
por doença/ano em cache/cases_fillrates.csv.
Segunda saída cache/cases_known.parquet (disponibilidade em tempo real): mun6, epiweek (semana
de início s) e, para d = 0..8, known_d{d} = casos (3 doenças somadas) com início em s e
notificação (DT_NOTIFIC) até a semana s + d; também dengue_d{d}, chik_d{d}, zika_d{d}.
Notificação antes do início (erro de digitação) conta como atraso 0.
Regras:
- descarta casos descartados: CLASSI_FIN = 5 em dengue/chik, = 2 em zika (ficha de zika usa
  1=confirmado, 2=descartado), códigos iguais em 2017-2021 e 2025-2026; mantém o resto,
  inclusive vazio (suspeito/provável, convenção InfoDengue). Os arquivos públicos de dengue
  2025/2026 já vêm sem nenhum CLASSI_FIN = 5;
- semana = epiweek(DT_SIN_PRI) calculada em SQL (SEM_PRI só se a data for inválida): em
  CHIKBR24/ZIKABR24 o SEM_PRI vem 1 semana adiantado em ~6-13% das linhas; nos outros anos
  SEM_PRI == epiweek(DT_SIN_PRI) em 100% da amostra;
- descarta linhas com mun6 ou semana nulos/inválidos (contagem impressa);
- tabela longa esparsa: só pares (mun6, epiweek) com >= 1 caso de alguma doença; o
  build_panel.py preenche os zeros.
Usa arquivos BR17..BR26 (protocolo v2 do PLAN.md + 2022-2024 para histórico).
sample(): grava cache/sample_municipalities.csv (lista fixa de municípios do protocolo v2) e
cache/final_municipalities.csv (todos os elegíveis, treino final).
"""
import random
from collections import Counter
import zipfile
from pathlib import Path

import duckdb

from epiweek import epiweek

RAW = Path("/home/forge/prog/projects/hackathon/dados/data")
CACHE = Path(__file__).parent / "cache"
OUT = CACHE / "cases_weekly.parquet"
SRC = {"dengue": "dengue/DENGBR", "chik": "chikungunya/CHIKBR", "zika": "zika/ZIKABR"}
YEARS = ("17", "18", "19", "20", "21", "22", "23", "24", "25", "26")
# epiweek(DT_SIN_PRI) em SQL, igual a epiweek.py (domingo; o ano é o da quarta-feira)
_DOM = "(TRY_CAST(DT_SIN_PRI AS DATE) - dayofweek(TRY_CAST(DT_SIN_PRI AS DATE))::INT)"
_J4 = f"make_date(year({_DOM} + 3), 1, 4)"
_EW = f"year({_DOM} + 3) * 100 + date_diff('day', {_J4} - dayofweek({_J4})::INT, {_DOM}) // 7 + 1"
DESCARTADO = {"dengue": "5", "chik": "5", "zika": "2"}


def _extrai(zpath: Path, dest: Path) -> None:
    """Extrai o único CSV do zip para dest, em streaming (sem carregar tudo na RAM)."""
    with zipfile.ZipFile(zpath) as z, z.open(z.namelist()[0]) as src, open(dest, "wb") as dst:
        while chunk := src.read(1 << 24):
            dst.write(chunk)


# colunas-fonte das features extras (ausentes em alguns arquivos, ex.: zika -> viram NULL)
FONTES = ["HOSPITALIZ", "EVOLUCAO", "RESUL_NS1", "RESUL_PCR_", "RESUL_SORO", "SOROTIPO",
          "ARTRALGIA", "ARTRITE", "EXANTEMA", "FEBRE", "NU_IDADE_N", "TPAUTOCTO", "DT_NOTIFIC",
          "ALRM_PLAQ", "GRAV_CONV"]  # ALRM_PLAQ/GRAV_CONV representam o bloco ALRM_*/GRAV_*
ALRM_GRAV = ["ALRM_HIPOT", "ALRM_PLAQ", "ALRM_VOM", "ALRM_SANG", "ALRM_HEMAT", "ALRM_ABDOM",
             "ALRM_LETAR", "ALRM_HEPAT", "ALRM_LIQ", "GRAV_PULSO", "GRAV_CONV", "GRAV_ENCH",
             "GRAV_INSUF", "GRAV_TAQUI", "GRAV_EXTRE", "GRAV_HIPOT", "GRAV_HEMAT", "GRAV_MELEN",
             "GRAV_METRO", "GRAV_SANG", "GRAV_AST", "GRAV_MIOC", "GRAV_CONSC", "GRAV_ORGAO"]
# CLASSI_FIN graves: 11 = dengue com sinais de alarme, 12 = dengue grave (iguais 2017-2026)
EXTRAS = ["n_hosp", "n_obito", "n_grave", "n_lab_tested", "n_lab_pos", "n_denv1", "n_denv2",
          "n_denv3", "n_denv4", "n_artralgia", "n_exantema", "n_febre", "n_child", "n_imported"]


def _extras_sql(cols: set[str]) -> str:
    """Expressões SQL (0/1 por linha) das features extras; coluna ausente no arquivo = NULL."""
    def c(n):
        return f"nullif(trim({n}), '')" if n in cols else "NULL"

    def eq(n, v):
        return f"coalesce({c(n)} = '{v}', false)"

    lab = ["RESUL_NS1", "RESUL_PCR_", "RESUL_SORO"]
    grave = " OR ".join([eq(n, "1") for n in ALRM_GRAV] + [f"{c('CLASSI_FIN')} IN ('11', '12')"])
    idade = f"TRY_CAST({c('NU_IDADE_N')} AS INT)"
    e = {
        "n_hosp": eq("HOSPITALIZ", "1"),
        "n_obito": eq("EVOLUCAO", "2"),
        "n_grave": f"coalesce({grave}, false)",
        "n_lab_tested": " OR ".join(f"coalesce({c(n)} IN ('1', '2'), false)" for n in lab),
        "n_lab_pos": " OR ".join(eq(n, "1") for n in lab),
        **{f"n_denv{k}": eq("SOROTIPO", str(k)) for k in range(1, 5)},
        "n_artralgia": f"{eq('ARTRALGIA', '1')} OR {eq('ARTRITE', '1')}",
        "n_exantema": eq("EXANTEMA", "1"),
        "n_febre": eq("FEBRE", "1"),
        # NU_IDADE_N: 1xxx horas, 2xxx dias, 3xxx meses, 4xxx anos -> criança = < 15 anos
        "n_child": f"coalesce({idade} BETWEEN 1000 AND 4014, false)",
        "n_imported": eq("TPAUTOCTO", "2"),
    }
    atraso = (f"least(greatest(date_diff('day', TRY_CAST({c('DT_SIN_PRI')} AS DATE), "
              f"TRY_CAST({c('DT_NOTIFIC')} AS DATE)), 0), 60)")
    # atraso em semanas epi = (domingo da notificação - domingo do início) / 7, cortado em >= 0
    dom = [f"(TRY_CAST({c(n)} AS DATE) - dayofweek(TRY_CAST({c(n)} AS DATE))::INT)"
           for n in ("DT_SIN_PRI", "DT_NOTIFIC")]
    lagw = f"greatest(date_diff('day', {dom[0]}, {dom[1]}) // 7, 0)"
    return ", ".join([f"({v})::INT AS {k}" for k, v in e.items()]
                     + [f"{atraso} AS atraso", f"{lagw} AS lagw"])


def build() -> None:
    """Gera cache/cases_weekly.parquet (e cache/cases_fillrates.csv com o preenchimento)."""
    con = duckdb.connect()
    con.execute("SET memory_limit='4GB'; SET threads=8")
    soma = ", ".join(f"sum({k}) AS {k}" for k in EXTRAS)
    # casos já notificados até a semana s + d (lagw nulo = data inválida, nunca "conhecido")
    known = ", ".join(f"count(*) FILTER (WHERE lagw <= {d}) AS k{d}" for d in range(9))
    check, fill = [], []  # amostras (DT_SIN_PRI, SEM_PRI); taxas de preenchimento por arquivo
    for doenca, pref in SRC.items():
        for yy in YEARS:
            tmp = CACHE / f"cases_tmp_{doenca}{yy}.csv"
            _extrai(RAW / f"{pref}{yy}.csv.zip", tmp)
            try:
                rel = f"read_csv('{tmp}', all_varchar=true, header=true)"
                cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {rel}").fetchall()}
                need = {"SEM_PRI", "ID_MN_RESI", "CLASSI_FIN", "DT_SIN_PRI"}
                assert need <= cols, f"{tmp.name}: faltam colunas {need - cols}"
                cod = DESCARTADO[doenca]
                tot, desc = con.execute(
                    f"SELECT count(*), count(*) FILTER (WHERE trim(CLASSI_FIN) = '{cod}')"
                    f" FROM {rel}"
                ).fetchone()
                # semana válida: YYYYWW com WW em 1..53; mun6 com 6 dígitos
                con.execute(f"""
                    CREATE OR REPLACE TEMP TABLE ok AS
                    SELECT TRY_CAST(left(trim(ID_MN_RESI), 6) AS INT) AS mun6,
                           coalesce({_EW}, TRY_CAST(trim(SEM_PRI) AS INT)) AS epiweek,
                           TRY_CAST(trim(SEM_PRI) AS INT) AS sem_pri, DT_SIN_PRI,
                           {_extras_sql(cols)},
                           {", ".join(f"{n} IS NOT NULL AND trim({n}) <> '' AS f_{n}"
                                      if n in cols else f"false AS f_{n}" for n in FONTES)}
                    FROM {rel} WHERE coalesce(trim(CLASSI_FIN), '') <> '{cod}'""")
                bad = "mun6 IS NULL OR mun6 < 110000 OR mun6 > 539999 OR epiweek IS NULL " \
                      "OR epiweek % 100 NOT BETWEEN 1 AND 53 OR epiweek // 100 < 2016"
                inval = con.execute(f"SELECT count(*) FROM ok WHERE {bad}").fetchone()[0]
                agg = f"""SELECT '{doenca}' AS doenca, mun6, epiweek, count(*) AS n, {soma},
                                 sum(atraso) AS atraso_s, count(atraso) AS atraso_n, {known}
                          FROM ok WHERE NOT ({bad}) GROUP BY ALL"""
                con.execute(f"CREATE TABLE IF NOT EXISTS raw AS {agg} LIMIT 0")
                con.execute(f"INSERT INTO raw {agg}")
                fr = con.execute(f"SELECT {', '.join(f'avg(f_{n}::INT)' for n in FONTES)}, "
                                 "avg((atraso IS NOT NULL)::INT) FROM ok").fetchone()
                fill.append({"doenca": doenca, "ano": 2000 + int(yy),
                             **dict(zip(FONTES + ["atraso"], fr))})
                check += con.execute(
                    f"SELECT TRY_CAST(DT_SIN_PRI AS DATE), epiweek, sem_pri, '{tmp.name}' FROM ok "
                    f"WHERE NOT ({bad}) USING SAMPLE 2000"
                ).fetchall()
                print(f"{tmp.name}: {tot} linhas, {desc} descartados ("
                      f"{100 * desc / tot:.1f}%), {inval} inválidos (mun6/semana)")
            finally:
                tmp.unlink(missing_ok=True)
    amostra = [r for r in check if r[0] is not None]
    assert all(epiweek(d) == w for d, w, _, _ in amostra), "semana SQL != epiweek.py"
    ok = sum(epiweek(d) == sp for d, _, sp, _ in amostra)
    print(f"SEM_PRI == epiweek(DT_SIN_PRI): {100 * ok / len(amostra):.2f}% de {len(amostra)}; "
          f"divergentes por arquivo: {Counter(f for d, _, sp, f in amostra if epiweek(d) != sp)}")
    por_doenca = ", ".join(f"coalesce(sum(n) FILTER (WHERE doenca = '{d}'), 0)::INT AS {d}"
                           for d in SRC)
    extras = ", ".join(f"sum({k})::INT AS {k}" for k in EXTRAS)
    con.execute(f"""
        COPY (SELECT mun6, epiweek, {por_doenca}, {extras},
                     sum(atraso_s) / nullif(sum(atraso_n), 0) AS delay_mean_days
              FROM raw GROUP BY mun6, epiweek ORDER BY mun6, epiweek)
        TO '{OUT}' (FORMAT parquet)""")
    kd = ", ".join(f"sum(k{d})::INT AS known_d{d}" for d in range(9))
    kdd = ", ".join(f"coalesce(sum(k{d}) FILTER (WHERE doenca = '{x}'), 0)::INT AS {x}_d{d}"
                    for x in SRC for d in range(9))
    con.execute(f"""
        COPY (SELECT mun6, epiweek, {kd}, {kdd} FROM raw
              GROUP BY mun6, epiweek ORDER BY mun6, epiweek)
        TO '{CACHE / "cases_known.parquet"}' (FORMAT parquet)""")
    import pandas as pd

    pd.DataFrame(fill).round(3).to_csv(CACHE / "cases_fillrates.csv", index=False)
    print(con.execute(f"""SELECT count(*), count(DISTINCT mun6), min(epiweek), max(epiweek),
                          sum(dengue), sum(chik), sum(zika) FROM '{OUT}'""").fetchone())


def sample(n: int = 560, seed: int = 42) -> None:
    """Sorteia n municípios com >= 100 casos nos 6 anos do v2 e >= 5 casos em >= 4 desses anos.

    Ano = ano da semana epidemiológica (epiweek // 100); casos = dengue + chik + zika.
    Só mun6 presentes em ref/municipios.csv. Se houver menos de n elegíveis, pega todos.
    """
    anos = (2017, 2018, 2019, 2020, 2021, 2026)
    cols = ", ".join(f"sum(c) FILTER (WHERE a = {a}) AS cases_{a}" for a in anos)
    ok5 = " + ".join(f"(coalesce(cases_{a}, 0) >= 5)::INT" for a in anos)
    ref = Path(__file__).parent / "ref"
    con = duckdb.connect()
    df = con.execute(f"""
        WITH c AS (SELECT mun6, epiweek // 100 AS a, dengue + chik + zika AS c FROM '{OUT}'),
        m AS (SELECT (codigo_ibge // 10)::INT AS mun6, codigo_uf FROM '{ref}/municipios.csv'),
        e AS (SELECT * FROM read_csv('{ref}/estados.csv')),
        t AS (SELECT mun6, {cols} FROM c GROUP BY mun6)
        SELECT t.mun6, e.uf, t.* EXCLUDE (mun6) FROM t JOIN m USING (mun6)
        JOIN e USING (codigo_uf)
        WHERE {" + ".join(f"coalesce(cases_{a}, 0)" for a in anos)} >= 100 AND {ok5} >= 4
        ORDER BY t.mun6""").df().fillna(0)
    df[[f"cases_{a}" for a in anos]] = df[[f"cases_{a}" for a in anos]].astype(int)
    print(f"elegíveis: {len(df)}")
    df.to_csv(CACHE / "final_municipalities.csv", index=False)  # todos, para o treino final
    idx = sorted(random.Random(seed).sample(range(len(df)), min(n, len(df))))
    df.iloc[idx].to_csv(CACHE / "sample_municipalities.csv", index=False)
    print(f"amostra: {len(idx)} municípios -> {CACHE / 'sample_municipalities.csv'}")


if __name__ == "__main__":
    # sample() não roda aqui: as listas de municípios ficam congeladas (rodar à mão se preciso)
    build()
