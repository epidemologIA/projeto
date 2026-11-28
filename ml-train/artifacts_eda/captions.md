# Legendas dos gráficos (EDA)

Lacunas dos dados: casos 2017–2026 completos (2016 parcial); sem remédios 2022–2025 (inclui dez/2025); SNGPC só tem remédios controlados (sem paracetamol, dipirona, soro, repelente); sem Google Trends; INMET só 2026 (clima histórico: NASA POWER (2409 municípios)).

**01_nacional_2026_brasil.png** — Brasil: casos semanais de dengue+chik+zika em 2026 (eixo da esquerda em casos e por 100 mil hab.), chuva semanal (INMET) e total de remédios controlados (SNGPC) do último mês fechado. Pico na SE 14 (23605 casos). As 4 primeiras semanas não têm remédio (dez/2025 ausente) e as 2 últimas semanas ainda estão incompletas por atraso de notificação.

**01_nacional_2026_mun-250750.png** — João Pessoa/PB (250750): casos semanais de dengue+chik+zika em 2026 (eixo da esquerda em casos e por 100 mil hab.), chuva semanal (INMET) e total de remédios controlados (SNGPC) do último mês fechado. Pico na SE 10 (152 casos). As 4 primeiras semanas não têm remédio (dez/2025 ausente) e as 2 últimas semanas ainda estão incompletas por atraso de notificação.

**01_nacional_2026_uf-PB.png** — Paraíba (PB): casos semanais de dengue+chik+zika em 2026 (eixo da esquerda em casos e por 100 mil hab.), chuva semanal (INMET) e total de remédios controlados (SNGPC) do último mês fechado. Pico na SE 25 (417 casos). As 4 primeiras semanas não têm remédio (dez/2025 ausente) e as 2 últimas semanas ainda estão incompletas por atraso de notificação.

**02_sazonalidade_anos_brasil.png** — Brasil: casos semanais por semana epidemiológica, um ano por linha (escala log). Semana de pico: 2017: SE 16, 2018: SE 15, 2019: SE 19, 2020: SE 10, 2021: SE 14, 2022: SE 18, 2023: SE 15, 2024: SE 12, 2025: SE 12, 2026: SE 14. Destaques: 2019 e 2025 (epidêmicos) e 2024, o maior ano da série.

**02_sazonalidade_anos_mun-250750.png** — João Pessoa/PB (250750): casos semanais por semana epidemiológica, um ano por linha (escala log). Semana de pico: 2017: SE 12, 2018: SE 18, 2019: SE 22, 2020: SE 31, 2021: SE 26, 2022: SE 23, 2023: SE 15, 2024: SE 11, 2025: SE 16, 2026: SE 10. Destaques: 2019 e 2025 (epidêmicos) e 2024, o maior ano da série.

**02_sazonalidade_anos_uf-PB.png** — Paraíba (PB): casos semanais por semana epidemiológica, um ano por linha (escala log). Semana de pico: 2017: SE 33, 2018: SE 19, 2019: SE 22, 2020: SE 28, 2021: SE 26, 2022: SE 19, 2023: SE 15, 2024: SE 10, 2025: SE 8, 2026: SE 25. Destaques: 2019 e 2025 (epidêmicos) e 2024, o maior ano da série.

**03_por_doenca_brasil.png** — Brasil: casos anuais por doença (escalas diferentes por painel). Dengue = 54–96% do total por ano. 2026 vai só até a SE 43; 2024 é o ano recorde de dengue.

**03_por_doenca_mun-250750.png** — João Pessoa/PB (250750): casos anuais por doença (escalas diferentes por painel). Dengue = 65–99% do total por ano. 2026 vai só até a SE 43; 2024 é o ano recorde de dengue.

**03_por_doenca_uf-PB.png** — Paraíba (PB): casos anuais por doença (escalas diferentes por painel). Dengue = 56–97% do total por ano. 2026 vai só até a SE 43; 2024 é o ano recorde de dengue.

**04_regioes_brasil.png** — Brasil: incidência semanal (casos/100 mil hab.) por macro-região em 2019, 2024 e 2026; picos de tamanho e momento diferentes entre regiões (eixos y independentes: 2024 foi muito maior).

**04_regioes_mun-250750.png** — João Pessoa/PB (250750): incidência semanal dos municípios de PB (faixa P25–P75, mediana, P90) e do estado como um todo, com o município em destaque (cidade pequena = curva ruidosa).

**04_regioes_uf-PB.png** — Paraíba (PB): incidência semanal dos municípios de PB (faixa P25–P75, mediana, P90) e do estado como um todo.

**05_mapa_incidencia.png** — Cada ponto é o centróide de um município, colorido pela incidência acumulada nas SE 1–35 (escala log; cinza = <1/100 mil). Em 2019 a carga se concentra em SP/MG/GO; em 2026 fica mais espalhada pelo Centro-Oeste, interior do Nordeste e Sul. A incidência varia muito entre vizinhos e entre anos.

**06_chuva_defasagem_brasil.png** — Brasil: Spearman entre clima na semana t−k e log(casos) em t (2318 municípios com ≥100 casos; faixa = IQR entre municípios). (A) dentro do município-ano: chuva atinge r≈0.20 em k=9, mas isso inclui o ciclo sazonal comum (chuva e casos sobem juntos no verão). (B) com anomalias, o melhor r da chuva é ≈0.01 (k=5): pouca informação além da sazonalidade.

**06_chuva_defasagem_mun-250750.png** — João Pessoa/PB (250750): Spearman entre clima na semana t−k e log(casos) em t (1 município; faixa = mín–máx entre anos). (A) dentro do município-ano: chuva atinge r≈0.36 em k=8, mas isso inclui o ciclo sazonal comum (chuva e casos sobem juntos no verão). (B) com anomalias, o melhor r da chuva é ≈-0.03 (k=10): pouca informação além da sazonalidade.

**06_chuva_defasagem_uf-PB.png** — Paraíba (PB): Spearman entre clima na semana t−k e log(casos) em t (73 municípios com ≥100 casos; faixa = IQR entre municípios). (A) dentro do município-ano: chuva atinge r≈0.19 em k=11, mas isso inclui o ciclo sazonal comum (chuva e casos sobem juntos no verão). (B) com anomalias, o melhor r da chuva é ≈0.02 (k=11): pouca informação além da sazonalidade.

**07_remedios_vs_casos_brasil.png** — Brasil: participação mensal de antimicrobianos infantis, tramadol e codeína no total de controlados × log(casos), padronizados dentro de cada ano; embaixo, correlação com o remédio defasado L=−2..+2 meses (L<0 = remédio antes; uma linha por região). Spearman do agregado por L=−2..+2: antimicrob. infantil [-0.06, 0.11, 0.2, 0.32, 0.21]; tramadol [-0.2, -0.49, -0.69, -0.8, -0.63]; codeína [0.3, 0.06, -0.08, -0.18, -0.08]. Antimicrobiano infantil acompanha os casos de leve a moderado; tramadol e codeína não sobem junto (no Brasil a % de tramadol cai quando os casos sobem), então não há sinal antecipado claro. SNGPC só tem controlados (sem paracetamol/dipirona).

**07_remedios_vs_casos_mun-250750.png** — João Pessoa/PB (250750): participação mensal de antimicrobianos infantis, tramadol e codeína no total de controlados × log(casos), padronizados dentro de cada ano; embaixo, correlação com o remédio defasado L=−2..+2 meses (L<0 = remédio antes). Spearman do agregado por L=−2..+2: antimicrob. infantil [0.14, 0.25, 0.4, 0.15, -0.3]; tramadol [-0.42, -0.42, -0.38, 0.04, 0.3]; codeína [-0.3, -0.3, -0.25, -0.02, 0.28]. Antimicrobiano infantil acompanha os casos de leve a moderado; tramadol e codeína não sobem junto (no Brasil a % de tramadol cai quando os casos sobem), então não há sinal antecipado claro. SNGPC só tem controlados (sem paracetamol/dipirona).

**07_remedios_vs_casos_uf-PB.png** — Paraíba (PB): participação mensal de antimicrobianos infantis, tramadol e codeína no total de controlados × log(casos), padronizados dentro de cada ano; embaixo, correlação com o remédio defasado L=−2..+2 meses (L<0 = remédio antes). Spearman do agregado por L=−2..+2: antimicrob. infantil [0.37, 0.37, 0.43, 0.14, -0.37]; tramadol [-0.73, -0.67, -0.42, 0.01, 0.37]; codeína [-0.56, -0.55, -0.39, 0.01, 0.46]. Antimicrobiano infantil acompanha os casos de leve a moderado; tramadol e codeína não sobem junto (no Brasil a % de tramadol cai quando os casos sobem), então não há sinal antecipado claro. SNGPC só tem controlados (sem paracetamol/dipirona).

**08_covid_remedios.png** — Total nacional mensal por classe de remédio controlado. A partir de abr/2020 antimicrobianos infantis caem -58%, líquido oral infantil -55% e amoxicilina -35% (azitromicina sobe +48%, tramadol cresce em tendência): quebra de nível da COVID, não das arboviroses — por isso as features de remédio usam desvio relativo à média dos 12 meses anteriores. 2022–2025 sem dado.

**09_atraso_notificacao_brasil.png** — Brasil: fração dos casos finais já registrada d semanas após a semana de sintomas. Em d=0 só 46–57% estão no sistema; em d=2, 92–97%. Por isso o modelo usa a contagem conhecida (nowcast) e as 2 últimas semanas aparecem como incompletas.

**09_atraso_notificacao_mun-250750.png** — João Pessoa/PB (250750): fração dos casos finais já registrada d semanas após a semana de sintomas. Em d=0 só 32–63% estão no sistema; em d=2, 69–99%. Por isso o modelo usa a contagem conhecida (nowcast) e as 2 últimas semanas aparecem como incompletas.

**09_atraso_notificacao_uf-PB.png** — Paraíba (PB): fração dos casos finais já registrada d semanas após a semana de sintomas. Em d=0 só 39–60% estão no sistema; em d=2, 80–98%. Por isso o modelo usa a contagem conhecida (nowcast) e as 2 últimas semanas aparecem como incompletas.

**10_cobertura_dados.png** — Meses com dado por fonte (claro = parcial). Só 2026 tem as três fontes completas; 2022–2025 não têm remédios (e falta dez/2025), out/2021 e nov/2026 de remédios estão incompletos, INMET só existe para 2026; NASA POWER (centróides) cobre o período todo. Sem Google Trends e sem vendas de não controlados.

**11_surtos_base_brasil.png** — Brasil: % de município-semanas (SE 1–35) acima do limiar epidêmico do município, de 1.5% a 30.3% conforme o ano (todos os municípios do nível, não só a amostra de 560 do modelo). O limiar continua baseado só em 2017–2019, igual ao rótulo do modelo, por isso anos grandes como 2024 ficam com taxa alta. A taxa-base muda muito entre anos, então PR-AUC deve ser lida contra a taxa-base do ano de teste.

**11_surtos_base_mun-250750.png** — João Pessoa/PB (250750): % de município-semanas (SE 1–35) acima do limiar epidêmico do município, de 0.0% a 42.9% conforme o ano (todos os municípios do nível, não só a amostra de 560 do modelo). O limiar continua baseado só em 2017–2019, igual ao rótulo do modelo, por isso anos grandes como 2024 ficam com taxa alta. A taxa-base muda muito entre anos, então PR-AUC deve ser lida contra a taxa-base do ano de teste.

**11_surtos_base_uf-PB.png** — Paraíba (PB): % de município-semanas (SE 1–35) acima do limiar epidêmico do município, de 1.5% a 27.6% conforme o ano (todos os municípios do nível, não só a amostra de 560 do modelo). O limiar continua baseado só em 2017–2019, igual ao rótulo do modelo, por isso anos grandes como 2024 ficam com taxa alta. A taxa-base muda muito entre anos, então PR-AUC deve ser lida contra a taxa-base do ano de teste.

**12_correlacao_features.png** — Spearman entre as features semanais da mesma semana no painel de 560 municípios (remédios = último mês fechado). Com log(casos) tudo é fraco: chuva 0.06, orvalho 0.06, temperatura -0.04, % tramadol 0.09. Chuva, orvalho e umidade são bem correlacionados entre si (redundantes); % antimicrobiano infantil e idade média do comprador também (−0.59).

**13_historico_mesmas_semanas_brasil.png** — Brasil: casos semanais de 2026 × média e faixa mín–máx de 2017–2025 na mesma semana (2024, ano recorde, puxa a média para cima). Nas SE 38–41 (últimas 4 confiáveis) 2026 teve 30835 casos, +55% vs. a média dos anos anteriores (19947).

**13_historico_mesmas_semanas_mun-250750.png** — João Pessoa/PB (250750): casos semanais de 2026 × média e faixa mín–máx de 2017–2025 na mesma semana (2024, ano recorde, puxa a média para cima). Nas SE 38–41 (últimas 4 confiáveis) 2026 teve 351 casos, -21% vs. a média dos anos anteriores (442).

**13_historico_mesmas_semanas_mun-310350.png** — Araguari/MG (310350): casos semanais de 2026 × média e faixa mín–máx de 2017–2025 na mesma semana (2024, ano recorde, puxa a média para cima). Nas SE 38–41 (últimas 4 confiáveis) 2026 teve 44 casos, +22% vs. a média dos anos anteriores (36).

**13_historico_mesmas_semanas_mun-520450.png** — Caldas Novas/GO (520450): casos semanais de 2026 × média e faixa mín–máx de 2017–2025 na mesma semana (2024, ano recorde, puxa a média para cima). Nas SE 38–41 (últimas 4 confiáveis) 2026 teve 11 casos, +12% vs. a média dos anos anteriores (10).

**13_historico_mesmas_semanas_uf-PB.png** — Paraíba (PB): casos semanais de 2026 × média e faixa mín–máx de 2017–2025 na mesma semana (2024, ano recorde, puxa a média para cima). Nas SE 38–41 (últimas 4 confiáveis) 2026 teve 634 casos, -19% vs. a média dos anos anteriores (786).

**14_clima_vs_normal_brasil.png** — Brasil: clima das últimas 4 semanas disponíveis de 2026 × normal das mesmas semanas (2017–2025, NASA POWER (2409 municípios)); desvios: temperatura média +0.9; chuva total 4 sem. +13%; umidade relativa -0.5; ponto de orvalho +0.9.

**14_clima_vs_normal_mun-250750.png** — João Pessoa/PB (250750): clima das últimas 4 semanas disponíveis de 2026 × normal das mesmas semanas (2017–2025, NASA POWER (2409 municípios)); desvios: temperatura média +0.8; chuva total 4 sem. -27%; umidade relativa +1.2; ponto de orvalho +1.1.

**14_clima_vs_normal_mun-310350.png** — Araguari/MG (310350): clima das últimas 4 semanas disponíveis de 2026 × normal das mesmas semanas (2017–2025, NASA POWER (2409 municípios)); desvios: temperatura média +1.3; chuva total 4 sem. -22%; umidade relativa -4.2; ponto de orvalho +0.6.

**14_clima_vs_normal_mun-520450.png** — Caldas Novas/GO (520450): clima das últimas 4 semanas disponíveis de 2026 × normal das mesmas semanas (2017–2025, NASA POWER (2409 municípios)); desvios: temperatura média +1.5; chuva total 4 sem. +11%; umidade relativa -4.3; ponto de orvalho +0.6.

**14_clima_vs_normal_uf-PB.png** — Paraíba (PB): clima das últimas 4 semanas disponíveis de 2026 × normal das mesmas semanas (2017–2025, NASA POWER (2409 municípios)); desvios: temperatura média +1.2; chuva total 4 sem. -43%; umidade relativa -2.4; ponto de orvalho +0.4.

**15_remedios_variacao_brasil.png** — Brasil: variação das vendas SNGPC em out/2026 (último mês fechado; nov/2026 parcial) vs. o mês anterior e vs. out/2020 (sem 2022–2025 e out/2021 parcial, então o mesmo mês do último ano anterior completo). Só remédios controlados: sem paracetamol, dipirona, soro ou repelente; sem Google Trends. A comparação anual cobre 6 anos de crescimento do mercado e o pós-COVID, então não isola efeito de arboviroses.

**15_remedios_variacao_mun-250750.png** — João Pessoa/PB (250750): variação das vendas SNGPC em out/2026 (último mês fechado; nov/2026 parcial) vs. o mês anterior e vs. out/2020 (sem 2022–2025 e out/2021 parcial, então o mesmo mês do último ano anterior completo). Só remédios controlados: sem paracetamol, dipirona, soro ou repelente; sem Google Trends. A comparação anual cobre 6 anos de crescimento do mercado e o pós-COVID, então não isola efeito de arboviroses.

**15_remedios_variacao_mun-310350.png** — Araguari/MG (310350): variação das vendas SNGPC em out/2026 (último mês fechado; nov/2026 parcial) vs. o mês anterior e vs. out/2020 (sem 2022–2025 e out/2021 parcial, então o mesmo mês do último ano anterior completo). Só remédios controlados: sem paracetamol, dipirona, soro ou repelente; sem Google Trends. A comparação anual cobre 6 anos de crescimento do mercado e o pós-COVID, então não isola efeito de arboviroses.

**15_remedios_variacao_mun-520450.png** — Caldas Novas/GO (520450): variação das vendas SNGPC em out/2026 (último mês fechado; nov/2026 parcial) vs. o mês anterior e vs. out/2020 (sem 2022–2025 e out/2021 parcial, então o mesmo mês do último ano anterior completo). Só remédios controlados: sem paracetamol, dipirona, soro ou repelente; sem Google Trends. A comparação anual cobre 6 anos de crescimento do mercado e o pós-COVID, então não isola efeito de arboviroses.

**15_remedios_variacao_uf-PB.png** — Paraíba (PB): variação das vendas SNGPC em out/2026 (último mês fechado; nov/2026 parcial) vs. o mês anterior e vs. out/2020 (sem 2022–2025 e out/2021 parcial, então o mesmo mês do último ano anterior completo). Só remédios controlados: sem paracetamol, dipirona, soro ou repelente; sem Google Trends. A comparação anual cobre 6 anos de crescimento do mercado e o pós-COVID, então não isola efeito de arboviroses.

**16_ranking_uf.png** — Incidência acumulada nas SE 1–41 de 2026 por estado × média das mesmas semanas em 2017–2025 (traço; 2024, ano recorde, puxa a média para cima). 6 de 27 estados estão acima da própria média; maior 2026: GO (1730/100 mil).

**17_ranking_mun_PB.png** — Paraíba: os 20 municípios com maior aumento absoluto de incidência acumulada (SE 1–41) em 2026 vs. a média de 2017–2025; o texto mostra casos e as duas incidências (municípios pequenos sobem no ranking com poucos casos).

