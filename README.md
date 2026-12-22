# EMPREENDAIoT — Arquitetura completa em nuvem

**Identificador do projeto:** 4118  
**Versão:** 1.0.0

## Objetivo

Demonstrar uma solução IoT ponta a ponta com API REST stateless, mensageria, processamento idempotente, fila de mensagens inválidas (DLQ), persistência, contêineres e CI.

## Arquitetura

1. O simulador publica medições JSON no Redis Streams.
2. O worker consome eventos, valida os campos e persiste os eventos válidos.
3. O campo `event_id` é chave primária no SQLite. Reenvios são reconhecidos e não geram duplicidade.
4. Eventos inválidos são enviados à stream `iot:events:dlq`; o ACK da mensagem original só ocorre depois da gravação na DLQ.
5. A API Flask fornece saúde do serviço e resumo consolidado.

## Executar localmente

Requer Docker Engine e Docker Compose v2.

```bash
docker compose up --build -d
docker compose logs -f worker simulator
```

Testes HTTP:

```bash
curl -v http://localhost:8080/health
curl -v http://localhost:8080/api/v1/summary
curl -v -X PUT http://localhost:8080/devices/sensor-01 -H "Content-Type: application/json" -d '{}'
```

Inspeção do contêiner:

```bash
docker compose exec api whoami
docker history empreendaiot-api:1.0.0
```

Consulta da DLQ:

```bash
docker compose exec redis redis-cli XLEN iot:events:dlq
docker compose exec redis redis-cli XRANGE iot:events:dlq - +
```

## Endpoints

- `GET /health`: estado da API.
- `GET /api/v1/summary`: eventos processados, dispositivos e estatísticas das medições.
- `PUT /devices/{device_id}`: validação de entrada; JSON inválido retorna HTTP 400.

## Modelo de serviço e implantação

A aplicação é empacotada em contêineres. O Compose orquestra API, worker, simulador e Redis no ambiente de demonstração. Para produção, recomenda-se PaaS ou serviço gerenciado de contêineres para API e worker, com Redis gerenciado e banco PostgreSQL gerenciado. A separação dos processos permite escalar consumidores independentemente da camada HTTP.

## Armazenamento

SQLite foi escolhido para o protótipo didático e para demonstrar persistência e unicidade de `event_id`. Em cenário de múltiplas réplicas, deve ser substituído por PostgreSQL gerenciado. Redis Streams é o buffer de ingestão, não o repositório analítico final.

## Streaming e Batch

A ingestão, validação, deduplicação e gravação ocorrem em streaming, evento a evento. As métricas agregadas são calculadas sob demanda pela API; em evolução, uma rotina batch pode materializar resumos diários.

## Segurança

O processo do contêiner executa com usuário não-root. Credenciais não devem ser armazenadas no Git. Segredos de produção devem ser configurados no serviço de hospedagem, e arquivos `.env` permanecem ignorados pelo Git.

## Estimativa de custos

A execução local não exige infraestrutura de nuvem paga. O custo de publicação depende do provedor, região, memória, horas de execução, tráfego, armazenamento e serviço Redis. A estimativa financeira final deve utilizar a calculadora e os preços vigentes do provedor selecionado; este repositório não atribui valores sem cotação verificável.

## Evidências a anexar ao relatório

Capturas reais com o identificador 4118: HTTP 200 e 400, `docker history`, `whoami` não-root, GitHub Actions com execução falha e posterior execução verde, logs de duplicidade e DLQ, e JSON do endpoint público.
