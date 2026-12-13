# API REST — aluno-4118

Módulo 4.2 — Lab 1 | EmpreendaIoT

API didática em Python/Flask, sem estado de sessão no servidor, com dados simulados. Identificação do aluno no cabeçalho `X-Aluno` e nas respostas JSON.

## Executar no Google Cloud Shell

```bash
git clone https://github.com/nilmarrom/api-rest-aluno-4118.git
cd api-rest-aluno-4118
bash testar.sh
```

O script instala as dependências em ambiente virtual, inicia a API localmente, executa os dois testes com `curl -v` e registra suas saídas reais (incluindo cabeçalhos) em `evidencias-aluno-4118.txt`. Depois encerra o servidor.

```bash
cloudshell download evidencias-aluno-4118.txt
```

## Endpoints

| Método | Rota | Resultado esperado |
|---|---|---|
| GET | /health | 200 OK |
| PUT | /devices/aluno-4118, corpo JSON {} | 400 Bad Request |
| PUT | /devices/aluno-4118, corpo JSON com nome não vazio | 200 OK (validação simulada, sem persistência) |

## Observabilidade

O HTTP 400 diferencia requisições inválidas de operações bem-sucedidas (200), possibilitando métricas de erros confiáveis, alertas e análise de logs, facilitando o diagnóstico de falhas de integração em sistemas distribuídos.

Não versionar credenciais, arquivos .env ou logs. As evidências devem ser geradas no Cloud Shell e anexadas à atividade no Moodle.
