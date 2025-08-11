# Archivo: juego_pasapalabra.py (Versión Final Universal)

import tkinter as tk
from tkinter import ttk, messagebox
import random
import math
import winsound
import json

ALFABETO = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
TOTAL_PREGUNTAS = len(ALFABETO)

# --- Configuración de Colores y Estilo ---
COLOR_FONDO = "#0f174b"
COLOR_LETRA_PENDIENTE = "#1e90ff"
COLOR_LETRA_CORRECTA = "#2edc71"
COLOR_LETRA_INCORRECTA = "#ff4757"
COLOR_LETRA_PASADA = "#feca57"
COLOR_LETRA_ACTUAL = "#ffa502"

class PasapalabraGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Pasapalabra - El Juego Definitivo")
        self.root.geometry("850x850")
        self.root.minsize(750, 750)
        self.root.config(bg=COLOR_FONDO)

        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        try:
            with open('preguntas.json', 'r', encoding='utf-8') as f:
                self.PREGUNTAS = json.load(f)
        except FileNotFoundError:
            messagebox.showerror("Error Crítico", "No se encontró el archivo 'preguntas.json'. Asegúrate de que esté en la misma carpeta.")
            self.root.destroy()
            return
        except json.JSONDecodeError:
            messagebox.showerror("Error Crítico", "El archivo 'preguntas.json' está dañado o tiene un formato incorrecto.")
            self.root.destroy()
            return

        self.players = []
        self.current_player_idx = 0
        self.initial_time = 150
        self.timer_id = None

        self.create_setup_screen()

    def play_correct_sound(self): winsound.Beep(1200, 150)
    def play_incorrect_sound(self): winsound.Beep(400, 300)
    def play_switch_turn_sound(self): winsound.Beep(600, 200)

    def create_setup_screen(self):
        self.setup_frame = tk.Frame(self.root, bg=COLOR_FONDO)
        self.setup_frame.pack(pady=40, padx=40)
        
        style = ttk.Style()
        style.configure("TLabel", background=COLOR_FONDO, foreground="white", font=("Helvetica", 12))
        style.configure("TLabelFrame", background=COLOR_FONDO, foreground="white")
        style.configure("TLabelFrame.Label", background=COLOR_FONDO, foreground="white", font=("Helvetica", 14))

        ttk.Label(self.setup_frame, text="Configuración de la Partida", font=("Helvetica", 24, "bold")).pack(pady=20)

        p1_frame = ttk.LabelFrame(self.setup_frame, text="Jugador 1")
        p1_frame.pack(padx=10, pady=10, fill="x")
        ttk.Label(p1_frame, text="Nombre:").pack(side="left", padx=(10,5))
        self.p1_name_entry = ttk.Entry(p1_frame, font=("Helvetica", 12))
        self.p1_name_entry.pack(side="left", expand=True, fill="x", padx=5)

        p2_frame = ttk.LabelFrame(self.setup_frame, text="Jugador 2")
        p2_frame.pack(padx=10, pady=10, fill="x")
        ttk.Label(p2_frame, text="Nombre:").pack(side="left", padx=(10,5))
        self.p2_name_entry = ttk.Entry(p2_frame, font=("Helvetica", 12))
        self.p2_name_entry.pack(side="left", expand=True, fill="x", padx=5)

        time_frame = ttk.LabelFrame(self.setup_frame, text="Tiempo Límite por Jugador (segundos)")
        time_frame.pack(padx=10, pady=10, fill="x")
        self.time_entry = ttk.Entry(time_frame, justify="center", font=("Helvetica", 12))
        self.time_entry.insert(0, "150")
        self.time_entry.pack(pady=10)
        
        ttk.Button(self.setup_frame, text="¡Comenzar Juego!", command=self.start_game).pack(pady=30, ipady=10)
    
    def start_game(self):
        try:
            self.initial_time = int(self.time_entry.get())
            if self.initial_time <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Error", "El tiempo límite debe ser un número positivo.")
            return

        p1_name = self.p1_name_entry.get().strip() or "Jugador 1"
        p2_name = self.p2_name_entry.get().strip() or "Jugador 2"
        names = [p1_name, p2_name]
        
        for i in range(2):
            player_data = {"id": i + 1, "name": names[i], "score": 0, "errors": 0,
                           "questions": [], "current_q": 0, "status": {letra: "pendiente" for letra in ALFABETO},
                           "remaining_time": self.initial_time}
            q_list = []
            for letra in ALFABETO:
                preguntas_disponibles = self.PREGUNTAS.get(letra, [])
                if preguntas_disponibles:
                    q_list.append({"letra": letra, **random.choice(preguntas_disponibles)})
                else:
                    q_list.append({"letra": letra, "pregunta": f"No hay pregunta para la letra {letra}", "respuesta": ""})
            player_data["questions"] = q_list
            self.players.append(player_data)
        
        self.setup_frame.destroy()
        self.create_game_screen()
        self.start_turn()

    def create_game_screen(self):
        self.game_frame = tk.Frame(self.root, bg=COLOR_FONDO)
        self.game_frame.grid(row=0, column=0, sticky="nsew", rowspan=5)
        self.game_frame.grid_rowconfigure(1, weight=1)
        self.game_frame.grid_columnconfigure(0, weight=1)

        top_bar = tk.Frame(self.game_frame, bg=COLOR_FONDO)
        top_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        top_bar.grid_columnconfigure(1, weight=1)

        p1_info_frame = tk.Frame(top_bar, bg=COLOR_FONDO)
        p1_info_frame.grid(row=0, column=0, rowspan=2, sticky="w")
        self.p1_name_label = ttk.Label(p1_info_frame, text=self.players[0]['name'], font=("Helvetica", 14, "bold"))
        self.p1_name_label.pack(anchor="w")
        self.p1_score_canvas = tk.Canvas(p1_info_frame, width=120, height=40, bg=COLOR_FONDO, highlightthickness=0)
        self.p1_score_canvas.pack(anchor="w")

        self.turn_label = ttk.Label(top_bar, text="", font=("Helvetica", 18, "bold"), anchor="center")
        self.turn_label.grid(row=0, column=1, rowspan=2, sticky="nsew")

        p2_info_frame = tk.Frame(top_bar, bg=COLOR_FONDO)
        p2_info_frame.grid(row=0, column=2, rowspan=2, sticky="e")
        self.p2_name_label = ttk.Label(p2_info_frame, text=self.players[1]['name'], font=("Helvetica", 14, "bold"))
        self.p2_name_label.pack(anchor="e")
        self.p2_score_canvas = tk.Canvas(p2_info_frame, width=120, height=40, bg=COLOR_FONDO, highlightthickness=0)
        self.p2_score_canvas.pack(anchor="e")
        
        self.p1_timer_label = ttk.Label(top_bar, text=f"{self.initial_time}", font=("Courier", 40, "bold"))
        self.p1_timer_label.grid(row=0, column=0, rowspan=2, sticky="w", padx=(130, 0))
        self.p2_timer_label = ttk.Label(top_bar, text=f"{self.initial_time}", font=("Courier", 40, "bold"))
        self.p2_timer_label.grid(row=0, column=2, rowspan=2, sticky="e", padx=(0, 130))
        
        self.rosco_canvas = tk.Canvas(self.game_frame, bg=COLOR_FONDO, highlightthickness=0)
        self.rosco_canvas.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.rosco_canvas.bind("<Configure>", self.draw_rosco)
        
        self.answer_entry = tk.Entry(self.game_frame, font=("Arial", 20), justify="center", bg="white", fg="black", insertbackground="black", relief="flat")
        self.answer_entry.grid(row=2, column=0, sticky="ew", padx=100, pady=10, ipady=5)
        self.answer_entry.bind("<Return>", self.submit_answer)

        self.button_frame = tk.Frame(self.game_frame, bg=COLOR_FONDO)
        self.button_frame.grid(row=3, column=0, sticky="s", pady=10)
        self.respond_button = tk.Button(self.button_frame, text="Responder", command=self.submit_answer, font=("Helvetica", 12, "bold"), bg="#1e90ff", fg="white", relief="flat", width=15, height=2)
        self.respond_button.pack(side="left", padx=10)
        self.pasapalabra_button = tk.Button(self.button_frame, text="Pasapalabra", command=self.pasapalabra, font=("Helvetica", 12, "bold"), bg="#feca57", fg="black", relief="flat", width=15, height=2)
        self.pasapalabra_button.pack(side="left", padx=10)
        
        self.result_frame = tk.Frame(self.game_frame, bg=COLOR_FONDO)
        self.result_label = tk.Label(self.result_frame, text="", font=("Helvetica", 18, "bold"), justify="center", bg=COLOR_FONDO, fg="white")
        self.result_label.pack(pady=10)
        self.next_turn_button = tk.Button(self.result_frame, text="Pasar Turno", command=self.switch_player, font=("Helvetica", 12, "bold"), bg="#2edc71", fg="black", relief="flat", width=15, height=2)
        self.next_turn_button.pack(pady=10)

    def draw_score_circles(self):
        canvases = [self.p1_score_canvas, self.p2_score_canvas]
        for i, canvas in enumerate(canvases):
            canvas.delete("all")
            player = self.players[i]
            canvas.create_oval(5, 5, 35, 35, fill=COLOR_LETRA_CORRECTA, outline="white")
            canvas.create_text(20, 20, text=str(player['score']), font=("Helvetica", 12, "bold"), fill="black")
            canvas.create_oval(45, 5, 75, 35, fill=COLOR_LETRA_INCORRECTA, outline="white")
            canvas.create_text(60, 20, text=str(player['errors']), font=("Helvetica", 12, "bold"), fill="black")

    def draw_rosco(self, event=None):
        self.rosco_canvas.delete("all")
        width, height = self.rosco_canvas.winfo_width(), self.rosco_canvas.winfo_height()
        if width < 10 or height < 10: return
        center_x, center_y = width / 2, height / 2
        radius = min(width, height) * 0.4
        letra_radius = min(width, height) * 0.045
        
        player = self.players[self.current_player_idx]
        player_status = player['status']
        q_data = player['questions'][player['current_q']]
        current_letter_q = q_data['letra']
        
        color_map = {"pendiente": COLOR_LETRA_PENDIENTE, "correcta": COLOR_LETRA_CORRECTA, "incorrecta": COLOR_LETRA_INCORRECTA, "pasada": COLOR_LETRA_PASADA}
        
        for i, letra in enumerate(ALFABETO):
            angle = (i / len(ALFABETO)) * 2 * math.pi - (math.pi / 2)
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            is_current = letra == current_letter_q and player_status[letra] not in ['correcta', 'incorrecta']
            color = COLOR_LETRA_ACTUAL if is_current else color_map[player_status[letra]]
            self.rosco_canvas.create_oval(x - letra_radius, y - letra_radius, x + letra_radius, y + letra_radius, fill=color, outline="white", width=2)
            self.rosco_canvas.create_text(x, y, text=letra, font=("Helvetica", int(letra_radius*0.8), "bold"), fill="white")

        self.rosco_canvas.create_text(center_x, center_y, text=q_data['pregunta'], font=("Helvetica", 16),
                                     fill="white", width=radius * 1.5, justify="center")

    def start_turn(self):
        self.result_frame.grid_remove()
        self.answer_entry.grid()
        self.button_frame.grid()
        self.answer_entry.focus_set()
        
        player = self.players[self.current_player_idx]
        self.turn_label.config(text=f"Turno de {player['name']}")
        
        self.p1_timer_label.config(foreground="orange" if self.current_player_idx == 0 else "white")
        self.p1_name_label.config(foreground="orange" if self.current_player_idx == 0 else "white")
        self.p2_timer_label.config(foreground="orange" if self.current_player_idx == 1 else "white")
        self.p2_name_label.config(foreground="orange" if self.current_player_idx == 1 else "white")

        self.update_score_labels()
        self.next_question()
        if player['remaining_time'] > 0:
            self.update_timer()

    def update_timer(self):
        player = self.players[self.current_player_idx]
        if player['remaining_time'] > 0:
            player['remaining_time'] -= 1
            if self.current_player_idx == 0: self.p1_timer_label.config(text=f"{player['remaining_time']}")
            else: self.p2_timer_label.config(text=f"{player['remaining_time']}")
            self.timer_id = self.root.after(1000, self.update_timer)
        else:
            self.show_turn_results("¡Se acabó el tiempo!", "FIN DEL TIEMPO")
    
    def update_score_labels(self):
        self.p1_name_label.config(text=self.players[0]['name'])
        self.p2_name_label.config(text=self.players[1]['name'])
        self.draw_score_circles()

    def next_question(self):
        player = self.players[self.current_player_idx]
        start_q_index = player['current_q']
        while player['status'][player['questions'][player['current_q']]['letra']] in ["correcta", "incorrecta"]:
            player['current_q'] = (player['current_q'] + 1) % len(player['questions'])
            if player['current_q'] == start_q_index:
                self.check_game_over()
                return
        self.answer_entry.delete(0, tk.END)
        self.draw_rosco()

    def submit_answer(self, event=None):
        player = self.players[self.current_player_idx]
        q_data = player['questions'][player['current_q']]
        user_answer = self.answer_entry.get().strip().lower()
        if not user_answer: return

        # La respuesta se normaliza para la comparación
        respuesta_correcta_norm = self.normalizar_texto(q_data['respuesta'])
        
        if self.normalizar_texto(user_answer) == respuesta_correcta_norm:
            self.play_correct_sound()
            player['status'][q_data['letra']] = 'correcta'
            player['score'] += 1
            self.update_score_labels()
            if player['score'] == TOTAL_PREGUNTAS:
                messagebox.showinfo("¡Increíble!", f"¡{player['name']} ha completado el rosco!")
                self.show_turn_results("ROSCO COMPLETO", "ROSCO")
            else:
                player['current_q'] = (player['current_q'] + 1) % len(player['questions'])
                self.next_question()
        else:
            self.play_incorrect_sound()
            player['status'][q_data['letra']] = 'incorrecta'
            player['errors'] += 1
            self.update_score_labels()
            self.show_turn_results(f"Incorrecto. Era: {q_data['respuesta'].upper()}", "INCORRECTO")

    def pasapalabra(self):
        player = self.players[self.current_player_idx]
        q_data = player['questions'][player['current_q']]
        player['status'][q_data['letra']] = 'pasada'
        self.show_turn_results("Pasapalabra", "PASAPALABRA")

    def show_turn_results(self, message, result_type):
        if self.timer_id: self.root.after_cancel(self.timer_id)
        self.answer_entry.grid_remove()
        self.button_frame.grid_remove()
        self.result_frame.grid(row=2, column=0, sticky="ew", rowspan=2, padx=100, pady=10)

        color_map = {"INCORRECTO": "red", "PASAPALABRA": "yellow", "FIN DEL TIEMPO": "orange", "ROSCO": "cyan"}
        self.result_label.config(text=message, fg=color_map.get(result_type, "white"))
        self.draw_rosco()
        
    def switch_player(self):
        self.play_switch_turn_sound()
        current_player = self.players[self.current_player_idx]
        current_player['current_q'] = (current_player['current_q'] + 1) % len(current_player['questions'])
        self.current_player_idx = (self.current_player_idx + 1) % 2
        if self.check_game_over(): return
        self.start_turn()
    
    def check_game_over(self):
        game_over = True
        for p in self.players:
            has_pending = any(s in ["pendiente", "pasada"] for s in p['status'].values())
            if p['remaining_time'] > 0 and has_pending:
                game_over = False; break
        if game_over: self.end_game(); return True
        return False

    def end_game(self):
        if self.timer_id: self.root.after_cancel(self.timer_id)
        p1, p2 = self.players[0], self.players[1]
        
        if p1['score'] > p2['score']: winner_msg = f"¡Gana {p1['name']}!"
        elif p2['score'] > p1['score']: winner_msg = f"¡Gana {p2['name']}!"
        else:
            if p1['remaining_time'] > p2['remaining_time']: winner_msg = f"¡Empate! Gana {p1['name']} por tiempo"
            elif p2['remaining_time'] > p1['remaining_time']: winner_msg = f"¡Empate! Gana {p2['name']} por tiempo"
            else: winner_msg = "¡Un empate absoluto!"

        final_message = f"Fin del Juego\n\n{p1['name']}: {p1['score']} aciertos, {p1['errors']} errores, {p1['remaining_time']}s\n" \
                        f"{p2['name']}: {p2['score']} aciertos, {p2['errors']} errores, {p2['remaining_time']}s\n\n{winner_msg}"
        messagebox.showinfo("Resultados Finales", final_message)
        self.root.destroy()
        
    def normalizar_texto(self, texto):
        # Esta función es clave para comparar respuestas sin tildes
        import unicodedata
        return "".join(c for c in unicodedata.normalize('NFKD', texto) if unicodedata.category(c) != 'Mn').lower()


if __name__ == "__main__":
    root = tk.Tk()
    app = PasapalabraGame(root)
    root.mainloop()