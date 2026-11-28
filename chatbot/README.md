# Chatbot de WhatsApp (EpidemologIA)

Chatbot de WhatsApp feito no **n8n**, em cima da API e do modelo deste repositório. Quem escreve sem cadastro responde a um
cadastro pelo próprio WhatsApp, como **pessoa** ou como **farmácia**. Quem já é cadastrado **consulta a previsão de dengue,
chikungunya e zika** de um lugar e pergunta onde buscar atendimento.

Tudo sobe junto com o site e a API: `docker compose up -d --build` na raiz do repositório (o `.env` liga a camada do chatbot).

| Serviço | O que é | Acesso no PC |
|---|---|---|
| `n8n` + `runners` | n8n 2.x e o runner externo dos Code nodes; os workflows já vêm importados | http://localhost:5678 |
| `n8n-init` | roda uma vez antes do n8n: cria as credenciais do `.env` e importa os workflows | — |
| `evolution-api` (+ `evolution-postgres`, `evolution-redis`) | WhatsApp: recebe as mensagens e as manda para o webhook do n8n | http://localhost:8081/manager |
| `epidemologia-db` | Postgres só do chatbot: cadastros e histórico da conversa | `127.0.0.1:5436` |
| `api`, `db`, `mailpit`, `web` | os do projeto: API do modelo, banco, caixa de e-mail de teste e site | `:8000`, `:5433`, `:8025`, `:8080` |

| Arquivo | Para quê |
|---|---|
| [`docker-compose.yml`](docker-compose.yml) | serviços do chatbot (junto com o da raiz, via `COMPOSE_FILE` do `.env`) |
| [`Dockerfile`](Dockerfile) | n8n + os nodes da comunidade `n8n-nodes-evolution-api` e `@typesafe-ai/n8n-nodes-typesafe-ai` |
| [`init.sh`](init.sh) | cria as credenciais e importa os workflows na primeira subida |
| [`epidemologia.sql`](epidemologia.sql) | tabelas do `epidemologia-db`; rodam sozinhas na primeira subida do banco |
| [`workflows/EpidemologIA.json`](workflows/EpidemologIA.json) | o chatbot |
| [`workflows/Enviar-Email.json`](workflows/Enviar-Email.json) | formulário que manda por e-mail o relatório PDF de uma farmácia |

## Rodando

Na raiz do repositório (o modelo vem por Git LFS: veja o README da raiz).

```bash
cp .env.example .env
# preencha o .env: os 4 segredos (comandos no próprio arquivo) e as chaves GEMINI_API_KEY e TYPESAFE_API_KEY
docker compose up -d --build
docker compose logs -f n8n-init n8n      # n8n-init termina com "credenciais e workflows importados"
```

A API leva ~45 s para carregar o modelo; até lá o bot responde que o modelo está indisponível.

1. **n8n:** abra http://localhost:5678 e crie a conta de dono (primeiro acesso). Os workflows **EpidemologIA** e **Enviar-Email**
   já estão lá, com as credenciais ligadas. Abra o **EpidemologIA** e publique/ative (botão no canto superior direito): só ativo
   ele responde no endereço de produção do webhook.
2. **WhatsApp:** crie a instância na Evolution já com o webhook apontando para o n8n (o nome da instância é livre) e escaneie o
   QR code no manager, em http://localhost:8081/manager (entre com a `EVOLUTION_API_KEY`):

   ```bash
   set -a; . ./.env; set +a
   curl -X POST http://localhost:8081/instance/create \
     -H "apikey: $EVOLUTION_API_KEY" -H 'Content-Type: application/json' \
     -d '{"instanceName":"epidemologia","integration":"WHATSAPP-BAILEYS","qrcode":true,
          "webhook":{"url":"http://n8n:5678/webhook/5438350f-cc46-4ff4-a23a-23f045d64729",
                     "byEvents":false,"base64":true,"events":["MESSAGES_UPSERT"]}}'
   ```

   O webhook é do evento de mensagens recebidas, **com o áudio em base64** (para a transcrição). Se a instância já existir,
   ajuste o webhook no manager com os mesmos valores.
3. **Teste:** mande uma mensagem do WhatsApp para o número conectado. Quem não tem cadastro recebe as perguntas do cadastro;
   depois, por exemplo, *"vai aumentar a dengue na minha cidade?"*, *"e em Campina Grande daqui a 3 semanas?"* ou
   *"como está a Paraíba?"*.

### Credenciais

O `n8n-init` cria estas credenciais a partir do `.env`, com os mesmos IDs que os workflows referenciam:

| Credencial no n8n | Tipo | De onde vem |
|---|---|---|
| `EpidemologIA-Postgres` | Postgres | `epidemologia-db`, banco e usuário `epidemologia`, senha `EPIDEMOLOGIA_DB_PASSWORD` |
| `Evolution account` | Evolution API | `http://evolution-api:8080` e `EVOLUTION_API_KEY` |
| `Google Gemini(PaLM) Api account` | Google Gemini(PaLM) Api | `GEMINI_API_KEY`: o texto do bot (Extrair Local, Resposta Previsão, Resposta Atendimento e Atendimento Direto) |
| `TypeSafe AI account` | TypeSafe AI API | `TYPESAFE_API_KEY`: o classificador de intenção (Classificar Intenção, modelo `jev-latest`) |
| `OpenAI account` | OpenAI | `OPENAI_API_KEY` (opcional): só a transcrição de áudio (node Transcrever Áudio) |
| `SMTP epidemIA` | SMTP | `SMTP_*`: padrão é o Mailpit do compose (nada é entregue); veja o `.env.example` para o Gmail |

Isso acontece **uma vez** (marcador no volume `n8n_data`): o que você mudar depois no n8n, credenciais ou workflows, fica, e o `.env` não
sobrescreve. Para reimportar tudo (sobrescreve): `docker compose run --rm -e FORCE=1 n8n-init`.

### Operação

```bash
docker compose ps                         # status
docker compose logs -f n8n                # execuções e erros do n8n
docker compose logs -f evolution-api      # WhatsApp
docker compose exec epidemologia-db psql -U epidemologia -d epidemologia    # banco do chatbot
docker compose down                       # para tudo (os volumes ficam)
```

⚠️ `docker compose down -v` **apaga os volumes**: workflows e credenciais do n8n, cadastros e histórico do chatbot, a sessão do WhatsApp
(vai pedir QR code de novo) e o banco da API (farmácias e usuários do site). Em um banco que já existe, aplique as tabelas com o comando do cabeçalho do [`epidemologia.sql`](epidemologia.sql).
Para trocar a versão do n8n, mude `N8N_VERSION` no `.env` e rode `docker compose up -d --build`.

Os workflows do repositório são a cópia de referência. Se você os editar no n8n, exporte de volta para `chatbot/workflows/`.

## Cadastro

A 1ª pergunta escolhe o fluxo (`1` pessoa, `2` farmácia). `macro_regiao` não é perguntada: sai do estado.

| Tipo | Tabela (chave) | Perguntas, em ordem |
|---|---|---|
| Pessoa | `usuarios` (`numero`) | nome, cidade, estado |
| Farmácia | `farmacias` (`cnpj`) | cnpj, nome, email, cidade, estado |

- `numero` é o WhatsApp de quem escreve, só dígitos com DDI. Em `farmacias` ele é uma coluna a mais (`numero`, única), para o bot reconhecer a farmácia quando ela voltar a escrever.
- `cadastros_pendentes` guarda, por número, a pergunta em aberto (`campo_atual`) e o que já foi respondido (`respostas`); a próxima mensagem é a resposta dela.
- `mensagens` é o histórico da conversa de quem já é cadastrado, usado como memória do chatbot (ver Consulta). O cadastro não passa por ela: o que a pessoa responde fica só em `cadastros_pendentes`.
- Toda mensagem do cadastro começa com o cabeçalho `📝 *Cadastro* · etapa X de N` (o total só aparece depois do tipo: 4 etapas para pessoa, 6 para farmácia); erros levam ⚠️ e a conclusão ✅. O menu de tipo usa 1️⃣ e 2️⃣, e quem responde com o emoji é entendido. O menu existe em dois lugares, o node **Enviar texto1** (1ª vez) e `CAMPOS.tipo` do **Validar Resposta** (re-pergunta após erro): ao mudar um, mude o outro.
- Perguntas e validações ficam no node **Validar Resposta**. Para mudar os campos: esse node, o `CHECK` de `campo_atual`, as colunas das tabelas e o `INSERT` do node **Salvar Resposta**.

## Respostas do chatbot (quem já é cadastrado)

Texto digitado ou áudio transcrito (node **Texto-Final**) → **Classificar Intenção** (node TypeSafe, devolve o rótulo em `answers.intencao.choice`: `previsao_local`, `ajuda_capacidades`, `saudacao_social`, `buscar_atendimento` ou `fora_de_escopo_ou_ofensivo`) → **Roteador por Intenção**: `previsao_local` (a situação de UM lugar, agora ou numa data) segue para a API do modelo; `buscar_atendimento` segue para a busca de hospitais; os outros rótulos (e um rótulo não reconhecido) vão para o **Atendimento Direto**, que responde sem consultar nada (saudação, dúvida sobre a plataforma, comparação entre cidades, ofensa, assunto alheio, dados de clima ou de venda de remédios, dados de terceiros). **A fonte da verdade é o modelo de previsão, via API.** Memória da conversa, reação e emojis valem para todas as rotas.

- **Previsão de um lugar (API do modelo):** usa a API Flask deste repositório (`backend/`, serviço `api`; sem autenticação, só `GET`). **Extrair Local** (Gemini, JSON) acha na mensagem o lugar e a data; **Normalizar Local** valida (só letras, UF válida, data plausível) e usa a cidade/UF do cadastro quando a mensagem não cita lugar; **Buscar Município** resolve o código IBGE (`/api/previsoes/municipios?nome=&uf=`); **Escolher Município** pergunta qual quando o mesmo nome existe em mais de um estado (ex.: Santana); **Buscar Previsão** chama `/api/previsoes/municipios/<mun6>` (ou `/estados/<UF>`), **sem** `semana`; **Formatar Previsão** deriva o nível de alerta pela regra do backend (`prob_surto` contra os `limiares_alerta` calibrados do modelo, pelo pico da previsão, igual ao relatório), **descarta `clima`, `vendas`, `historico` e `modelo`** e escolhe o modelo pela data; **Resposta Previsão** (Gemini) escreve a mensagem curta. 404 (município sem modelo: a busca lista municípios que não têm), 422, 503 e API fora do ar viram mensagens, não erros.
- **Qual modelo responde (pela data da pergunta):** os horizontes contam a partir da **última semana com dados** (`semana` do JSON, hoje a 202642), não de hoje. O **Formatar Previsão** calcula quantas semanas à frente dos dados (n) a data pedida está: n ≤ 0, o valor **observado** da série (12 semanas); n de 1 a 4, o **modelo de n semanas** (o de 4 é o de 1 mês); n = 26, o **modelo longo** (`previsao_longa`, bloco de 4 semanas em torno de t+26); n de 5 a 25, uma **estimativa** por interpolação entre o modelo de 4 e o de 26 (razão contra a média histórica x média histórica; intervalo em escala log, que abre), com aviso de baixa confiança; n acima de 26, o de 26 mantido (o mais próximo) com baixa confiança, e **muito baixa** acima de 52 (a equipe concluiu que acima de 26 semanas nenhum modelo supera a média histórica). Sem data, a resposta traz as 4 semanas e o longo prazo. A `prob_surto` da API é a de 2 semanas à frente dos dados. Como o snapshot ainda vai até a SE 42, quase toda pergunta de hoje cai nas estimativas; com dados atualizados os modelos de 1 a 4 semanas passam a responder.
- **Modelo de linguagem (latência):** o **Extrair Local** e a **Resposta Previsão** usam `gemini-3.5-flash-lite`. Medido em 28/11/2026 com a chave do time, uma chamada por vez: o `gemini-3-flash-preview` devolveu 429 em 6 de 6 chamadas (e levou 33 s e 16 s na execução lenta), o `gemini-3.5-flash` levou 57 s e 260 s ou deu 503, o `gemini-2.5-flash` deu 404, e o `3.5-flash-lite` acertou todas: 1,1 s na extração e 1,7 s na resposta, com o molde respeitado. Os modelos GPT testados (`gpt-6-luna`, `gpt-6.1-terra`, `gpt-5.4-mini` e `-nano`, `gpt-4.1-mini`, `gpt-4o-mini`) ficaram em 2 a 6 s e a maioria errou o molde da resposta (negrito duplo, rótulo vazado, modo trocado). **Resposta Atendimento** e **Atendimento Direto** ainda usam o `gemini-3-flash-preview` e têm o mesmo risco de 429 e lentidão.
- **Runner de código:** o launcher encerra o runner após 15 s ocioso (`N8N_RUNNERS_AUTO_SHUTDOWN_TIMEOUT`, padrão 15) e cada reinício custa ~1 s no próximo node Code (visto em **Gerar Extras da Mensagem** e **Normalizar Local**). `N8N_RUNNERS_AUTO_SHUTDOWN_TIMEOUT=0` no serviço `runners` do compose evita.
- **Modelos (`ml-train/`):** XGBoost por horizonte, h1 a h4 (PR-AUC 0,81 / 0,77 / 0,74 / 0,71 contra 0,105 de linha de base, intervalo de 10% a 90% cobrindo ~80%) e h26 (PR-AUC 0,380 contra 0,367 da média histórica), 2.409 municípios, limiares de alerta calibrados. Os binários vêm por **Git LFS** (ver o README da raiz).
- Para testar no n8n (workflow inativo): abra o workflow, **Execute workflow** e mande, do WhatsApp de um número cadastrado, por exemplo *"vai aumentar a dengue na minha cidade?"*, *"como estará a dengue aqui no mês que vem?"* (estimativa), *"e em Campina Grande daqui a 3 semanas?"* ou *"como está a Paraíba?"*.
- Falha do classificador (item com `error`, regra **Falha** do roteador), do LLM ou da busca vão para o **Aviso Falha**, que sugere exemplos de pergunta.
- **Endereço da API:** a constante `API` no topo do código de **Normalizar Local** é `http://api:8000`: o serviço `api` do compose, alcançado pela rede do compose. Para usar uma API de fora do compose, troque-a nesse node e em **Preparar Consulta** (Enviar-Email) por um endereço alcançável **de dentro do container** (`localhost` não serve). A API não tem autenticação: não a exponha fora do seu PC.
- Emojis discretos: ⚠️ nos avisos de falha; nas respostas do Gemini o prompt limita a 2 ou 3 por mensagem (bolinha 🟢🟡🟠🔴 no nível de alerta, 📈 e 📉 para aumento e queda, 👋 na saudação).
- **Atendimento (OpenStreetMap):** `buscar_atendimento` cobre "como me trato?", "o que faço com febre e dor no corpo?" e "onde posso ser atendido?". **Localizar Cidade** geocodifica `cidade, UF, Brasil` (a do cadastro) no Nominatim; **Cidade Localizada?** pula a busca se não achar; **Aguardar 1s** respeita o limite do Nominatim (1 requisição por segundo); **Buscar Hospitais** procura `hospital` numa caixa de ~10 km ao redor do centro; **Formatar Hospitais** guarda os 3 mais perto, só com nome e sem repetição (com endereço, telefone, município e marca de emergência; a distância só ordena e não há link de mapa, para a mensagem ficar curta); **Resposta Atendimento** (Gemini) escreve a mensagem curta (cerca de 9 linhas, por um molde fixo no prompt: uma frase de abertura, uma de sinais de piora, os hospitais em uma linha cada e o crédito) sem diagnosticar nem indicar remédio, com a orientação geral do prompt (procurar atendimento, não se automedicar, sinais de piora, SAMU 192, Disque Saúde 136) e o crédito "© colaboradores do OpenStreetMap". Falha na busca não derruba a resposta: ela orienta SAMU, UPA e UBS. Os textos do OSM são editáveis por qualquer pessoa: o código os limpa e o prompt os trata só como dado.
- O Overpass público foi testado e descartado (estourou 25 s e respondeu 502 por excesso de carga); o Nominatim respondeu em 1 a 2 s.
- **Reação de "processando":** ao receber texto ou áudio de quem já é cadastrado, **Reagir Processando** põe ⏳ na mensagem da pessoa (via `sendReaction` do Evolution, com `fromMe = false`), antes de qualquer LLM; imagem, figurinha e outros tipos que o fluxo ignora não recebem reação. Depois da resposta, **Concluir Reação** troca por ✅ (ou ⚠️ se a resposta foi o **Aviso Falha**): o node do Evolution recusa emoji vazio, então não dá para só remover a reação, e uma nova reação substitui a anterior. Áudio que falha na transcrição agora cai no **Aviso Falha**, em vez de morrer calado com o ⏳. Se a reação falhar, a resposta segue normalmente.
- **Memória da conversa** (tabela `mensagens`): cada mensagem recebida (texto, ou o texto transcrito do áudio, com os dados do áudio em `extras`) é gravada por **Gravar Mensagem Recebida** e cada resposta do bot por **Gravar Resposta do Bot**. **Buscar Histórico** traz as últimas 6 do telefone, sem a atual, e **Formatar Histórico** as monta como `- Usuário: …` / `- Assistente: …` para os prompts do classificador, do SQL, da resposta e do atendimento direto. Assim "e em Recife?" ou "e na semana que vem?" herdam a doença, a cidade e o período da pergunta anterior.
- `enviado_em` é gravado em UTC a partir do `messageTimestamp` (o `date_time` do webhook vem em hora local rotulada de `Z`, não serve). Webhook repetido da mesma mensagem é descartado em **Gravar Mensagem Recebida** (`ON CONFLICT DO NOTHING`, sem linha de retorno), então o fluxo para ali.
- Privacidade: `mensagens` guarda o texto da conversa e não há prazo de retenção nem limpeza. Defina uma antes de sair do teste.

## Limites conhecidos

- A previsão é de **arboviroses somadas** (dengue + chikungunya + zika); não há previsão por doença: por doença o bot mostra só os casos das últimas 4 semanas e a variação sobre a média histórica. O modelo de 26 semanas só supera de leve a média histórica e tem faixa muito larga; as datas além dele são estimativas de baixa confiança.
- O snapshot de dados vai até a **SE 42** (18 a 24/10/2026): os horizontes de 1 a 4 semanas (SE 43 a 46) já passaram em relação a hoje, e a resposta usa datas e avisa isso. Uma atualização dos dados faz os modelos curtos voltarem a responder as perguntas de hoje.
- `limiares_alerta` vem preenchido (calibrado pelo modelo; chaves `surto`, `alerta` e `atencao`, conferidas em `montagem.py` do backend) e é o que **Formatar Previsão** usa; sem eles, 0,7 / 0,5 / 0,3. O nível usa a `prob_surto` de 2 semanas, então vale para esse horizonte.
- Comparar cidades, ranking e "onde há alerta" **não existem**: o bot mostra um lugar por vez e explica isso.
- A tendência ("subindo", "caindo") compara a média das 4 últimas semanas com as 4 anteriores, com corte de 10%: regra nossa, não do backend.
- `clima` e `vendas` chegam no JSON da API e são descartados no **Formatar Previsão** (decisão de não mostrar clima nem venda de remédios).
- A reação ⏳ é posta antes da trava de mensagem repetida (**Gravar Mensagem Recebida**). Se o webhook for reenviado depois que a primeira execução já trocou para ✅, a repetição põe ⏳ de novo e para na trava, e o ⏳ fica. Só acontece com reenvio tardio.
- Hospitais: vêm do OpenStreetMap, sem garantia de estarem atualizados, de atenderem dengue ou de estarem abertos (o prompt pede para confirmar por telefone). A busca é perto do **centro da cidade do cadastro**, não da pessoa, e em cidade pequena pode trazer hospitais de cidades vizinhas (o prompt informa o município). Se nada for achado em ~10 km, a resposta cai na orientação de SAMU, UPA e UBS.
- O Nominatim público pede um `User-Agent` que identifique a aplicação e limita o uso a 1 requisição por segundo. Os nodes HTTP usam um nome genérico (`n8n-whatsapp-bot/1.0`); em produção troque por um com o seu contato e considere hospedar o seu Nominatim.
- O texto de orientação em saúde do prompt de **Resposta Atendimento** é geral e deve ser revisado por quem for da área da saúde antes de sair do teste.
- A consulta só trata mensagem de texto e áudio: texto com link ou resposta a outra mensagem (`extendedTextMessage`), imagem e figurinha não recebem resposta.
- Um CNPJ aceita um só número de WhatsApp. Um segundo número que tente cadastrar o mesmo CNPJ não é reconhecido e volta a receber o cadastro.
- Se o webhook for reenviado durante o cadastro, a resposta pode avançar duas perguntas (na consulta já há proteção, ver Memória da conversa).


## Relatório por e-mail (workflow `Enviar-Email`)

Formulário (`/form/enviar-email`: CNPJ da farmácia, Para, assunto e mensagem opcionais) → **Buscar Relatório** (`GET /api/relatorios/farmacias/<cnpj>`: a API roda a previsão do modelo para o município da farmácia cadastrada nela e monta o JSON do relatório) → **Gerar PDF** (`POST /api/relatorios/pdf`, com o template LaTeX da API) → **Montar E-mail** (assunto, corpo e avisos) → **Enviar E-mail** (SMTP, credencial `SMTP epidemIA`, de `epidemiahackia@gmail.com`, PDF anexo; por padrão o e-mail cai no Mailpit, http://localhost:8025, e não é entregue) → **Concluir Formulário** (tela final com o resultado e as observações). Qualquer falha (CNPJ não cadastrado, API fora do ar, PDF, SMTP) cai numa tela de erro e **nenhum e-mail sai**. Com o SMTP do Gmail configurado, cada envio manda e-mail de verdade: o workflow vem inativo; no editor, **Execute workflow** abre o formulário de teste, e ativá-lo publica `/form/enviar-email`.

- **O relatório usa a previsão de 1 mês** (modelos h1 a h4: a curva e a Tabela 2 trazem as 4 semanas, SE 43 a 46 hoje) e o **layout do template da API** (`backend/app/relatorios/templates/relatorio_farmacia.tex.j2`), não replicado aqui, e ele se adapta sozinho a dado ausente: seção de Google Trends omitida (o backend deixa `buscas` vazio, "nunca inventar"), macrorregião fora da capa se não cadastrada, metodologia sem "buscas", recomendações de estoque estimadas da previsão de casos (as vendas são só de medicamentos controlados). O **Montar E-mail** repete essas lacunas, e a janela dos dados, em "Observações desta edição" no corpo do e-mail e na tela final.
- **Precisa de compilador LaTeX no servidor da API.** A imagem Docker da API já traz o TeX Live; sem ele (API fora do Docker) a API responde 503 e o formulário mostra "Não foi possível gerar o PDF".
- Usa o mesmo endereço da API do chatbot: a constante `API` no node **Preparar Consulta**.
- A farmácia precisa estar cadastrada **na API** (site ou `POST /api/farmacias`, exemplo no [`how_to_run.md`](../how_to_run.md)), não só na tabela `farmacias` do banco do chatbot: são cadastros separados.
