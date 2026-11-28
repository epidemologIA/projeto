"""Inferência do alerta de arboviroses (XGBoost casos+clima) para a API.

Contrato: `carregar(ml_dir) -> Preditor`; `Preditor.prever(nivel, codigo, semana=None) -> dict`.
Só pandas/numpy/xgboost. Tudo que o modelo precisa (features, janela, horizontes, limiares,
quantis do intervalo, métricas) vem de `models/manifest.json`, escrito pelo
`02_final_training.ipynb`. As features são recalculadas a partir de `cache/panel_final.parquet`
exatamente como no notebook (nowcast: a semana t-k usa `known_d{k}`).
"""
import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

DOENCAS = {"dengue": "Dengue", "chik": "Chikungunya", "zika": "Zika"}
KNOWN = {"dengue": "dengue", "chik": "chik", "zika": "zika", "cases_total": "known", "nb": "nb"}


def _f(x):
    """float JSON-serializável (NaN/inf → None)."""
    return float(x) if x is not None and np.isfinite(x) else None


class Preditor:
    def __init__(self, ml_dir):
        ml_dir = Path(ml_dir)
        sys.path.insert(0, str(ml_dir))
        from epiweek import epiweek, week_start  # noqa: E402 — do próprio ml-train
        self._epiweek, self._week_start = epiweek, week_start
        self.man = json.loads((ml_dir / "models" / "manifest.json").read_text())
        m = self.man
        self.W, self.D = m["window"], m["d_max"]
        self.feats = m["features"]
        # um regressor (delta) + quantis de resíduo por horizonte; classificador de surto em t+2
        self.reg = {}
        for h, spec in m["horizon_models"].items():
            r = xgb.XGBRegressor()
            r.load_model(ml_dir / "models" / spec["reg"])
            self.reg[int(h)] = (r, spec["q10"], spec["q90"])
        self.clf = xgb.XGBClassifier()
        self.clf.load_model(ml_dir / "models" / m["files"]["clf"])
        self.thr = {int(k): v for k, v in m["thresholds"].items()}
        # horizonte longo (opcional): XGB por h sobre blocos de 4 semanas (long_features.py)
        self.long = {}
        for h, spec in m.get("long_horizon_models", {}).get("models", {}).items():
            r = xgb.XGBRegressor()
            r.load_model(ml_dir / "models" / spec["reg"])
            c = None
            if spec.get("clf"):
                c = xgb.XGBClassifier()
                c.load_model(ml_dir / "models" / spec["clf"])
            self.long[int(h)] = (r, c, spec["q10"], spec["q90"])
        self._long_cache = {}

        p = pd.read_parquet(ml_dir / m["panel"]).sort_values(["mun6", "epiweek"])
        p = p.reset_index(drop=True)
        base = pd.Timestamp("2000-01-02")
        p["wk"] = [(pd.Timestamp(week_start(int(e))) - base).days // 7 for e in p.epiweek]
        p["seg"] = ((p["mun6"].diff() != 0) | (p["wk"].diff() != 1)).cumsum()
        wcols = [c for c in m["weather"] if c in p]
        p[wcols] = p.groupby("seg")[wcols].ffill(limit=2)
        tot = p["cases_total"].where(p["cases_total"] > 0)
        for c in m["case_shares"]:
            p[f"sh_{c}"] = (p[c] / tot).fillna(0.0)
        woy = (p["epiweek"] % 100) / 52.0
        p["woy_sin"], p["woy_cos"] = np.sin(2 * np.pi * woy), np.cos(2 * np.pi * woy)
        p["log_pop"] = np.log(p["pop"])
        for r in range(1, 6):
            p[f"reg_{r}"] = (p["mun6"] // 100_000 == r).astype(float)
        p["incidence"] = p["cases_total"] / p["pop"] * 1e5
        self.p = p
        self.by_mun = {k: d.reset_index(drop=True) for k, d in p.groupby("mun6")}
        # última semana confiável = a anterior à última com dado (a última está subnotificada)
        last = int(p.epiweek.max())
        self.ultima_semana = int(epiweek(week_start(last) - timedelta(weeks=1)))

        mun = pd.read_csv(ml_dir / "ref" / "municipios.csv")
        uf = pd.read_csv(ml_dir / "ref" / "estados.csv", encoding="utf-8-sig")
        self.nome_mun = dict(zip(mun.codigo_ibge // 10, mun.nome))
        self.nome_uf = dict(zip(uf.uf, uf.nome))
        self.uf_of = p.groupby("mun6").uf.first().to_dict()
        d = pd.read_parquet(ml_dir / "cache" / "drugs_monthly.parquet")
        partial = {tuple(x) for x in m.get("drug_partial", [])}
        self.drugs = d[[(y, mo) not in partial for y, mo in zip(d.year, d.month)]]

    # ── janela/predição ──
    def _window(self, df, i):
        W, D = self.W, self.D
        if i < W - 1 or df.wk[i] - df.wk[i - W + 1] != W - 1:
            raise ValueError("semana sem 8 semanas contínuas de dados")
        rows = np.arange(i - W + 1, i + 1)
        lag = np.minimum(i - rows, D)
        K = {c: df[[f"{p}_d{d}" for d in range(D + 1)]].to_numpy(float)
             for c, p in KNOWN.items()}
        wk, pop = df.wk.to_numpy(), float(df["pop"].iloc[i])
        nbpop = float(df["nb_pop"].iloc[i]) if "nb_pop" in df else np.nan
        kn = {c: K[c][rows, lag] for c in KNOWN}
        tk = kn["cases_total"]
        m4 = np.array([np.mean([K["cases_total"][r - j, min(i - r + j, D)]
                                for j in range(4) if r - j >= 0 and wk[r] - wk[r - j] == j])
                       for r in rows])
        dyn = {"l_dengue": np.log1p(kn["dengue"]), "l_chik": np.log1p(kn["chik"]),
               "l_zika": np.log1p(kn["zika"]), "l_cases_total": np.log1p(tk),
               "l_incidence": np.log1p(tk / pop * 1e5), "trend": np.log1p(tk) - np.log1p(m4),
               # sem vizinho a 50 km (nb_pop NaN): incidência da vizinhança = 0
               "l_nb_incidence": np.log1p(np.nan_to_num(kn["nb"] / nbpop * 1e5))
               if np.isfinite(nbpop) else 0 * tk}
        cols = [dyn[f] if f in dyn else df[f].to_numpy(float)[rows] for f in self.feats]
        X = np.column_stack(cols).astype(np.float32)
        if np.isnan(X).any():
            raise ValueError("semana com dado faltando (clima/população) na janela")
        return X.reshape(1, -1), float(np.log1p(tk[-1]))

    def _prever_mun(self, mun6, semana):
        df = self.by_mun[mun6]
        idx = np.where(df.epiweek.to_numpy() == semana)[0]
        if not len(idx):
            raise ValueError(f"semana {semana} fora do painel")
        x, persist = self._window(df, int(idx[0]))
        out = dict(mun=mun6, p=float(self.clf.predict_proba(x)[0, 1]),
                   pop=float(df["pop"].iloc[idx[0]]))
        for h, (r, q10, q90) in self.reg.items():
            y = float(r.predict(x)[0]) + persist
            out[h] = dict(y=y, lo=y + q10, hi=y + q90)
        return out

    def _long_mun(self, mun6, semana):
        """Previsão do bloco de 4 semanas centrado em t+h (log1p incidência semanal média)."""
        import long_features as lf

        if mun6 not in self._long_cache:
            df = lf.add_outbreak(self.by_mun[mun6].copy(), self.thr,
                                 self.man["outbreak_min"], self.man["outbreak_min_cases"])
            self._long_cache[mun6] = (df.epiweek.to_numpy(), lf.features(df).to_numpy(np.float32))
        ew, F = self._long_cache[mun6]
        idx = np.where(ew == semana)[0]
        if not len(idx) or np.isnan(F[idx[0]]).any():
            raise ValueError("sem 52 semanas de histórico p/ o horizonte longo")
        x = F[idx[:1]]
        pop = float(self.by_mun[mun6]["pop"].iloc[idx[0]])
        out = {}
        for h, (r, c, q10, q90) in self.long.items():
            y = float(r.predict(x)[0])
            out[h] = dict(y=y, lo=y + q10, hi=y + q90, pop=pop,
                          p=float(c.predict_proba(x)[0, 1]) if c is not None else None)
        return out

    def _previsao_longa(self, muns, semana, a):
        res = []
        for m in muns:
            try:
                res.append(self._long_mun(m, semana))
            except ValueError:
                pass
        if not res:
            return None
        # incidência do bloco centrado em cada semana (média das 4 semanas)
        ser = a.set_index("epiweek").incidence
        blk = ser.rolling(4, min_periods=4).mean().shift(-1)
        out = []
        for h in sorted(self.long):
            pops = np.array([r[h]["pop"] for r in res])
            tot = pops.sum()
            inc = {k: float(sum(np.expm1(r[h][k]) * r[h]["pop"] for r in res) / tot)
                   for k in ("y", "lo", "hi")}
            alvo = self._add(semana, h)
            same = blk[(blk.index % 100 == alvo % 100) & (blk.index // 100 < alvo // 100)]
            ps = [r[h]["p"] for r in res]
            out.append(dict(horizonte=h, semana_alvo=alvo, incidencia=_f(inc["y"]),
                            inferior=_f(inc["lo"]), superior=_f(inc["hi"]),
                            media_historica=_f(same.mean()) if len(same) else None,
                            prob_surto=_f(np.average(ps, weights=pops)) if None not in ps
                            else None))
        return out

    # ── agregados descritivos ──
    def _add(self, semana, k):
        return int(self._epiweek(self._week_start(semana) + timedelta(weeks=k)))

    def _media(self, d, semana, col="incidence"):
        """Média da mesma semana epidemiológica em anos anteriores."""
        y, w = semana // 100, semana % 100
        h = d[(d.epiweek % 100 == w) & (d.epiweek // 100 < y)]
        return _f(h[col].mean()) if len(h) else None

    def _agg(self, muns):
        d = self.p[self.p.mun6.isin(muns)]
        num = ["cases_total", "dengue", "chik", "zika", "pop"]
        g = d.groupby("epiweek")
        a = g[num].sum()
        wcols = [c for c in ["temp_mean", "precip_mm", "rh_mean"] if c in d]
        wd = d.dropna(subset=wcols)
        ww = wd.groupby("epiweek").apply(
            lambda x: pd.Series(np.average(x[wcols], weights=x["pop"], axis=0), index=wcols),
            include_groups=False)
        a = a.join(ww).reset_index()
        a["incidence"] = a.cases_total / a["pop"] * 1e5
        return a

    def prever(self, nivel, codigo, semana=None):
        semana = int(semana or self.ultima_semana)
        if nivel == "mun":
            codigo = int(codigo)
            if codigo not in self.by_mun:
                raise KeyError(f"município {codigo} não está no modelo")
            muns, nome, uf = [codigo], self.nome_mun.get(codigo, str(codigo)), self.uf_of[codigo]
        elif nivel == "uf":
            codigo = str(codigo).upper()
            muns = [m for m, u in self.uf_of.items() if u == codigo]
            if not muns:
                raise KeyError(f"UF {codigo} não está no modelo")
            nome, uf = self.nome_uf.get(codigo, codigo), codigo
        else:
            raise KeyError(f"nível {nivel!r} (use 'mun' ou 'uf')")

        a = self._agg(muns)
        if semana not in set(a.epiweek):
            raise ValueError(f"semana {semana} sem dados")
        preds = []
        for m in muns:
            try:
                preds.append(self._prever_mun(m, semana))
            except ValueError:
                if nivel == "mun":
                    raise
        if not preds:
            raise ValueError(f"semana {semana}: nenhum município com janela completa")
        pop = sum(r["pop"] for r in preds)
        # soma das previsões municipais (casos) → incidência; intervalo = soma dos limites
        # shortcut: somar limites de quantis superestima a largura do intervalo da UF
        H = sorted(self.reg)
        cas = {h: {k: sum(np.expm1(r[h][k]) for r in preds) for k in ("y", "lo", "hi")}
               for h in H}
        prob = float(np.average([r["p"] for r in preds], weights=[r["pop"] for r in preds]))
        thr = float(np.average([self.thr[r["mun"]] for r in preds],
                               weights=[r["pop"] for r in preds]))
        previsao = []
        for h in H:
            s = self._add(semana, h)
            previsao.append(dict(semana=s, horizonte=h, incidencia=_f(cas[h]["y"] / pop * 1e5),
                                 inferior=_f(cas[h]["lo"] / pop * 1e5),
                                 superior=_f(cas[h]["hi"] / pop * 1e5), media=self._media(a, s)))

        a = a.set_index("epiweek")
        pos = list(a.index).index(semana)
        last12 = a.iloc[max(pos - 11, 0):pos + 1]
        serie = [dict(semana=int(w), casos=int(r.cases_total), incidencia=_f(r.incidence),
                      media=self._media(a.reset_index(), int(w))) for w, r in last12.iterrows()]
        last4 = a.iloc[max(pos - 3, 0):pos + 1]
        wks = set(last4.index % 100)
        prev = a[(a.index // 100 < semana // 100) & (a.index % 100).isin(wks)]
        prev_y = prev.groupby(prev.index // 100)

        def var(atual, hist):
            return _f(100 * (atual / hist - 1)) if hist and hist > 0 else None

        doencas = [dict(nome=n, casos_4sem=int(last4[c].sum()),
                        variacao=var(last4[c].sum(), prev_y[c].sum().mean() if len(prev) else None))
                   for c, n in DOENCAS.items()]
        clima = None
        if {"temp_mean", "precip_mm", "rh_mean"} <= set(a.columns) and len(prev):
            clima = dict(temperatura_media=_f(last4.temp_mean.mean()),
                         temperatura_normal=_f(prev.temp_mean.mean()),
                         chuva_mm=_f(last4.precip_mm.sum()),
                         chuva_normal_mm=_f(prev_y.precip_mm.sum().mean()),
                         umidade=_f(last4.rh_mean.mean()), umidade_normal=_f(prev.rh_mean.mean()))
        historico = []
        tot_ano = prev_y.cases_total.sum()
        media_hist = tot_ano.mean() if len(tot_ano) else None
        for ano, c in list(tot_ano.items()) + [(semana // 100, last4.cases_total.sum())]:
            historico.append(dict(ano=int(ano), casos=int(c), variacao=var(c, media_hist)))

        mm = self.man["metrics"]
        extra = {}
        if self.long:  # chave opcional: só existe se há modelo de horizonte longo publicado
            extra["previsao_longa"] = self._previsao_longa(muns, semana, a.reset_index())
        return dict(**extra,
            nivel=nivel, codigo=codigo, nome=nome, uf=uf, populacao=int(pop), semana=semana,
            serie=serie, previsao=previsao, prob_surto=prob, limiar_surto=_f(thr),
            confianca=_f(self.man["coverage_test"]),
            limiares_alerta={k: _f(v) for k, v in self.man.get("alert_thresholds", {}).items()},
            doencas=doencas, clima=clima, vendas=self._vendas(muns, semana),
            historico=historico,
            modelo=dict(nome="XGBoost (casos+clima)", treino=self.man["training_range"],
                        agregacao=("modelo municipal" if nivel == "mun" else
                                   f"soma das previsões de {len(preds)} municípios da UF "
                                   "(prob. de surto = média ponderada pela população)"),
                        metricas=mm))

    def _vendas(self, muns, semana):
        """Classes do SNGPC no último mês fechado antes da semana, vs mês anterior e vs o mesmo
        mês do último ano disponível."""
        s = self._week_start(semana)
        ym = s.year * 12 + s.month - 2
        y, mo = ym // 12, ym % 12 + 1
        d = self.drugs[self.drugs.mun6.isin(muns)]
        g = d.groupby(["year", "month"]).sum(numeric_only=True)
        cols = [c for c in d.columns if c.startswith("drug_") and c != "drug_age_mean"]
        if (y, mo) not in g.index:
            return []
        pm = ((ym - 1) // 12, (ym - 1) % 12 + 1)
        anos = [yy for yy, mm_ in g.index if mm_ == mo and yy < y]
        out = []
        for c in cols:
            cur = g.loc[(y, mo), c]
            vm = 100 * (cur / g.loc[pm, c] - 1) if pm in g.index and g.loc[pm, c] else None
            va = (100 * (cur / g.loc[(max(anos), mo), c] - 1)
                  if anos and g.loc[(max(anos), mo), c] else None)
            out.append(dict(categoria=c.replace("drug_", ""), variacao_mes=_f(vm),
                            variacao_ano=_f(va), referencia=f"{y}-{mo:02d}"))
        return out


def carregar(ml_dir):
    return Preditor(ml_dir)


if __name__ == "__main__":
    here = Path(__file__).parent
    pr = carregar(here)
    out = pr.prever("mun", 250750)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:3000])
    json.dumps(pr.prever("uf", "PB"))  # tem que ser serializável
    # confere com a previsão do notebook (mesmas features → mesmo número)
    ref = here / "artifacts_final" / "previsao_250750.csv"
    if ref.exists():
        nb = pd.read_csv(ref).set_index("horizonte").loc[2, "previsto"]
        mine = pr._prever_mun(250750, pr.man["today"])[2]
        assert abs(np.expm1(mine["y"]) - nb) < 0.15, (np.expm1(mine["y"]), nb)
        print("ok: igual ao notebook", nb)
