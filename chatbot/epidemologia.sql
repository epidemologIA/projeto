-- Banco do chatbot EpidemologIA (serviço epidemologia-db). Roda só na criação do volume; em um banco já existente
-- aplique à mão (é idempotente), na raiz do repositório:
--   docker compose exec -T epidemologia-db psql -U epidemologia -d epidemologia -v ON_ERROR_STOP=1 < chatbot/epidemologia.sql
-- Tabelas: usuarios (pessoa) e farmacias, os dois tipos de cadastro, escolhidos na 1ª pergunta;
-- cadastros_pendentes, que guarda em que pergunta está quem ainda está no meio; e mensagens, o histórico da conversa.
-- A previsão não fica aqui: o chatbot a busca na API do modelo (serviço api).
--
-- O que cada tipo preenche, na ordem em que o bot pergunta (a mesma lista está no node Code "Validar Resposta"):
--   tipo (1ª pergunta)  1 ou pessoa -> fluxo pessoa; 2 ou farmácia -> fluxo farmácia. Não é gravado: só escolhe o fluxo.
--   pessoa     nome (nome e sobrenome) > cidade > estado
--   farmácia   cnpj > nome > email > cidade > estado
-- estado é a sigla (SP). macro_regiao não é perguntada: sai do estado (Norte, Nordeste, Centro-Oeste, Sudeste, Sul).
-- numero é o WhatsApp de quem escreve, só dígitos com DDI (5511999998888), igual a mensagens.telefone: vem do webhook.
-- Para mudar os campos: lista do node, CHECK de campo_atual, colunas destas tabelas e o INSERT do node Salvar Resposta.
-- pessoa; existir a linha = cadastrado (é o que o node Buscar Cadastro procura)
CREATE TABLE IF NOT EXISTS usuarios (
    numero        TEXT PRIMARY KEY,
    nome          TEXT NOT NULL,
    cidade        TEXT NOT NULL,
    estado        TEXT NOT NULL CHECK (estado ~ '^[A-Z]{2}$'),
    macro_regiao  TEXT NOT NULL CHECK (macro_regiao IN ('Norte', 'Nordeste', 'Centro-Oeste', 'Sudeste', 'Sul'))
);

-- farmácia; o CNPJ é a chave, só maiúsculas e dígitos, sem pontuação (a partir de jul/2026 a Receita emite CNPJ com letras nos 12 primeiros)
CREATE TABLE IF NOT EXISTS farmacias (
    cnpj          TEXT PRIMARY KEY CHECK (cnpj ~ '^[A-Z0-9]{12}[0-9]{2}$'),
    nome          TEXT NOT NULL,
    email         TEXT NOT NULL,
    cidade        TEXT NOT NULL,
    estado        TEXT NOT NULL CHECK (estado ~ '^[A-Z]{2}$'),
    macro_regiao  TEXT NOT NULL CHECK (macro_regiao IN ('Norte', 'Nordeste', 'Centro-Oeste', 'Sudeste', 'Sul')),
    -- fora da lista pedida: sem o número o bot não reconhece a farmácia quando ela voltar a escrever; um CNPJ aceita um só número
    numero        TEXT NOT NULL UNIQUE
);

-- controle da conversa de cadastro: uma linha por tentativa, a mais recente 'em_andamento' (no máximo uma por número)
CREATE TABLE IF NOT EXISTS cadastros_pendentes (
    id             BIGSERIAL PRIMARY KEY,
    numero         TEXT NOT NULL,
    campo_atual    TEXT NOT NULL
                   CHECK (campo_atual IN ('tipo', 'nome', 'cidade', 'estado', 'cnpj', 'email')),  -- o que o bot acabou de perguntar: a próxima mensagem do usuário é a resposta; em 'concluido' é o último campo
    respostas      JSONB NOT NULL DEFAULT '{}',    -- o que já foi respondido e aceito: {tipo, nome, cidade, estado, macro_regiao, cnpj, email}; o que não está aqui ainda falta
    status         TEXT NOT NULL DEFAULT 'em_andamento'
                   CHECK (status IN ('em_andamento', 'concluido')),
    criado_em      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- um único cadastro em andamento por número (e a busca do node Buscar Cadastro Pendente usa este índice)
CREATE UNIQUE INDEX IF NOT EXISTS cadastros_pendentes_um_por_numero ON cadastros_pendentes (numero) WHERE status = 'em_andamento';

-- histórico da conversa pelo WhatsApp, a memória do chatbot. O workflow grava aqui as mensagens de quem já é cadastrado (texto ou áudio, com o texto
-- transcrito em texto) e as respostas do bot (de_mim = true, id_alvo = a mensagem respondida); o cadastro fica fora, em cadastros_pendentes.
-- Cada evento é uma linha nova (edição, reação, voto e mensagem apagada
-- apontam para a original por id_alvo). TEXT em vez de VARCHAR(n): um id ou telefone maior que o previsto não derruba o insert.
-- Mídia entra só como metadado: o base64 não é gravado. tamanho_mb é número em MB (1024 × 1024 bytes) com 3 casas.
-- extras (JSONB) guarda o que é específico de cada tipo; não guarda a ordem das chaves, a ordem abaixo é só de documentação:
--   imageMessage          {mime, tamanho_mb}
--   videoMessage          {mime, tamanho_mb, duracao_segundos, gif}
--   audioMessage          {mime, tamanho_mb, duracao_segundos, gravado_na_hora}
--   stickerMessage        {mime, animado}
--   documentMessage       {mime, tamanho_mb, nome_arquivo}
--   locationMessage       {latitude, longitude, nome_lugar, endereco}
--   liveLocationMessage   {latitude, longitude}
--   pollCreationMessageV3 {alternativas[], escolha_unica}
--   pollUpdateMessage     {escolhas[]} com todas as opções marcadas ([] é voto retirado)
--   contactMessage, contactsArrayMessage  {contatos[{nome, telefone, vcard}]}
--   conversation, reactionMessage         sem extras (nulo)
CREATE TABLE IF NOT EXISTS mensagens (
    id           SERIAL PRIMARY KEY,
    id_mensagem  TEXT NOT NULL,
    tipo         TEXT NOT NULL,
    id_alvo      TEXT,
    telefone     TEXT NOT NULL,                -- é o numero de usuarios e farmacias.numero
    de_mim       BOOLEAN NOT NULL,
    texto        TEXT,
    enviado_em   TIMESTAMP NOT NULL,           -- hora da mensagem (messageTimestamp), não do insert, em UTC: to_timestamp(messageTimestamp) AT TIME ZONE 'UTC'
    extras       JSONB,
    UNIQUE (id_mensagem, tipo)                 -- com INSERT ... ON CONFLICT DO NOTHING, reprocessar não duplica
);
-- linha do tempo de um número: WHERE telefone = ... ORDER BY enviado_em
CREATE INDEX IF NOT EXISTS mensagens_telefone_enviado_em ON mensagens (telefone, enviado_em);
