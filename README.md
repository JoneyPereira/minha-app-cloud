# minha-app-cloud (ID: 3403)

API REST stateless em Flask, pipeline IoT com idempotência por `event_id` e isolamento em DLQ, empacotamento Docker não-root (`appuser`, UID `10001`), CI/CD no GitHub Actions e publicação em nuvem no Render.

- **Identificação padrão:** `aluno-3403` / `sensor-3403`
- **Repositório:** `https://github.com/JoneyPereira/minha-app-cloud`
- **Endpoint publicado:** `https://api-3403.onrender.com/resumo`
- **Health check público:** `https://api-3403.onrender.com/health`

## Arquitetura em resumo

```text
[Simulador IoT: sensor-3403]
       |
       +--> POST /ingest (event_id, device_id, temperatura_c)
                 |
                 +--> Validação de esquema
                 |       |-- Inválido ---------> DLQ (HTTP 400 / GET /dlq)
                 |       |-- Válido
                 |             |
                 |             +--> Idempotência (event_id)
                 |                     |-- Duplicado --> Ignorado (HTTP 200)
                 |                     |-- Novo ------> Processa + ACK (HTTP 202)
                 |                                           |
                 |                                           +--> GET /resumo
                 |
                 +--> GET /health (HTTP 200, aluno-3403)
```

## Estrutura do repositório

- `app.py` — API Flask (`/health`, `/itens/<item_id>`, `/ingest`, `/resumo`, `/dlq`) com porta dinâmica via `PORT` (padrão `8080`)
- `Dockerfile` — imagem `python:3.11-slim`, cache de `requirements.txt`, usuário não-root `appuser` (UID `10001`)
- `.dockerignore` — exclui `venv/`, `.git/`, `.github/`, `*.log` e arquivos de evidência
- `docker-compose.yml` — orquestração local com tag versionada `minha-app-cloud:3403-v1`
- `simulador_iot_3403.py` — envia eventos válidos, duplicado (`evt-3403-01`) e inválido (sem `event_id`)
- `.github/workflows/ci.yml` — pipeline `pytest` no GitHub Actions

## Passo a passo dos laboratórios (foco em Docker)

### Pré-requisito: limpar conflito na porta `8080`
```bash
docker rm -f api-3403 2>/dev/null || true
pkill -f "python3 app.py" 2>/dev/null || true
```

### Lab 1 — Contrato REST e validação (HTTP 200 vs 400)
Suba o contêiner versionado e valide `/health` (`200`) e `PUT /itens/3403-1` sem `nome` (`400`):
```bash
docker build -t minha-app-cloud:3403-v1 .
docker run -d --name api-3403 -p 8080:8080 minha-app-cloud:3403-v1

curl -v -s http://localhost:8080/health
curl -v -s -X PUT http://localhost:8080/itens/3403-1 \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Lab 2 — CI/CD com `pytest` (falha -> correção -> verde)
A barreira de CI roda fora do Docker no runner do GitHub Actions para bloquear merges quebrados antes do build:
1. Quebre temporariamente a asserção esperada em `test_app.py` (ex.: `aluno-9999`), abra/atualize branch ou `main` e confirme o job `validar-api` falhando.
2. Restaure `aluno-3403`, faça push e confirme o workflow verde.

### Lab 3 — Imagem otimizada, cache e usuário não-root
```bash
docker history --no-trunc minha-app-cloud:3403-v1
docker exec api-3403 whoami
docker exec api-3403 curl -i -s http://localhost:8080/health
```
Resultado esperado em `whoami`: `appuser`.

### Lab 4 — Pipeline IoT (idempotência por `event_id` e DLQ)
Com a API rodando em `http://127.0.0.1:8080` (via Docker ou `venv`):
```bash
python3 simulador_iot_3403.py
curl -s http://127.0.0.1:8080/resumo
curl -s http://127.0.0.1:8080/dlq
```
Valide: `total_recebidos: 4`, `total_processados_unicos: 2`, `total_duplicados_ignorados: 1`, `total_invalidos_dlq: 1`.

### Solução Tecnológica — Compose e execução em nuvem
Subida local via Compose (sem `:latest` como tag principal):
```bash
docker compose up -d --build
docker compose ps
```

Teste contra o serviço publicado no Render:
```bash
BASE="https://api-3403.onrender.com"
curl -i -s "$BASE/health"
curl -i -s -X POST "$BASE/ingest" -H "Content-Type: application/json" \
  -d '{"event_id":"evt-3403-01","device_id":"sensor-3403","temperatura_c":36.5}'
curl -i -s -X POST "$BASE/ingest" -H "Content-Type: application/json" \
  -d '{"event_id":"evt-3403-02","device_id":"sensor-3403","temperatura_c":39.2}'
curl -i -s -X POST "$BASE/ingest" -H "Content-Type: application/json" \
  -d '{"event_id":"evt-3403-01","device_id":"sensor-3403","temperatura_c":36.5}'
curl -i -s -X POST "$BASE/ingest" -H "Content-Type: application/json" \
  -d '{"device_id":"sensor-3403","temperatura_c":"quente"}'
curl -i -s "$BASE/resumo"
```

## Limitações e higiene de segurança

- **Estado em memória:** `EVENTOS_PROCESSADOS`, `RESUMO` e `DLQ` ficam na RAM do processo; *cold starts* ou novos deploys zeram os contadores até que seja plugado um store externo (ex.: Redis/banco).
- **Segredos:** nunca commitar `.env`, tokens, chaves ou dados pessoais reais; usar apenas `3403`.
