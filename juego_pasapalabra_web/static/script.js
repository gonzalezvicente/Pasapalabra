// Cliente JS: controla UI, rosco SVG, timers y llamadas a Flask

const ALFABETO = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ".split("");
const roscoSvg = document.getElementById("rosco");
const preguntaCentro = document.getElementById("pregunta-centro");
const answerInput = document.getElementById("answer_input");
const btnPasapalabra = document.getElementById("btn_pasapalabra");
const btnStart = document.getElementById("btn_start");
const resultPanel = document.getElementById("result_panel");
const resultText = document.getElementById("result_text");
const btnNextTurn = document.getElementById("btn_next_turn");
let game = null;
let session_id = null;
let timerInterval = null;

// Construir rosco inicial vacío
function drawRosco(statusMap={}, current_letter=null){
  while (roscoSvg.firstChild) roscoSvg.removeChild(roscoSvg.firstChild);
  const w = 600, h = 600;
  const cx = w/2, cy = h/2, radius = Math.min(w,h)*0.36;
  const letraRadius = Math.min(w,h)*0.045;
  for(let i=0;i<ALFABETO.length;i++){
    const letra = ALFABETO[i];
    const angle = (i / ALFABETO.length) * Math.PI*2 - Math.PI/2;
    const x = cx + radius*Math.cos(angle);
    const y = cy + radius*Math.sin(angle);
    const state = statusMap[letra] || "pendiente";
    let fill = "#1e90ff";
    if(state === "correcta") fill = "#2edc71";
    else if(state === "incorrecta") fill = "#ff4757";
    else if(state === "pasada") fill = "#feca57";
    const isCurrent = letra === current_letter && state !== "correcta" && state !== "incorrecta";
    if(isCurrent) fill = "#ffa502";

    const circle = document.createElementNS("http://www.w3.org/2000/svg","circle");
    circle.setAttribute("cx", x);
    circle.setAttribute("cy", y);
    circle.setAttribute("r", letraRadius);
    circle.setAttribute("fill", fill);
    circle.setAttribute("stroke", "white");
    circle.setAttribute("stroke-width", 2);
    circle.classList.add("letter-circle");
    roscoSvg.appendChild(circle);

    const text = document.createElementNS("http://www.w3.org/2000/svg","text");
    text.setAttribute("x", x);
    text.setAttribute("y", y+ (letraRadius*0.3));
    text.setAttribute("text-anchor","middle");
    text.setAttribute("font-size", letraRadius*0.8);
    text.classList.add("letter-text");
    text.textContent = letra;
    roscoSvg.appendChild(text);
  }
}

// Utility: show game state in UI
function renderGameState(g){
  if(!g) return;
  game = g;
  const p0 = g.players[0], p1 = g.players[1];
  document.getElementById("p0_name").textContent = p0.name;
  document.getElementById("p1_name").textContent = p1.name;
  document.getElementById("p0_score").textContent = `A:${p0.score} E:${p0.errors}`;
  document.getElementById("p1_score").textContent = `A:${p1.score} E:${p1.errors}`;
  document.getElementById("p0_timer").textContent = p0.remaining_time;
  document.getElementById("p1_timer").textContent = p1.remaining_time;
  document.getElementById("turn_label").textContent = `Turno de ${g.players[g.current_player_idx].name}`;
  preguntaCentro.textContent = g.current_pregunta || "";
  const statusMap = g.players[g.current_player_idx].status;
  const current_letter = g.players[g.current_player_idx].current_letra;
  drawRosco(statusMap, current_letter);

  if(g.last_result){
    resultPanel.classList.remove("hidden");
    resultText.textContent = g.last_result.message || "";
  } else {
    resultPanel.classList.add("hidden");
    resultText.textContent = "";
  }
  if(g.finished){
    resultPanel.classList.remove("hidden");
    resultText.textContent = g.state_message || "Juego terminado";
    btnNextTurn.classList.add("hidden");
  } else {
    btnNextTurn.classList.remove("hidden");
  }
}

// API helpers
async function api(path, method="GET", body=null){
  const opts = {method, headers: {}};
  if(body) { opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(body); }
  const resp = await fetch(path, opts);
  return resp.json();
}

// Start game
btnStart.addEventListener("click", async ()=>{
  const p1_name = prompt("Nombre Jugador 1:", "Jugador 1") || "Jugador 1";
  const p2_name = prompt("Nombre Jugador 2:", "Jugador 2") || "Jugador 2";
  const t = parseInt(prompt("Tiempo por jugador (segundos):", "150") || "150", 10);
  const res = await api("/api/start", "POST", {p1_name, p2_name, initial_time: t});
  if(res.ok){
    renderGameState(res.game);
    answerInput.focus();
    startTimerTick();
  } else {
    alert("No se pudo iniciar la partida");
  }
});

// Submit answer on Enter (automático)
answerInput.addEventListener("keydown", async (e)=>{
  if(e.key === "Enter"){
    e.preventDefault();
    const text = answerInput.value.trim();
    if(!text) return;
    answerInput.value = "";
    const res = await api("/api/answer", "POST", {answer: text});
    if(res.ok){
      renderGameState(res.game);
      answerInput.focus();
    } else {
      alert("Error al enviar respuesta");
    }
  }
});

// Pasapalabra button
btnPasapalabra.addEventListener("click", async ()=>{
  const res = await api("/api/pasapalabra", "POST", {});
  if(res.ok){
    renderGameState(res.game);
    answerInput.focus();
  }
});

// Next turn (switch)
btnNextTurn.addEventListener("click", async ()=>{
  const res = await api("/api/switch", "POST", {});
  if(res.ok){
    renderGameState(res.game);
    answerInput.focus();
  }
});

// Poll server for state periodically
setInterval(async ()=>{
  const r = await api("/api/state");
  if(r.ok) renderGameState(r.game);
}, 3000);

// Timer tick handling (client-driven)
function startTimerTick(){
  if(timerInterval) clearInterval(timerInterval);
  timerInterval = setInterval(()=>{
    if(!game) return;
    const idx = game.current_player_idx;
    let rem = game.players[idx].remaining_time;
    if(rem > 0){
      rem -= 1;
      if(idx === 0) document.getElementById("p0_timer").textContent = rem;
      else document.getElementById("p1_timer").textContent = rem;
      api("/api/time_update", "POST", {remaining_time: rem}).then(resp=>{
        if(resp.ok){
          game = resp.game;
          renderGameState(game);
        }
      });
    }
  }, 1000);
}

// On load, try to fetch state
(async function init(){
  const r = await api("/api/state");
  if(r.ok){
    renderGameState(r.game);
    startTimerTick();
  } else {
    drawRosco();
  }
})();