# Relatório Técnico — Solução Tecnológica em Nuvem (ID: 3403)

**Identificação:** `aluno-3403` | `device_id`: `sensor-3403` | **Data:** 27/12/2026

**Repositório GitHub:** `https://github.com/JoneyPereira/minha-app-cloud`

**Endpoint público (API JSON no Render):** `https://api-3403.onrender.com/resumo`

**Health check público:** `https://api-3403.onrender.com/health`

## 1. Visão Geral e Diagrama da Arquitetura

A solução integra uma API REST stateless em Flask, barreira de CI/CD no GitHub Actions, empacotamento em contêiner não-root (`minha-app-cloud:3403-v1` + `docker-compose.yml`), deploy em nuvem no Render (porta dinâmica via `PORT`) e pipeline IoT com idempotência por `event_id`, isolamento em DLQ e consulta de resumo consolidado.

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
                 |                                           +--> Resumo (GET /resumo)
                 |                                           +--> Camada Analítica (Bronze -> Silver -> Parquet)
                 |
                 +--> GET /health (HTTP 200, aluno-3403)
```

## 2. Justificativas das Decisões de Arquitetura

* **Modelo de serviço e estratégia de deploy:** contêiner stateless (`python:3.11-slim`, usuário `appuser` UID `10001`, tag versionada `3403-v1`) com porta dinâmica (`PORT`), publicado no **Render** (plano gratuito, sem risco de cobrança residual) com *spin-down* em ociosidade e compatibilidade direta para migração ao Cloud Run (*scale-to-zero*) se o volume crescer.

* **Armazenamento e banco:** *Object Storage* particionado em camadas (Bronze imutável para auditoria/reprocessamento e Silver tratada/anonimizada em formato colunar para consultas) combinado a armazenamento transacional/chave-valor para estado de idempotência e agregações rápidas em produção (em substituição às estruturas em memória do protótipo).

* **Batch vs. Streaming:** *Streaming* para ingestão, validação de contrato, deduplicação por `event_id` e alertas de temperatura (`> 38.0 °C`); *Batch* para reconciliação periódica, consolidação histórica e compactação de arquivos.

* **Custo estimado e governança:** cobrança orientada a consumo (vCPU-segundo/requests, GB/mês e egresso) com custo zero na demonstração (Render Free), redução de transferência e processamento via `.dockerignore`, *cache* de camadas `pip`, descarte/isolamento precoce de payloads inválidos na DLQ e ausência de segredos em código ou logs.

## 3. Evidências de Execução (ID: 3403)

### 3.1 Contêiner, `docker history`, `curl /health` e usuário não-root

As evidências consolidadas do Lab 3 confirmam o build da imagem `minha-app-cloud:3403-v1`, a execução do contêiner `api-3403` em `0.0.0.0:8080->8080/tcp`, o retorno `HTTP/1.1 200 OK` com `{"aluno_id":"aluno-3403","status":"ok"}` e a execução sem privilégios (`appuser`).

```text
=== 5. CURL /health ===
< HTTP/1.1 200 OK
< Server: Werkzeug/3.1.9 Python/3.11.18
< Date: Sun, 27 Dec 2026 21:12:33 GMT
< Content-Type: application/json
{"aluno_id":"aluno-3403","status":"ok"}

=== 6. VERIFICACAO DE USUARIO NAO-ROOT ===
appuser
```

### 3.2 CI/CD no GitHub Actions (falha seguida de sucesso)

As execuções do workflow `validar-api` em `JoneyPereira/minha-app-cloud` registram a sequência exigida:

1. **Falha (commit `e49abe23d3457172af18008742172b109ecfed38`, `2026-12-27T20:56:21Z`):** `FAILED test_app.py::test_health_endpoint` (`AssertionError: assert 'aluno-3403' == 'aluno-9999'`, exit code `1`).

2. **Sucesso (commit `5ef573b83262569d9ecc14bf92e775a667d5d2ca`, `2026-12-27T20:59:53Z`):** `test_app.py::test_health_endpoint PASSED` (`1 passed in 0.13s`).

### 3.3 Pipeline IoT (duplicado ignorado, DLQ e `GET /resumo`)

Os logs de `27/Dec/2026 21:33:31` mostram `evt-3403-01` (`202`), `evt-3403-02` (`202`), duplicado `evt-3403-01` (`200`, `duplicado_ignorado`) e evento inválido sem `event_id` (`400`, `isolado_dlq`).

```json
{
  "alertas_temperatura_alta": 1,
  "aluno_id": "aluno-3403",
  "device_id": "sensor-3403",
  "dlq_count": 1,
  "media_temperatura_c": 37.85,
  "soma_temperatura_c": 75.7,
  "total_duplicados_ignorados": 1,
  "total_invalidos_dlq": 1,
  "total_processados_unicos": 2,
  "total_recebidos": 4
}
```

### 3.4 Publicação em Nuvem (Render — `https://api-3403.onrender.com`)

Deploy realizado a partir do commit `c364bc4e4a7374cea3b176d71de2df43a3352053` na branch `main` (porta dinâmica `10000`, usuário `appuser`). Respostas reais dos endpoints públicos em `27/12/2026 22:37 UTC`:

```text
GET https://api-3403.onrender.com/health -> HTTP/1.1 200 OK
{"aluno_id":"aluno-3403","status":"ok"}

GET https://api-3403.onrender.com/resumo -> HTTP/1.1 200 OK
{"alertas_temperatura_alta":0,"aluno_id":"aluno-3403","device_id":"sensor-3403","dlq_count":0,"media_temperatura_c":0.0,"soma_temperatura_c":0.0,"total_duplicados_ignorados":0,"total_invalidos_dlq":0,"total_processados_unicos":0,"total_recebidos":0}
```

*(Nota: os contadores zerados na primeira consulta refletem o estado inicial em memória após o deploy; ao executar os 4 eventos de teste do simulador contra a URL publicada, `/resumo` reflete os mesmos valores consolidados na seção 3.3.)*

## 4. Checklist Pré-Envio no Moodle

* [x] Repositório `https://github.com/JoneyPereira/minha-app-cloud` publicado e atualizado com `app.py` (porta dinâmica e `import os`).
* [x] Endpoint público `https://api-3403.onrender.com/resumo` ativo e respondendo `HTTP/1.1 200 OK`.
* [x] Confirmar que `docker-compose.yml` está commitado na `main` sem `.env`, tokens ou credenciais no histórico.
* [x] Popular o endpoint público (`POST /ingest` com os 4 eventos de teste) se desejar que a banca veja os contadores preenchidos em `/resumo`.
* [x] Anexar ou colar a saída bruta de `curl -v` com resposta `400` (`PUT /itens/3403-1` sem o campo `nome`) caso a banca exija o log literal.
* [x] Conferir que apenas `3403` aparece nas evidências (nunca matrícula completa ou telefone pessoal).
