from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)
ITENS = {}

# Estruturas do pipeline IoT (Lab 4 - Módulo 4.6)
EVENTOS_PROCESSADOS = set()
RESUMO = {
    "aluno_id": "aluno-3403",
    "device_id": "sensor-3403",
    "total_recebidos": 0,
    "total_processados_unicos": 0,
    "total_duplicados_ignorados": 0,
    "total_invalidos_dlq": 0,
    "alertas_temperatura_alta": 0,
    "soma_temperatura_c": 0.0,
}
DLQ = []


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "aluno_id": "aluno-3403"}), 200


@app.route("/itens/<item_id>", methods=["PUT"])
def upsert_item(item_id):
    dados = request.get_json(silent=True) or {}
    if "nome" not in dados:
        return jsonify({"erro": "campo 'nome' obrigatorio"}), 400
    ITENS[item_id] = {"id": item_id, "nome": dados["nome"]}
    return jsonify(ITENS[item_id]), 200


@app.route("/ingest", methods=["POST"])
def ingest_evento():
    RESUMO["total_recebidos"] += 1
    dados = request.get_json(silent=True)

    # 1. Validação de contrato/esquema -> isola inválido na DLQ
    if not isinstance(dados, dict):
        erro = {"motivo": "payload JSON invalido ou vazio", "payload_bruto": request.get_data(as_text=True)}
        DLQ.append(erro)
        RESUMO["total_invalidos_dlq"] += 1
        print(f"[DLQ] Evento invalido isolado: {erro}", flush=True)
        return jsonify({"status": "isolado_dlq", "erro": erro["motivo"]}), 400

    campos_obrigatorios = ("event_id", "device_id", "temperatura_c")
    faltando = [c for c in campos_obrigatorios if c not in dados]
    if faltando or not isinstance(dados["temperatura_c"], (int, float)):
        erro = {"motivo": f"campos invalidos/ausentes: {faltando or 'temperatura_c'}", "payload": dados}
        DLQ.append(erro)
        RESUMO["total_invalidos_dlq"] += 1
        print(f"[DLQ] Evento invalido isolado: {json.dumps(erro)}", flush=True)
        return jsonify({"status": "isolado_dlq", "erro": erro["motivo"]}), 400

    # 2. Idempotência por event_id -> ignora duplicado sem alterar contagem
    event_id = dados["event_id"]
    if event_id in EVENTOS_PROCESSADOS:
        RESUMO["total_duplicados_ignorados"] += 1
        print(f"[IDEMPOTENCIA] Duplicado ignorado: event_id={event_id} device_id={dados['device_id']}", flush=True)
        return jsonify({"status": "duplicado_ignorado", "event_id": event_id}), 200

    # 3. Processamento efetivo (ACK lógico apenas após sucesso)
    EVENTOS_PROCESSADOS.add(event_id)
    RESUMO["total_processados_unicos"] += 1
    RESUMO["soma_temperatura_c"] = round(RESUMO["soma_temperatura_c"] + float(dados["temperatura_c"]), 2)
    if float(dados["temperatura_c"]) > 38.0:
        RESUMO["alertas_temperatura_alta"] += 1

    print(
        f"[PROCESSADO] event_id={event_id} device_id={dados['device_id']} temp={dados['temperatura_c']}",
        flush=True,
    )
    return jsonify({"status": "processado", "event_id": event_id}), 202


@app.route("/resumo", methods=["GET"])
def get_resumo():
    media = (
        round(RESUMO["soma_temperatura_c"] / RESUMO["total_processados_unicos"], 2)
        if RESUMO["total_processados_unicos"] > 0
        else 0.0
    )
    return jsonify({**RESUMO, "media_temperatura_c": media, "dlq_count": len(DLQ)}), 200


@app.route("/dlq", methods=["GET"])
def get_dlq():
    return jsonify({"device_id": "sensor-3403", "total_dlq": len(DLQ), "eventos": DLQ}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
