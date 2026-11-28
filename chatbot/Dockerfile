ARG N8N_VERSION
FROM n8nio/n8n:${N8N_VERSION}

# Nodes da comunidade que os workflows usam (WhatsApp pela Evolution API e o classificador TypeSafe AI),
# instalados onde o n8n os procura (~/.n8n/nodes), como se tivessem vindo pela tela de Community Nodes.
# O volume n8n_data recebe esta pasta quando é criado; num volume que já existe use a tela de Community Nodes.
# As flags são as que o próprio n8n usa nessa tela: sem --ignore-scripts o npm tenta compilar o isolated-vm,
# e a imagem não tem Python nem compilador.
USER root
RUN mkdir -p /home/node/.n8n/nodes && cd /home/node/.n8n/nodes \
 && echo '{"name":"installed-nodes","private":true,"dependencies":{}}' > package.json \
 && npm install --no-audit --no-fund --omit=dev --ignore-scripts --legacy-peer-deps --bin-links=false --install-strategy=shallow \
      n8n-nodes-evolution-api@1.0.4 \
      @typesafe-ai/n8n-nodes-typesafe-ai@0.10.0 \
 && chown -R node:node /home/node/.n8n
USER node
