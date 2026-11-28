#!/bin/sh
# Roda uma vez, antes do n8n subir: cria no n8n as credenciais vindas do .env (com os mesmos IDs que os workflows
# referenciam, então os nodes já nascem ligados) e importa os workflows. Depois disso nada é sobrescrito, e o que você
# mudar no editor do n8n fica. Para refazer a importação (sobrescreve): docker compose run --rm -e FORCE=1 n8n-init
set -eu

MARCA=/home/node/.n8n/.chatbot-importado
if [ -f "$MARCA" ] && [ -z "${FORCE:-}" ]; then
  echo "init: credenciais e workflows já importados; nada a fazer (FORCE=1 refaz)"
  exit 0
fi

umask 077
node -e '
const e = process.env;
const c = (id, name, type, data) => ({ id, name, type, data });
console.log(JSON.stringify([
  c("LHvfTkOrG1obBIZ2", "EpidemologIA-Postgres", "postgres", {
    host: "epidemologia-db", port: 5432, database: "epidemologia", user: "epidemologia",
    password: e.EPIDEMOLOGIA_DB_PASSWORD, ssl: "disable" }),
  c("x18YRF11xqRBtmhB", "Evolution account", "evolutionApi", {
    "server-url": "http://evolution-api:8080", apikey: e.EVOLUTION_API_KEY }),
  c("XA8YVcAbjUpShKHp", "Google Gemini(PaLM) Api account", "googlePalmApi", {
    host: "https://generativelanguage.googleapis.com", apiKey: e.GEMINI_API_KEY }),
  c("rbbA2I0IHOseZq2Z", "TypeSafe AI account", "typeSafeAiApi", { apiKey: e.TYPESAFE_API_KEY }),
  c("b0mrkzqsEJOXj28o", "OpenAI account", "openAiApi", {
    apiKey: e.OPENAI_API_KEY || "", url: "https://api.openai.com/v1" }),
  c("Gpd8JG3AAOCHzbEP", "SMTP epidemIA", "smtp", {
    host: e.SMTP_HOST, port: Number(e.SMTP_PORT), secure: e.SMTP_SECURE === "true",
    user: e.SMTP_USER || "", password: e.SMTP_PASSWORD || "" }),
]));
' > /tmp/credenciais.json

n8n import:credentials --input=/tmp/credenciais.json
n8n import:workflow --separate --input=/workflows
rm -f /tmp/credenciais.json
touch "$MARCA"
echo "init: credenciais e workflows importados"
