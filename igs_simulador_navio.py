
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math, random, csv, time
from collections import deque
from datetime import datetime

# ============================================================
# SIMULADOR DIDÁTICO DE SISTEMA DE GÁS INERTE (IGS)
# Para estudos e testes em bancada virtual.
# Não é um sistema de controle para instalação naval real.
# ============================================================

class IGSSimulator:
    def __init__(self, root):
        self.root = root
        self.root.title("IGS - Simulador de Gás Inerte | Navio Petroleiro")
        self.root.geometry("1400x850")
        self.root.minsize(1100, 700)

        self.running = False
        self.last = time.time()
        self.elapsed = 0.0
        self.test_mode = False

        # Variáveis de processo
        self.fuel = 120.0          # kg/h
        self.comb_temp = 900.0     # °C
        self.scrubber_in = 320.0   # °C
        self.scrubber_out = 45.0   # °C
        self.water_level = 72.0    # %
        self.water_volume = 3.6     # m3
        self.water_pressure = 2.1   # bar
        self.water_temp = 38.0      # °C
        self.ph = 8.5
        self.igs_pressure = 0.35    # bar(g)
        self.igs_flow = 2500.0      # Nm3/h
        self.gas_volume = 5800.0    # Nm3
        self.o2 = 4.8               # %
        self.fan = False
        self.burner = False
        self.pump = False

        # Válvulas
        self.v_fuel = False
        self.v_water = False
        self.v_igs = False
        self.v_drain = False

        # Falhas simuláveis
        self.faults = {
            "sensor_temp": False,
            "sensor_pressure": False,
            "low_water": False,
            "high_o2": False,
            "fan_trip": False,
        }

        self.history = {
            "t": deque(maxlen=180),
            "temp": deque(maxlen=180),
            "pressure": deque(maxlen=180),
            "o2": deque(maxlen=180),
            "level": deque(maxlen=180),
            "flow": deque(maxlen=180),
        }
        self.events = deque(maxlen=100)

        self.build_style()
        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.update_loop()

    def close(self):
        self.running = False
        self.root.destroy()

    def build_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook", background="#101820")
        style.configure("TFrame", background="#101820")
        style.configure("TLabel", background="#101820", foreground="#e8f1f5")
        style.configure("Header.TLabel", font=("Arial", 18, "bold"),
                        background="#07131d", foreground="#ffffff")
        style.configure("Value.TLabel", font=("Consolas", 14, "bold"),
                        background="#07131d", foreground="#00ff66")
        style.configure("Alarm.TLabel", font=("Arial", 11, "bold"),
                        background="#07131d", foreground="#ffcc00")

    def build_ui(self):
        root = self.root
        root.configure(bg="#07131d")

        header = tk.Frame(root, bg="#07131d", height=60)
        header.pack(fill="x")
        tk.Label(header, text="SISTEMA DE GÁS INERTE (IGS)",
                 font=("Arial", 21, "bold"), fg="white", bg="#07131d").pack(side="left", padx=18, pady=12)
        self.status = tk.Label(header, text="● PARADO", font=("Arial", 14, "bold"),
                               fg="#ff4444", bg="#07131d")
        self.status.pack(side="right", padx=18)

        self.nb = ttk.Notebook(root)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_overview = tk.Frame(self.nb, bg="#0b1c28")
        self.tab_pid = tk.Frame(self.nb, bg="#0b1c28")
        self.tab_tests = tk.Frame(self.nb, bg="#0b1c28")
        self.tab_history = tk.Frame(self.nb, bg="#0b1c28")
        self.nb.add(self.tab_overview, text="Visão Geral")
        self.nb.add(self.tab_pid, text="P&ID / Planta")
        self.nb.add(self.tab_tests, text="Testes de Bancada")
        self.nb.add(self.tab_history, text="Histórico")

        self.build_overview()
        self.build_pid()
        self.build_tests()
        self.build_history()

        footer = tk.Frame(root, bg="#07131d")
        footer.pack(fill="x")
        tk.Label(footer, text="SIMULADOR EDUCACIONAL — não conectar diretamente a equipamentos reais",
                 fg="#ffcc66", bg="#07131d", font=("Arial", 9)).pack(side="left", padx=10, pady=4)
        tk.Label(footer, text="Python + Tkinter", fg="#8aa4b5", bg="#07131d").pack(side="right", padx=10)

    def metric(self, parent, row, col, title, unit, attr):
        box = tk.Frame(parent, bg="#07131d", highlightbackground="#1c566e",
                       highlightthickness=1)
        box.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
        tk.Label(box, text=title, fg="#9fc4d3", bg="#07131d",
                 font=("Arial", 10, "bold")).pack(anchor="w", padx=8, pady=(6,0))
        value = tk.Label(box, text="--", fg="#00ff66", bg="#07131d",
                         font=("Consolas", 18, "bold"))
        value.pack(anchor="w", padx=8)
        tk.Label(box, text=unit, fg="#668999", bg="#07131d").pack(anchor="w", padx=8, pady=(0,6))
        setattr(self, attr, value)

    def build_overview(self):
        t = self.tab_overview
        for i in range(4):
            t.grid_columnconfigure(i, weight=1)

        metrics = [
            ("O₂ no gás inerte", "%", "v_o2"),
            ("Pressão IGS", "bar(g)", "v_press"),
            ("Vazão IGS", "Nm³/h", "v_flow"),
            ("Volume de gás", "Nm³", "v_gas"),
            ("Temp. câmara", "°C", "v_temp"),
            ("Temp. saída scrubber", "°C", "v_scrub"),
            ("Nível água", "%", "v_level"),
            ("pH água", "", "v_ph"),
        ]
        for i, m in enumerate(metrics):
            self.metric(t, i//4, i%4, *m)

        control = tk.Frame(t, bg="#0b1c28")
        control.grid(row=2, column=0, columnspan=4, sticky="ew", pady=8)

        self.make_button(control, "▶ LIGAR IGS", self.start, "#0b8f3c").pack(side="left", padx=5)
        self.make_button(control, "■ PARAR IGS", self.stop, "#a52222").pack(side="left", padx=5)
        self.make_button(control, "↻ REINICIAR", self.reset, "#245d80").pack(side="left", padx=5)

        self.alarm_box = tk.Listbox(t, height=7, bg="#07131d", fg="#e9f2f5",
                                    selectbackground="#17465c", font=("Consolas", 10))
        self.alarm_box.grid(row=3, column=0, columnspan=4, sticky="nsew", padx=5, pady=5)

    def make_button(self, parent, text, command, color):
        return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                         activebackground=color, activeforeground="white",
                         font=("Arial", 11, "bold"), relief="flat", padx=14, pady=7)

    def build_pid(self):
        self.canvas = tk.Canvas(self.tab_pid, bg="#061018", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw_pid())

    def draw_pid(self):
        c = self.canvas
        c.delete("all")
        w, h = max(c.winfo_width(), 900), max(c.winfo_height(), 500)

        c.create_text(w/2, 25, text="P&ID SIMPLIFICADO — PROCESSO VIRTUAL",
                      fill="white", font=("Arial", 18, "bold"))

        # posições
        burner = (90, 170, 280, 300)
        scrub = (390, 120, 520, 330)
        water = (80, 400, 280, 490)
        fan = (650, 190, 790, 270)
        tank = (920, 150, 1130, 330)

        def box(xy, title, fill="#102a39"):
            c.create_rectangle(*xy, fill=fill, outline="#2bb8ff", width=2)
            x1,y1,x2,y2=xy
            c.create_text((x1+x2)/2, y1+22, text=title, fill="white",
                          font=("Arial", 12, "bold"))

        box(burner, "QUEIMADOR")
        c.create_text(185, 235, text="🔥", fill="#ff9d00", font=("Arial", 36))
        c.create_text(185, 275, text=f"{self.fuel:.0f} kg/h", fill="#00ff66",
                      font=("Consolas", 12, "bold"))

        box(scrub, "TORRE DE LAVAGEM")
        c.create_line(455, 155, 455, 300, fill="#00bfff", width=10)
        for y in (185, 225, 265):
            c.create_line(425, y, 485, y, fill="#77ddff", width=3)
        c.create_text(455, 315, text=f"Saída {self.scrubber_out:.1f} °C | pH {self.ph:.1f}",
                      fill="#00ff66", font=("Consolas", 10))

        box(water, "ÁGUA DE LAVAGEM")
        c.create_rectangle(100, 440, 260, 480, fill="#075d92", outline="#00bfff")
        level_y = 480 - 40*self.water_level/100
        c.create_rectangle(100, level_y, 260, 480, fill="#087fbf", outline="")
        c.create_text(180, 425, text=f"{self.water_level:.0f}% | {self.water_volume:.2f} m³",
                      fill="white", font=("Consolas", 11))

        box(fan, "VENTILADOR")
        c.create_oval(680, 205, 735, 260, outline="#5be7ff", width=3)
        c.create_text(755, 235, text="ON" if self.fan else "OFF",
                      fill="#00ff66" if self.fan else "#ff4444", font=("Arial", 12, "bold"))

        box(tank, "TANQUES DE CARGA")
        c.create_rectangle(950, 205, 1100, 285, outline="#7fdcff", width=3)
        c.create_text(1025, 245, text=f"GÁS INERTE\n{self.gas_volume:.0f} Nm³",
                      fill="#00ff66", font=("Consolas", 12, "bold"))

        # tubulações
        def pipe(points, color, width=7):
            c.create_line(*points, fill=color, width=width, smooth=True)
        pipe((280,235,390,235), "#ff4d36")
        pipe((520,235,650,235), "#4cff79")
        pipe((790,235,920,235), "#4cff79")
        pipe((180,400,180,330), "#28bfff")
        pipe((280,445,455,445,455,330), "#28bfff")

        # instrumentos
        c.create_oval(575, 180, 625, 230, fill="#102a39", outline="#ffd34d", width=2)
        c.create_text(600,205,text=f"P\n{self.igs_pressure:.2f}",fill="white",
                      font=("Consolas",9,"bold"))
        c.create_oval(805, 180, 855, 230, fill="#102a39", outline="#ffd34d", width=2)
        c.create_text(830,205,text=f"O₂\n{self.o2:.1f}%",fill="white",
                      font=("Consolas",9,"bold"))

        c.create_text(w/2, h-30,
                      text="Combustão → Lavagem → Ventilação → Distribuição de gás inerte",
                      fill="#8fb6c5", font=("Arial", 11))

    def build_tests(self):
        t = self.tab_tests
        left = tk.Frame(t, bg="#0b1c28")
        left.pack(side="left", fill="y", padx=10, pady=10)
        right = tk.Frame(t, bg="#0b1c28")
        right.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        tk.Label(left, text="CONTROLES", fg="white", bg="#0b1c28",
                 font=("Arial", 15, "bold")).pack(anchor="w", pady=8)

        self.make_button(left, "Queimador", self.toggle_burner, "#315e75").pack(fill="x", pady=3)
        self.make_button(left, "Ventilador", self.toggle_fan, "#315e75").pack(fill="x", pady=3)
        self.make_button(left, "Bomba de água", self.toggle_pump, "#315e75").pack(fill="x", pady=3)

        tk.Label(left, text="FALHAS SIMULADAS", fg="#ffcc66", bg="#0b1c28",
                 font=("Arial", 13, "bold")).pack(anchor="w", pady=(20,5))

        for key, label in [
            ("sensor_temp", "Sensor de temperatura"),
            ("sensor_pressure", "Sensor de pressão"),
            ("low_water", "Baixo nível de água"),
            ("high_o2", "O₂ alto"),
            ("fan_trip", "Trip do ventilador"),
        ]:
            var = tk.BooleanVar(value=False)
            cb = tk.Checkbutton(left, text=label, variable=var, command=lambda k=key,v=var:self.set_fault(k,v.get()),
                                bg="#0b1c28", fg="#e9f2f5", selectcolor="#17313e",
                                activebackground="#0b1c28", activeforeground="white")
            cb.pack(anchor="w")

        tk.Label(left, text="TESTE DE VARIÁVEIS", fg="#7fdcff", bg="#0b1c28",
                 font=("Arial", 13, "bold")).pack(anchor="w", pady=(20,5))

        self.test_scale = tk.Scale(left, from_=0, to=200, orient="horizontal",
                                   label="Carga de combustível (%)", bg="#0b1c28",
                                   fg="white", troughcolor="#17313e",
                                   highlightthickness=0)
        self.test_scale.set(100)
        self.test_scale.pack(fill="x")

        self.make_button(left, "Aplicar carga", self.apply_load, "#245d80").pack(fill="x", pady=5)

        self.test_info = tk.Label(right, text="", justify="left", anchor="nw",
                                  bg="#07131d", fg="#cde8f2", font=("Consolas", 11))
        self.test_info.pack(fill="both", expand=True)

    def build_history(self):
        t = self.tab_history
        top = tk.Frame(t, bg="#0b1c28")
        top.pack(fill="x")
        self.make_button(top, "Exportar CSV", self.export_csv, "#245d80").pack(side="left", padx=5, pady=5)
        self.make_button(top, "Limpar histórico", self.clear_history, "#6d3d2f").pack(side="left", padx=5)

        self.graph = tk.Canvas(t, bg="#061018", highlightthickness=0)
        self.graph.pack(fill="both", expand=True, padx=8, pady=8)

        tk.Label(t, text="EVENTOS REGISTRADOS", bg="#0b1c28", fg="white",
                 font=("Arial", 11, "bold")).pack(anchor="w", padx=8)
        self.event_box = tk.Listbox(t, height=6, bg="#07131d", fg="#cde8f2",
                                    font=("Consolas", 9))
        self.event_box.pack(fill="x", padx=8, pady=(2, 8))

    # ------------------ controles ------------------
    def start(self):
        self.running = True
        self.burner = True
        self.fan = True
        self.pump = True
        self.v_fuel = True
        self.v_water = True
        self.v_igs = True
        self.log("IGS iniciado.")

    def stop(self):
        self.running = False
        self.burner = False
        self.fan = False
        self.pump = False
        self.v_fuel = False
        self.v_water = False
        self.v_igs = False
        self.log("IGS parado.")

    def reset(self):
        self.stop()
        self.fuel = 120
        self.comb_temp = 900
        self.scrubber_in = 320
        self.scrubber_out = 45
        self.water_level = 72
        self.water_volume = 3.6
        self.water_pressure = 2.1
        self.water_temp = 38
        self.ph = 8.5
        self.igs_pressure = 0.35
        self.igs_flow = 2500
        self.gas_volume = 5800
        self.o2 = 4.8
        self.elapsed = 0.0
        self.last = time.time()
        for q in self.history.values():
            q.clear()
        self.events.clear()
        self.log("Simulação reiniciada.")

    def toggle_burner(self):
        self.burner = not self.burner
        self.v_fuel = self.burner

    def toggle_fan(self):
        if not self.faults["fan_trip"]:
            self.fan = not self.fan
        else:
            self.log("Comando bloqueado: trip do ventilador ativo.")

    def toggle_pump(self):
        self.pump = not self.pump
        self.v_water = self.pump

    def set_fault(self, key, value):
        self.faults[key] = value
        self.log(("Falha ativada: " if value else "Falha removida: ") + key)

    def apply_load(self):
        self.fuel = 120 * self.test_scale.get() / 100
        self.log(f"Carga de combustível ajustada para {self.fuel:.1f} kg/h.")

    # ------------------ processo virtual ------------------
    def simulate(self, dt):
        if not self.running:
            self.igs_flow *= 0.96
            self.igs_pressure *= 0.985
            self.gas_volume = max(0, self.gas_volume - self.igs_flow*dt/3600*0.05)
            self.comb_temp += (25-self.comb_temp)*dt/8
            self.scrubber_in += (25-self.scrubber_in)*dt/20
            self.scrubber_out += (25-self.scrubber_out)*dt/20
            return

        # Queima
        target_temp = 25 + self.fuel * 7.3 if self.burner and self.v_fuel else 100
        self.comb_temp += (target_temp - self.comb_temp) * min(dt/4, 1)

        # Gás produzido pelo processo de combustão (modelo simplificado)
        target_flow = self.fuel * 20.8 if self.burner else 0
        if self.fan and not self.faults["fan_trip"]:
            self.igs_flow += (target_flow - self.igs_flow) * min(dt/5, 1)
        else:
            self.igs_flow *= max(0, 1-dt/3)

        # Scrubber
        self.scrubber_in += (self.comb_temp - self.scrubber_in) * min(dt/3, 1)
        target_out = 40 + (self.scrubber_in-40)*0.035
        if self.pump and self.v_water:
            self.scrubber_out += (target_out - self.scrubber_out) * min(dt/4, 1)
        else:
            self.scrubber_out += (self.scrubber_in - self.scrubber_out) * min(dt/8, 1)

        # Água
        if self.pump:
            self.water_level += 0.003*dt
            self.water_pressure += (2.2-self.water_pressure)*0.4*dt
        else:
            self.water_level -= 0.01*dt
            self.water_pressure += (0.4-self.water_pressure)*0.2*dt
        self.water_level = max(0, min(100, self.water_level))
        self.water_volume = 0.05*self.water_level
        self.water_temp += (self.scrubber_out- self.water_temp)*0.02*dt

        # pH simplificado
        self.ph += (8.5-self.ph)*0.015*dt
        if self.scrubber_in > 500:
            self.ph -= 0.005*dt

        # O2
        target_o2 = 3.2 + random.uniform(-0.08,0.08) if self.burner else 20.9
        if self.faults["high_o2"]:
            target_o2 = 8.0
        self.o2 += (target_o2-self.o2)*min(dt/8,1)

        # Pressão e volume
        target_p = 0.35 if self.fan and self.v_igs else 0.05
        self.igs_pressure += (target_p-self.igs_pressure)*min(dt/3,1)
        if self.faults["sensor_pressure"]:
            self.igs_pressure = 0.10

        self.gas_volume += self.igs_flow*dt/3600*0.08
        self.gas_volume -= 12*dt/3600
        self.gas_volume = max(0, self.gas_volume)

        # Falha de sensor de temperatura
        if self.faults["sensor_temp"]:
            self.comb_temp = 999.0

        # Baixo nível forçado
        if self.faults["low_water"]:
            self.water_level = 10.0
            self.water_volume = 0.5

    def update_loop(self):
        now = time.time()
        dt = min(now-self.last, 0.5)
        self.last = now
        self.elapsed += dt

        self.simulate(dt)
        self.record()
        self.update_widgets()
        self.check_alarms()
        self.draw_history()
        self.draw_pid()

        self.root.after(250, self.update_loop)

    def record(self):
        self.history["t"].append(self.elapsed/60)
        self.history["temp"].append(self.comb_temp)
        self.history["pressure"].append(self.igs_pressure)
        self.history["o2"].append(self.o2)
        self.history["level"].append(self.water_level)
        self.history["flow"].append(self.igs_flow)

    def update_widgets(self):
        self.v_o2.config(text=f"{self.o2:.2f}")
        self.v_press.config(text=f"{self.igs_pressure:.3f}")
        self.v_flow.config(text=f"{self.igs_flow:.0f}")
        self.v_gas.config(text=f"{self.gas_volume:.0f}")
        self.v_temp.config(text=f"{self.comb_temp:.1f}")
        self.v_scrub.config(text=f"{self.scrubber_out:.1f}")
        self.v_level.config(text=f"{self.water_level:.1f}")
        self.v_ph.config(text=f"{self.ph:.2f}")

        if self.running:
            self.status.config(text="● OPERACIONAL", fg="#00ff66")
        else:
            self.status.config(text="● PARADO", fg="#ff4444")

        info = (
            "ESTADO DA BANCADA VIRTUAL\n\n"
            f"IGS: {'LIGADO' if self.running else 'DESLIGADO'}\n"
            f"Queimador: {'LIGADO' if self.burner else 'DESLIGADO'}\n"
            f"Ventilador: {'LIGADO' if self.fan else 'DESLIGADO'}\n"
            f"Bomba: {'LIGADA' if self.pump else 'DESLIGADA'}\n\n"
            f"Combustível: {self.fuel:.1f} kg/h\n"
            f"Temperatura câmara: {self.comb_temp:.1f} °C\n"
            f"Temperatura entrada scrubber: {self.scrubber_in:.1f} °C\n"
            f"Temperatura saída scrubber: {self.scrubber_out:.1f} °C\n"
            f"Água: {self.water_volume:.2f} m³ / {self.water_level:.1f}%\n"
            f"Pressão água: {self.water_pressure:.2f} bar\n"
            f"pH: {self.ph:.2f}\n"
            f"O₂: {self.o2:.2f}%\n"
            f"Pressão IGS: {self.igs_pressure:.3f} bar(g)\n"
            f"Vazão IGS: {self.igs_flow:.0f} Nm³/h\n"
            f"Volume gás: {self.gas_volume:.0f} Nm³\n"
        )
        self.test_info.config(text=info)

        # Eventos registrados (aba Histórico)
        if hasattr(self, "event_box"):
            self.event_box.delete(0, tk.END)
            for ev in list(self.events)[:30]:
                self.event_box.insert(tk.END, ev)

    def check_alarms(self):
        alarms = []
        if self.o2 > 5.0:
            alarms.append("ALTA CONCENTRAÇÃO DE O₂")
        if self.igs_pressure < 0.15 and self.running:
            alarms.append("BAIXA PRESSÃO DO IGS")
        if self.water_level < 25:
            alarms.append("BAIXO NÍVEL DE ÁGUA")
        if self.scrubber_out > 70:
            alarms.append("ALTA TEMPERATURA NA SAÍDA DO SCRUBBER")
        if self.comb_temp > 1000:
            alarms.append("ALTA TEMPERATURA DA CÂMARA")
        if self.faults["fan_trip"]:
            alarms.append("TRIP DO VENTILADOR")
        if self.faults["sensor_temp"]:
            alarms.append("FALHA SENSOR TEMPERATURA")
        if self.faults["sensor_pressure"]:
            alarms.append("FALHA SENSOR PRESSÃO")

        self.alarm_box.delete(0, tk.END)
        if not alarms:
            self.alarm_box.insert(tk.END, "● SISTEMA SEM ALARMES CRÍTICOS")
        else:
            for a in alarms:
                self.alarm_box.insert(tk.END, "⚠ " + a)

    def log(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.events.appendleft(f"[{stamp}] {text}")

    def draw_history(self):
        c = self.graph
        c.delete("all")
        w, h = max(c.winfo_width(), 700), max(c.winfo_height(), 400)
        left, top, right, bottom = 60, 30, w-20, h-45
        c.create_rectangle(left, top, right, bottom, outline="#2a5366")

        c.create_text(w/2, 12, text="TENDÊNCIAS DO PROCESSO",
                      fill="white", font=("Arial", 14, "bold"))

        n = len(self.history["t"])
        if n < 2:
            return

        series = [
            ("O₂ (%)", list(self.history["o2"]), "#ffcc33"),
            ("Pressão (bar)", list(self.history["pressure"]), "#44ddff"),
            ("Nível água (%)", list(self.history["level"]), "#55ff88"),
        ]
        maxv = max(10, max(max(vals) for _, vals, _ in series))
        minv = min(0, min(min(vals) for _, vals, _ in series))

        # grade
        for i in range(6):
            y = top + i*(bottom-top)/5
            c.create_line(left, y, right, y, fill="#17313e")
            val = maxv - i*(maxv-minv)/5
            c.create_text(35, y, text=f"{val:.1f}", fill="#7895a2")

        for idx, (name, vals, color) in enumerate(series):
            pts = []
            for i, v in enumerate(vals):
                x = left + i*(right-left)/max(1,n-1)
                y = bottom - (v-minv)/(maxv-minv)*(bottom-top)
                pts.extend((x,y))
            if len(pts) >= 4:
                c.create_line(*pts, fill=color, width=2)
            c.create_text(right-100, top+18*idx,
                          text=name, fill=color, anchor="w")

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title="Salvar histórico", defaultextension=".csv",
            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(["tempo_min","temperatura_camara_C","pressao_igs_bar",
                         "O2_percent","nivel_agua_percent","vazao_Nm3_h"])
            for i in range(len(self.history["t"])):
                wr.writerow([
                    self.history["t"][i], self.history["temp"][i],
                    self.history["pressure"][i], self.history["o2"][i],
                    self.history["level"][i], self.history["flow"][i]
                ])
        messagebox.showinfo("Exportação", "Histórico exportado com sucesso.")

    def clear_history(self):
        for q in self.history.values():
            q.clear()
        self.log("Histórico apagado.")

if __name__ == "__main__":
    root = tk.Tk()
    app = IGSSimulator(root)
    root.mainloop()
