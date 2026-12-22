# IoT Cloud Monitor — aluno-4118
EMPREENDAIoT | Módulo 4.7 | Projeto final integrador

Monitoramento de temperatura e umidade de sensores inteiramente fictícios. As rotas do Lab 1 são preservadas. O projeto separa API, fila de mensagens, trabalhador e banco de dados; nenhum dado pessoal real ou segredo integra os eventos.

## Arquitetura
```mermaid
flowchart LR
  S["Simulador Python"] -->|"AMQP, event_id, confirm"| Q["RabbitMQ: iot.events"]
  Q -->|"Streaming, ACK manual"| C["Consumidor Python + modelo gaussiano"]
  C -->|"INSERT transacional"| P[("PostgreSQL: readings")]
  Q -->|"reject requeue=false"| D["DLQ: iot.invalid"]
  P --> B["Batch: relatorio agregado"]
  P --> A["API Flask /summary"]
  A -->|"HTTPS"| U["Cliente"]
```

## Inicialização local (Docker Compose v2)
Requer Docker, Compose, Python 3 para as verificações e curl. No terminal Linux/Cloud Shell, gere as senhas locais uma vez, sem mostrá-las:
```bash
umask 077
if [ ! -f .env ]; then
  printf 'DB_PASSWORD=%s\nRABBITMQ_PASSWORD=%s\n' "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" > .env
fi
docker compose up -d --build --wait db broker api consumer
bash evidencias.sh
docker compose run --rm -T --no-deps consumer python batch.py
```
O script de evidências envia quatro entregas (duas únicas válidas, uma duplicada e uma inválida); compara o resumo antes/depois, exige aumento de 2 eventos, 1 anomalia e 1 mensagem em DLQ. O log real ignorado pelo Git é `evidencias-aluno-4118.txt`. Não publique arquivos .env, variáveis do Railway, logs privados ou credenciais. Para parar sem apagar dados: `docker compose down`.

## Contrato HTTP
| Método | Rota | Resultado |
|---|---|---|
| GET | /health | 200 com status e identificador |
| PUT | /devices/aluno-4118 | 400 se `nome` ausente/inválido; 200 se válido; validação simulada, sem estado |
| GET | /summary | 200 com total, sensores, anomalias, médias e instante do último processamento; 503 se banco não estiver disponível |
Cabeçalho X-Aluno: aluno-4118. Somente GET e a validação simulada estão expostos publicamente. Banco e RabbitMQ permanecem em rede privada. A API não mantém sessão nem estado de negócio em memória; os dados são recuperados do PostgreSQL.

## Testes e evidências
```bash
python -m pip install -r requirements.txt pytest
python -m pytest -v
```
GitHub Actions executa testes unitários e depois constrói o Compose, verifica 200/400 via curl, histórico da imagem, usuário não-root e resumo de eventos. Baixe o artefato da execução bem-sucedida em Actions. O job de registry publica a imagem versionada `ghcr.io/nilmarrom/iot-cloud-monitor-4118:1.0.0` somente após testes e integração na main. O acesso ao pacote depende de sua visibilidade no GHCR. Não confunda o endpoint local ao runner com o endpoint publicado na internet.

## Decisões de arquitetura
- PaaS (Railway): mantém deploy e infraestrutura gerenciada separados do código; portas públicas apenas na API. Deploy a partir de imagem construída do Dockerfile, com servidor WSGI Gunicorn. Branch de desenvolvimento e pull request permitem testar antes da main.
- Banco relacional persistente PostgreSQL: chave primária event_id e INSERT ON CONFLICT DO NOTHING em uma transação. Uma mensagem redeliver após falha de ACK não duplica o efeito; commit acontece antes de ACK. Erros transitórios retornam a mensagem à fila; evento malformado é rejeitado sem requeue e enviado à DLQ. Não há promessa de exactly-once na rede; há efeito idempotente na persistência.
- Mensageria RabbitMQ: filas duráveis, mensagens persistentes e confirmação de publicação. DLQ configurada em exchange separada; nesta implantação didática de nó único, a durabilidade não substitui backup ou alta disponibilidade.
- IA: detecção estatística de anomalias com modelo gaussiano univariado. Treinamento batch sobre 400 amostras sintéticas, semente 4118; média e desvio-padrão de cada variável. No consumo streaming calcula-se o maior desvio padronizado; 3 ou mais sinaliza anomalia. O limiar é didático, não calibrado em sensores reais. Batch posterior: agregação SQL sobre a janela acumulada, exportada por batch.py.
- Container: imagem versionada api-rest-aluno-4118:1.0.0, dependências em camada cacheável antes dos fontes, usuário appuser, processo sem privilégios, sem arquivos de credenciais no build.
- Custo: hipótese de 0,05 vCPU e 0,75 GB de RAM médios agregados durante um mês, dois volumes totalizando 1 GB e tráfego externo de 1 GB. A título de planejamento: US$ 1,00 CPU + US$ 7,50 RAM + US$ 0,15 volume + US$ 0,05 egress = US$ 8,70/mês. Valores aproximados, não medidos; o plano Hobby tem mínimo de US$ 5/mês que se converte em uso. Se rodar somente durante testes, custo proporcional menor. Conferir limites do Trial/Free, orçamento e uso antes de criar serviços.
- Referências: https://docs.railway.com/pricing ; https://docs.railway.com/platform/compare-to-digitalocean ; https://docs.railway.com/pricing/free-plan ; https://www.rabbitmq.com/docs/confirms ; https://www.postgresql.org/docs/current/sql-insert.html

## Publicação Railway (configuração necessária na conta)
1. No projeto correto, vincular o repositório à branch main. O Dockerfile será detectado. O serviço API usa o CMD padrão, escuta em 0.0.0.0 e PORT (8080 por padrão); configurar domínio público e healthcheck /health.
2. Criar PostgreSQL e RabbitMQ privados com volume persistente e credenciais geradas pelo Railway. Confirmar limites e custo antes de provisionar.
3. API e consumidor: definir DATABASE_URL referenciando o PostgreSQL. Consumidor: outro serviço do mesmo repositório, substituir comando por `python consumer.py`, configurar AMQP_URL privado e não gerar domínio.
4. Executar `python simulator.py` como execução única no ambiente privado do consumidor, com AMQP_URL configurado. Nunca imprimir as variáveis/URLs de conexão. 
5. Conferir logs do consumidor e consultar publicamente `https://DOMINIO/health` e `https://DOMINIO/summary` com curl; registrar a resposta efetiva. Se o domínio antigo der 502, conferir serviço, branch, nova versão do deploy e porta de destino.
