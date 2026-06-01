import json
import csv
import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
import io

app = Flask(__name__)
DB_FILE = "respostas.json"


def load_respostas():
    if not os.path.exists(DB_FILE):
        return []
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_resposta(resposta):
    dados = load_respostas()
    resposta["id"] = len(dados) + 1
    resposta["data"] = datetime.now().strftime("%d/%m/%Y %H:%M")
    dados.append(resposta)
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    return resposta


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/resultados")
def resultados():
    return render_template("resultados.html")


@app.route("/api/responder", methods=["POST"])
def responder():
    data = request.json
    resposta = save_resposta(data)
    return jsonify({"ok": True, "id": resposta["id"]})


@app.route("/api/resultados")
def api_resultados():
    dados = load_respostas()
    total = len(dados)
    if total == 0:
        return jsonify({"total": 0})

    # Usa IA?
    usa_ia = sum(1 for r in dados if r.get("usa_ia") == "sim")

    # Ferramentas
    ferramentas = {}
    for r in dados:
        for f in r.get("ferramentas", []):
            ferramentas[f] = ferramentas.get(f, 0) + 1

    # Frequência
    frequencia = {}
    for r in dados:
        freq = r.get("frequencia", "")
        if freq:
            frequencia[freq] = frequencia.get(freq, 0) + 1

    # Tarefas
    tarefas = {}
    for r in dados:
        for t in r.get("tarefas", []):
            tarefas[t] = tarefas.get(t, 0) + 1

    # Satisfação
    notas = [r.get("satisfacao") for r in dados if r.get("satisfacao")]
    media_satisfacao = round(sum(notas) / len(notas), 1) if notas else 0

    # Comentários recentes
    comentarios = [
        {"nome": r.get("nome", "Anônimo"), "texto": r.get("comentario"), "data": r.get("data")}
        for r in reversed(dados)
        if r.get("comentario")
    ][:10]

    return jsonify({
        "total": total,
        "usa_ia": usa_ia,
        "nao_usa_ia": total - usa_ia,
        "ferramentas": ferramentas,
        "frequencia": frequencia,
        "tarefas": tarefas,
        "media_satisfacao": media_satisfacao,
        "comentarios": comentarios,
        "respostas": dados,
    })


@app.route("/api/exportar")
def exportar():
    dados = load_respostas()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Data", "Nome", "Setor", "Usa IA", "Ferramentas", "Frequência", "Tarefas", "Satisfação", "Comentário"])
    for r in dados:
        writer.writerow([
            r.get("id"),
            r.get("data"),
            r.get("nome", ""),
            r.get("setor", ""),
            r.get("usa_ia", ""),
            ", ".join(r.get("ferramentas", [])),
            r.get("frequencia", ""),
            ", ".join(r.get("tarefas", [])),
            r.get("satisfacao", ""),
            r.get("comentario", ""),
        ])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"pesquisa_ia_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
    )


if __name__ == "__main__":
    print("Pesquisa IA rodando em http://localhost:5000")
    app.run(debug=True, port=5000)
