import os
import json
import random
import math
import unicodedata
import uuid
from flask import Flask, render_template, request, jsonify, make_response

APP = Flask(__name__, static_folder="static", template_folder="templates")
APP.config['JSON_AS_ASCII'] = False

# Cargar preguntas (archivo que ya tienes: preguntas.json)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PREGUNTAS_PATH = os.path.join(BASE_DIR, "preguntas.json")
with open(PREGUNTAS_PATH, "r", encoding="utf-8") as f:
    PREGUNTAS = json.load(f)

ALFABETO = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
TOTAL_PREGUNTAS = len(ALFABETO)

# Estado de partidas en memoria: session_id -> estado
GAMES = {}

def normalizar_texto(texto):
    return "".join(c for c in unicodedata.normalize('NFKD', texto) if unicodedata.category(c) != 'Mn').lower().strip()

def new_game_state(p1_name="Jugador 1", p2_name="Jugador 2", initial_time=150):
    players = []
    for i in range(2):
        q_list = []
        for letra in ALFABETO:
            opciones = PREGUNTAS.get(letra, [])
            if opciones:
                q = random.choice(opciones).copy()
                q_list.append({"letra": letra, "pregunta": q["pregunta"], "respuesta": q["respuesta"]})
            else:
                q_list.append({"letra": letra, "pregunta": f"No hay pregunta para la letra {letra}", "respuesta": ""})
        player_data = {
            "id": i,
            "name": p1_name if i==0 else p2_name,
            "score": 0,
            "errors": 0,
            "questions": q_list,
            "current_q": 0,
            "status": {letra: "pendiente" for letra in ALFABETO},
            "remaining_time": initial_time
        }
        players.append(player_data)
    return {
        "players": players,
        "current_player_idx": 0,
        "initial_time": initial_time,
        "state_message": "",
        "last_result": None,
        "finished": False
    }

def advance_to_next_question(player):
    start = player['current_q']
    n = len(player['questions'])
    while True:
        player['current_q'] = (player['current_q'] + 1) % n
        letra = player['questions'][player['current_q']]['letra']
        if player['status'][letra] not in ['correcta', 'incorrecta']:
            break
        if player['current_q'] == start:
            break

def check_game_over_and_finalize(game):
    all_done = True
    for p in game['players']:
        has_pending = any(s in ["pendiente", "pasada"] for s in p['status'].values())
        if p['remaining_time'] > 0 and has_pending:
            all_done = False
            break
    if all_done:
        p1, p2 = game['players'][0], game['players'][1]
        if p1['score'] > p2['score']:
            winner_msg = f"¡Gana {p1['name']}!"
        elif p2['score'] > p1['score']:
            winner_msg = f"¡Gana {p2['name']}!"
        else:
            if p1['remaining_time'] > p2['remaining_time']:
                winner_msg = f"¡Empate! Gana {p1['name']} por tiempo"
            elif p2['remaining_time'] > p1['remaining_time']:
                winner_msg = f"¡Empate! Gana {p2['name']} por tiempo"
            else:
                winner_msg = "¡Un empate absoluto!"
        game['finished'] = True
        game['state_message'] = winner_msg
        return True
    return False

@APP.route("/")
def index():
    resp = make_response(render_template("index.html"))
    sid = request.cookies.get("session_id")
    if not sid:
        sid = str(uuid.uuid4())
        resp.set_cookie("session_id", sid)
    return resp

@APP.route("/api/start", methods=["POST"])
def api_start():
    data = request.json or {}
    p1 = data.get("p1_name", "Jugador 1") or "Jugador 1"
    p2 = data.get("p2_name", "Jugador 2") or "Jugador 2"
    try:
        initial_time = int(data.get("initial_time", 150))
        if initial_time <= 0: initial_time = 150
    except:
        initial_time = 150
    sid = request.cookies.get("session_id") or str(uuid.uuid4())
    game = new_game_state(p1, p2, initial_time)
    GAMES[sid] = game
    res = jsonify({"ok": True, "session_id": sid, "game": serialize_game_for_client(game)})
    res.set_cookie("session_id", sid)
    return res

def serialize_game_for_client(game):
    return {
        "players": [{
            "id": p["id"],
            "name": p["name"],
            "score": p["score"],
            "errors": p["errors"],
            "remaining_time": p["remaining_time"],
            "status": p["status"],
            "current_q": p["current_q"],
            "current_letra": p["questions"][p["current_q"]]["letra"],
        } for p in game["players"]],
        "current_player_idx": game["current_player_idx"],
        "initial_time": game["initial_time"],
        "last_result": game["last_result"],
        "state_message": game.get("state_message",""),
        "finished": game.get("finished", False),
        "current_pregunta": game["players"][game["current_player_idx"]]["questions"][game["players"][game["current_player_idx"]]["current_q"]]["pregunta"]
    }

@APP.route("/api/state", methods=["GET"])
def api_state():
    sid = request.cookies.get("session_id")
    game = GAMES.get(sid)
    if not game:
        return jsonify({"ok": False, "error": "No hay partida activa (inicia una)."})
    return jsonify({"ok": True, "game": serialize_game_for_client(game)})

@APP.route("/api/answer", methods=["POST"])
def api_answer():
    sid = request.cookies.get("session_id")
    data = request.json or {}
    text = data.get("answer", "")
    game = GAMES.get(sid)
    if not game:
        return jsonify({"ok": False, "error": "Partida no encontrada."}), 400
    if game.get("finished"):
        return jsonify({"ok": False, "error": "El juego ya terminó."}), 400

    player = game["players"][game["current_player_idx"]]
    q = player["questions"][player["current_q"]]
    user_ans_norm = normalizar_texto(text)
    correct_norm = normalizar_texto(q["respuesta"])

    if user_ans_norm and user_ans_norm == correct_norm:
        player['status'][q['letra']] = 'correcta'
        player['score'] += 1
        game['last_result'] = {"type": "CORRECTO", "message": f"Correcto. {player['name']} acierta."}
        if player['score'] >= TOTAL_PREGUNTAS:
            game['last_result'] = {"type": "ROSCO", "message": f"{player['name']} ha completado el rosco!"}
            check_game_over_and_finalize(game)
            return jsonify({"ok": True, "game": serialize_game_for_client(game)})
        advance_to_next_question(player)
    else:
        player['status'][q['letra']] = 'incorrecta'
        player['errors'] += 1
        game['last_result'] = {"type": "INCORRECTO", "message": f"Incorrecto. Era: {q['respuesta'].upper()}"}
        player['current_q'] = (player['current_q'] + 1) % len(player['questions'])
        advance_to_next_question(player)

    return jsonify({"ok": True, "game": serialize_game_for_client(game)})

@APP.route("/api/pasapalabra", methods=["POST"])
def api_pasapalabra():
    sid = request.cookies.get("session_id")
    game = GAMES.get(sid)
    if not game:
        return jsonify({"ok": False, "error": "Partida no encontrada."}), 400
    if game.get("finished"):
        return jsonify({"ok": False, "error": "El juego ya terminó."}), 400

    player = game["players"][game["current_player_idx"]]
    q = player["questions"][player["current_q"]]
    player['status'][q['letra']] = 'pasada'
    game['last_result'] = {"type": "PASAPALABRA", "message": "Pasapalabra"}
    player['current_q'] = (player['current_q'] + 1) % len(player['questions'])
    advance_to_next_question(player)
    return jsonify({"ok": True, "game": serialize_game_for_client(game)})

@APP.route("/api/switch", methods=["POST"])
def api_switch():
    sid = request.cookies.get("session_id")
    game = GAMES.get(sid)
    if not game:
        return jsonify({"ok": False, "error": "Partida no encontrada."}), 400
    current_player = game["players"][game["current_player_idx"]]
    current_player['current_q'] = (current_player['current_q'] + 1) % len(current_player['questions'])
    game['current_player_idx'] = (game['current_player_idx'] + 1) % 2
    if check_game_over_and_finalize(game):
        return jsonify({"ok": True, "game": serialize_game_for_client(game)})
    game['last_result'] = None
    return jsonify({"ok": True, "game": serialize_game_for_client(game)})

@APP.route("/api/time_update", methods=["POST"])
def api_time_update():
    sid = request.cookies.get("session_id")
    data = request.json or {}
    remaining = data.get("remaining_time")
    game = GAMES.get(sid)
    if not game:
        return jsonify({"ok": False, "error": "Partida no encontrada."}), 400
    try:
        remaining = int(remaining)
    except:
        return jsonify({"ok": False, "error": "remaining_time debe ser entero."}), 400
    player = game["players"][game["current_player_idx"]]
    player['remaining_time'] = max(0, remaining)
    if player['remaining_time'] == 0:
        game['last_result'] = {"type": "TIEMPO", "message": "¡Se acabó el tiempo!"}
    return jsonify({"ok": True, "game": serialize_game_for_client(game)})

if __name__ == "__main__":
    APP.run(host="0.0.0.0", port=8501, debug=True)