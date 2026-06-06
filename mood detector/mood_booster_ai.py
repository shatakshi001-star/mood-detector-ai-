# ============================================================
# MOOD BOOSTER AI - Enhanced Version
# ============================================================
# INSTALL DEPENDENCIES:
#   pip install opencv-python deepface pillow qrcode[pil] anthropic tf-keras
#
# OPTIONAL (for better DeepFace performance):
#   pip install tensorflow
#
# USAGE:
#   python mood_booster_ai.py
#   Set ANTHROPIC_API_KEY env variable for AI-powered chat.
# ============================================================

import cv2
import qrcode
import json
import os
import threading
from datetime import datetime

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("[WARN] DeepFace not installed. Camera will still work but mood detection will be skipped.")

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

import tkinter as tk
from tkinter import ttk, font
from PIL import Image, ImageTk, ImageDraw, ImageFilter

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

BG        = "#0f0f12"
BG2       = "#1a1a22"
BG3       = "#242432"
BG4       = "#2e2e3e"
ACCENT    = "#7c6ef5"
ACCENT2   = "#a78bfa"
FG        = "#f0eff8"
FG2       = "#a09ec0"
FG3       = "#5a587a"
SUCCESS   = "#34d399"
WARN      = "#f59e0b"
DANGER    = "#f87171"

# ─────────────────────────────────────────────
# RECOMMENDATION DATA
# ─────────────────────────────────────────────

MOOD_DATA = {
    "happy": {
        "emoji": "😄", "desc": "Positive and energized",
        "games":  ["Rocket League", "Minecraft", "Fall Guys", "Hades"],
        "songs":  ["Happy – Pharrell Williams", "Good Life – OneRepublic", "Levitating – Dua Lipa", "Uptown Funk – Bruno Mars"],
        "movies": ["Soul", "Toy Story 3", "The Secret Life of Pets", "Crazy Rich Asians"],
        "tip":    "Your positive energy is contagious. Channel it into something creative or social today!"
    },
    "sad": {
        "emoji": "😔", "desc": "Reflective and low energy",
        "games":  ["Stardew Valley", "Animal Crossing", "Journey", "Gris"],
        "songs":  ["Count On Me – Bruno Mars", "Fight Song – Rachel Platten", "Here Comes the Sun – Beatles"],
        "movies": ["Up", "Soul", "Inside Out", "The Secret Garden"],
        "tip":    "It's okay to feel this way. Gentle activities and comforting stories can help lift your spirit."
    },
    "angry": {
        "emoji": "😤", "desc": "Tense and frustrated",
        "games":  ["Tetris", "Mini Metro", "Candy Crush", "Monument Valley"],
        "songs":  ["Weightless – Marconi Union", "Clair de Lune – Debussy", "Calm Piano Mix", "River Flows in You"],
        "movies": ["Kung Fu Panda", "Zootopia", "Chef", "Spirited Away"],
        "tip":    "Channel that energy constructively. A short walk or Tetris can reset your headspace."
    },
    "anxious": {
        "emoji": "😰", "desc": "Worried and restless",
        "games":  ["Stardew Valley", "Journey", "Flower", "Alto's Odyssey"],
        "songs":  ["Breathe Me – Sia", "Ocean – Frank Ocean", "Holocene – Bon Iver", "Somewhere Over the Rainbow"],
        "movies": ["Julie & Julia", "Chef", "Princess Mononoke", "Paddington"],
        "tip":    "Take slow deep breaths. Grounding activities like casual games or familiar music really help."
    },
    "neutral": {
        "emoji": "😐", "desc": "Balanced and composed",
        "games":  ["Among Us", "Monument Valley", "The Room", "Portal 2"],
        "songs":  ["Sunflower – Post Malone", "Blinding Lights – The Weeknd", "Stay With Me – Sam Smith"],
        "movies": ["The Intern", "Forrest Gump", "About Time", "The Grand Budapest Hotel"],
        "tip":    "A calm state is perfect for exploring new things. You're open to any experience right now."
    },
    "tired": {
        "emoji": "😴", "desc": "Drained and low energy",
        "games":  ["Alto's Odyssey", "Flower", "Prune", "Feather"],
        "songs":  ["Comptine d'un Autre Été – Yann Tiersen", "Nuvole Bianche – Einaudi", "Clair de Lune"],
        "movies": ["My Neighbor Totoro", "Spirited Away", "Howl's Moving Castle", "Kiki's Delivery Service"],
        "tip":    "Rest is productive. Gentle music and a cozy movie can recharge you beautifully."
    },
    "fear": {
        "emoji": "😨", "desc": "Unsettled and on edge",
        "games":  ["Stardew Valley", "Abzû", "Journey", "Flower"],
        "songs":  ["Safe & Sound – Taylor Swift", "You Are Loved – Josh Groban", "Somewhere Over the Rainbow"],
        "movies": ["The Grand Budapest Hotel", "Amélie", "Paddington", "Brave"],
        "tip":    "You're safe. Familiar comforts and light entertainment can help you feel grounded."
    },
    "surprise": {
        "emoji": "😲", "desc": "Alert and curious",
        "games":  ["Portal 2", "The Witness", "The Room", "Baba is You"],
        "songs":  ["Electric Feel – MGMT", "Mr. Brightside – The Killers", "Uptown Funk"],
        "movies": ["Arrival", "Interstellar", "Everything Everywhere All at Once"],
        "tip":    "Harness that curiosity! Puzzle games and thought-provoking films are perfect right now."
    },
    "disgust": {
        "emoji": "🤢", "desc": "Unsettled and discontent",
        "games":  ["Mini Metro", "Picross", "Flow Free", "2048"],
        "songs":  ["Vienna – Billy Joel", "Don't Stop Me Now – Queen", "Lovely Day – Bill Withers"],
        "movies": ["Chef", "Julie & Julia", "Eat Pray Love", "The Hundred-Foot Journey"],
        "tip":    "Sometimes we need a reset. A comfort film or calming playlist can shift your mood nicely."
    },
}

EMOTION_MAP = {
    "happy": "happy", "sad": "sad", "angry": "angry",
    "fear": "fear", "surprise": "surprise", "disgust": "disgust",
    "neutral": "neutral"
}

QUESTIONS = [
    {
        "id": "q_mood",
        "text": "How would you describe your current mood?",
        "options": [
            ("😄 Happy & upbeat",    "happy"),
            ("😔 Down & low",        "sad"),
            ("😤 Stressed / angry",  "angry"),
            ("😰 Anxious / worried", "anxious"),
            ("😐 Neutral / calm",    "neutral"),
            ("😴 Tired / drained",   "tired"),
        ]
    },
    {
        "id": "q_energy",
        "text": "What's your energy level right now?",
        "options": [
            ("⚡ High energy", "high"),
            ("🔋 Moderate",    "medium"),
            ("🪫 Very low",    "low"),
        ]
    },
    {
        "id": "q_mind",
        "text": "What's been on your mind lately?",
        "options": [
            ("💼 Work / studies",    "work"),
            ("👥 Relationships",     "social"),
            ("💪 Health / fitness",  "health"),
            ("🌤️ Nothing much",      "nothing"),
            ("🎨 Creative ideas",    "creativity"),
        ]
    },
    {
        "id": "q_activity",
        "text": "What kind of activity sounds most appealing?",
        "options": [
            ("🏃 Active / exciting",         "active"),
            ("🛋️ Chill & relaxing",          "chill"),
            ("🎨 Creative & expressive",     "creative"),
            ("🤝 Social & fun",              "social"),
            ("🧘 Solo / introspective",      "solo"),
        ]
    },
    {
        "id": "q_stress",
        "text": "How's your overall stress level?",
        "options": [
            ("😌 Very low",  "1"),
            ("🙂 Low",       "2"),
            ("😐 Moderate",  "3"),
            ("😬 High",      "4"),
            ("🤯 Very high", "5"),
        ]
    },
    {
        "id": "q_social",
        "text": "What's your social vibe today?",
        "options": [
            ("🥳 Want company",  "social"),
            ("🤫 Just me-time",  "solo"),
            ("🤷 Either works",  "maybe"),
        ]
    },
]

# ─────────────────────────────────────────────
# UTILITY HELPERS
# ─────────────────────────────────────────────

def make_rounded_image(img: Image.Image, radius: int = 16) -> ImageTk.PhotoImage:
    img = img.convert("RGBA")
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, img.width, img.height], radius=radius, fill=255)
    img.putalpha(mask)
    return ImageTk.PhotoImage(img)


def ai_chat_reply(mood: str, message: str) -> str:
    """Call Claude API for empathetic chat reply."""
    if not ANTHROPIC_AVAILABLE or not ANTHROPIC_API_KEY:
        fallback = {
            "sad":     "I hear you. Remember that tough times are temporary — you're stronger than you think.",
            "angry":   "Take a breath. It's okay to feel frustrated. What might help you feel calmer right now?",
            "happy":   "That's wonderful! Keep riding that wave of positivity — what's made you feel this way?",
            "anxious": "You're not alone. Try focusing on just the next small step, not the whole picture.",
            "tired":   "Rest is important. Be gentle with yourself — you deserve a break.",
        }
        for k, v in fallback.items():
            if k in message.lower() or k == mood:
                return v
        return "I'm here to listen and help you feel better. What's on your mind?"

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    try:
        resp = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=150,
            messages=[{
                "role": "user",
                "content": (
                    f"You are a warm, empathetic mood assistant. "
                    f"The user is feeling {mood}. "
                    f"Respond in 1-2 short supportive sentences. "
                    f"User says: \"{message}\""
                )
            }]
        )
        return resp.content[0].text.strip()
    except Exception as e:
        return f"I'm here for you! (API error: {e})"


# ─────────────────────────────────────────────
# MAIN APP
# ─────────────────────────────────────────────

class MoodBoosterApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("MoodBoost AI")
        self.root.geometry("860x680")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.minsize(700, 560)

        # State
        self.detected_mood   = "neutral"
        self.detected_conf   = 0
        self.final_mood      = "neutral"
        self.answers         = {}
        self.cam             = None
        self.cam_running     = False
        self.current_frame   = None

        # Fonts
        self.f_title  = ("Segoe UI", 22, "bold")
        self.f_h2     = ("Segoe UI", 16, "bold")
        self.f_h3     = ("Segoe UI", 13, "bold")
        self.f_body   = ("Segoe UI", 12)
        self.f_small  = ("Segoe UI", 10)
        self.f_tag    = ("Segoe UI", 9, "bold")
        self.f_mono   = ("Courier New", 9)

        self.build_ui()
        self.show_screen("start")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    # ── LAYOUT ──────────────────────────────────

    def build_ui(self):
        # Header bar
        self.header = tk.Frame(self.root, bg=BG2, height=56)
        self.header.pack(fill="x", side="top")
        self.header.pack_propagate(False)

        hicon = tk.Label(self.header, text="🧠", bg=BG2, font=("Segoe UI", 20))
        hicon.pack(side="left", padx=(18, 8), pady=8)
        tk.Label(self.header, text="MoodBoost AI", bg=BG2, fg=FG,
                 font=("Segoe UI", 14, "bold")).pack(side="left", pady=8)
        self.step_label = tk.Label(self.header, text="", bg=BG2, fg=FG3,
                                   font=self.f_small)
        self.step_label.pack(side="right", padx=20)

        # Progress bar
        self.prog_bg = tk.Frame(self.root, bg=BG3, height=3)
        self.prog_bg.pack(fill="x")
        self.prog_fill = tk.Frame(self.prog_bg, bg=ACCENT, height=3)
        self.prog_fill.place(x=0, y=0, relheight=1, relwidth=0)

        # Content area (scrollable)
        self.canvas_frame = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.root, orient="vertical",
                                       command=self.canvas_frame.yview)
        self.content = tk.Frame(self.canvas_frame, bg=BG)
        self.content.bind("<Configure>", lambda e: self.canvas_frame.configure(
            scrollregion=self.canvas_frame.bbox("all")))
        self.canvas_frame.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas_frame.configure(yscrollcommand=self.scrollbar.set)
        self.canvas_frame.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas_frame.bind("<MouseWheel>",
            lambda e: self.canvas_frame.yview_scroll(-1*(e.delta//120), "units"))

        # Screens dict
        self.screens = {}
        for sid in ["start", "camera", "analyzing", "questions", "generating", "results"]:
            f = tk.Frame(self.content, bg=BG)
            self.screens[sid] = f

        self._build_start()
        self._build_camera()
        self._build_analyzing()
        self._build_questions()
        self._build_generating()
        self._build_results()

    def show_screen(self, sid):
        for f in self.screens.values():
            f.pack_forget()
        self.screens[sid].pack(fill="both", expand=True, padx=32, pady=24)
        self.canvas_frame.yview_moveto(0)
        steps = {"start": 0, "camera": 0.33, "analyzing": 0.33,
                 "questions": 0.66, "generating": 0.66, "results": 1.0}
        labels = {"start": "", "camera": "Step 1 of 3 — Camera",
                  "analyzing": "Step 1 of 3 — Analyzing",
                  "questions": "Step 2 of 3 — Questions",
                  "generating": "Step 2 of 3 — Generating",
                  "results": "Step 3 of 3 — Results"}
        self.prog_fill.place(relwidth=steps.get(sid, 0))
        self.step_label.config(text=labels.get(sid, ""))

    # ── WIDGETS ─────────────────────────────────

    def card(self, parent, **kw):
        f = tk.Frame(parent, bg=BG2, bd=0, relief="flat", **kw)
        return f

    def label(self, parent, text, fg=FG, font=None, **kw):
        font = font or self.f_body
        return tk.Label(parent, text=text, bg=parent["bg"], fg=fg,
                        font=font, **kw)

    def btn(self, parent, text, cmd, primary=True, width=22):
        bg = ACCENT if primary else BG3
        fg_col = "#fff" if primary else FG2
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg_col,
                      font=self.f_h3, relief="flat", cursor="hand2",
                      padx=18, pady=9, width=width,
                      activebackground=ACCENT2 if primary else BG4,
                      activeforeground="#fff")
        b.bind("<Enter>", lambda e: b.config(bg=ACCENT2 if primary else BG4))
        b.bind("<Leave>", lambda e: b.config(bg=ACCENT if primary else BG3))
        return b

    def section_title(self, parent, text):
        tk.Label(parent, text=text, bg=BG, fg=ACCENT2,
                 font=self.f_tag).pack(anchor="w", pady=(0, 4))

    # ── START SCREEN ────────────────────────────

    def _build_start(self):
        f = self.screens["start"]
        tk.Frame(f, bg=BG, height=20).pack()

        icon_f = tk.Frame(f, bg=BG2, width=84, height=84)
        icon_f.pack(pady=(0, 20))
        icon_f.pack_propagate(False)
        tk.Label(icon_f, text="🎭", bg=BG2, font=("Segoe UI", 38)).place(
            relx=0.5, rely=0.5, anchor="center")

        self.label(f, "Understand your mood,", font=self.f_title).pack()
        self.label(f, "boost your day",
                   font=self.f_title, fg=ACCENT2).pack(pady=(0, 10))
        self.label(f, "Camera detects your emotion, then personalized questions\nfine-tune recommendations just for you.",
                   fg=FG2, justify="center").pack(pady=(0, 30))

        self.btn(f, "📷  Start Camera Detection", self.start_camera).pack(pady=4)
        self.btn(f, "⏭   Skip — Enter Mood Manually",
                 self.skip_to_questions, primary=False).pack(pady=4)

        tk.Frame(f, bg=BG, height=20).pack()
        stats = tk.Frame(f, bg=BG)
        stats.pack()
        for val, lbl in [("9", "Emotions"), ("3", "Steps"), ("∞", "Vibes")]:
            c = tk.Frame(stats, bg=BG, padx=28)
            c.pack(side="left")
            tk.Label(c, text=val, bg=BG, fg=ACCENT2,
                     font=("Segoe UI", 22, "bold")).pack()
            tk.Label(c, text=lbl, bg=BG, fg=FG3,
                     font=self.f_small).pack()

        if not DEEPFACE_AVAILABLE:
            tk.Label(f, text="⚠  DeepFace not installed — camera will capture but skip AI detection",
                     bg=BG, fg=WARN, font=self.f_small, wraplength=480).pack(pady=(20, 0))

    # ── CAMERA SCREEN ───────────────────────────

    def _build_camera(self):
        f = self.screens["camera"]
        self.label(f, "Position your face in the frame", fg=FG2,
                   font=self.f_small).pack(pady=(0, 12))

        # Video label
        self.video_label = tk.Label(f, bg=BG3,
                                    width=480, height=360)
        self.video_label.pack(pady=(0, 12))

        self.cam_status = self.label(f, "Starting camera…", fg=FG3)
        self.cam_status.pack(pady=(0, 12))

        bf = tk.Frame(f, bg=BG)
        bf.pack()
        self.capture_btn = self.btn(
            bf, "📸  Capture & Detect Mood", self.capture_and_analyze)
        self.capture_btn.pack(side="left", padx=6)
        self.capture_btn.config(state="disabled")
        self.btn(bf, "⏭  Skip", self.skip_to_questions,
                 primary=False, width=14).pack(side="left", padx=6)

    # ── ANALYZING SCREEN ────────────────────────

    def _build_analyzing(self):
        f = self.screens["analyzing"]
        tk.Frame(f, bg=BG, height=60).pack()
        self.analyze_spinner_lbl = self.label(
            f, "⏳", font=("Segoe UI", 36))
        self.analyze_spinner_lbl.pack()
        self.analyze_msg = self.label(
            f, "Processing facial cues…", font=self.f_h2)
        self.analyze_msg.pack(pady=(10, 4))
        self.label(f, "This takes just a moment", fg=FG3).pack()
        self.captured_lbl = tk.Label(f, bg=BG)
        self.captured_lbl.pack(pady=16)

    # ── QUESTIONS SCREEN ────────────────────────

    def _build_questions(self):
        f = self.screens["questions"]
        self.detected_badge = self.label(
            f, "🎭  Camera detected: neutral",
            fg=ACCENT2, font=("Segoe UI", 11, "bold"))
        self.detected_badge.pack(anchor="w", pady=(0, 6))
        self.label(f, "A few quick questions help us tune your recommendations.",
                   fg=FG2).pack(anchor="w", pady=(0, 18))

        self.q_vars = {}
        for q in QUESTIONS:
            qf = self.card(f)
            qf.pack(fill="x", pady=6, ipady=10)
            self.label(qf, q["text"], font=self.f_h3).pack(
                anchor="w", padx=14, pady=(10, 8))

            var = tk.StringVar(value="")
            self.q_vars[q["id"]] = var
            opts_frame = tk.Frame(qf, bg=BG2)
            opts_frame.pack(fill="x", padx=14, pady=(0, 10))

            for label_text, value in q["options"]:
                rb = tk.Radiobutton(
                    opts_frame, text=label_text, variable=var, value=value,
                    bg=BG2, fg=FG2, selectcolor=BG3,
                    activebackground=BG3, activeforeground=FG,
                    font=self.f_body, cursor="hand2",
                    command=self._check_q_complete,
                    indicatoron=0, relief="flat",
                    padx=12, pady=6
                )
                rb.pack(side="left", padx=4, pady=2)
                rb.bind("<Enter>", lambda e, b=rb: b.config(fg=FG, bg=BG3))
                rb.bind("<Leave>", lambda e, b=rb, v=var, val=value:
                        b.config(fg=ACCENT2 if v.get()==val else FG2,
                                 bg=BG2 if v.get()!=val else BG3))

        tk.Frame(f, bg=BG, height=10).pack()
        self.submit_btn = self.btn(
            f, "✨  Get My Recommendations", self.submit_questions)
        self.submit_btn.pack(pady=8)
        self.submit_btn.config(state="disabled")

    def _check_q_complete(self):
        answered = sum(1 for v in self.q_vars.values() if v.get())
        state = "normal" if answered >= 4 else "disabled"
        self.submit_btn.config(state=state)

    # ── GENERATING SCREEN ────────────────────────

    def _build_generating(self):
        f = self.screens["generating"]
        tk.Frame(f, bg=BG, height=60).pack()
        self.gen_spinner = self.label(f, "⚙️", font=("Segoe UI", 36))
        self.gen_spinner.pack()
        self.gen_msg = self.label(f, "Matching your vibe…", font=self.f_h2)
        self.gen_msg.pack(pady=(10, 4))
        self.label(f, "Personalizing just for you", fg=FG3).pack()

    # ── RESULTS SCREEN ───────────────────────────

    def _build_results(self):
        f = self.screens["results"]

        # Mood summary card
        mood_card = self.card(f)
        mood_card.pack(fill="x", pady=(0, 14), ipady=10)
        mrow = tk.Frame(mood_card, bg=BG2)
        mrow.pack(fill="x", padx=14, pady=8)
        self.res_emoji_lbl = tk.Label(mrow, text="😐", bg=BG2,
                                      font=("Segoe UI", 38))
        self.res_emoji_lbl.pack(side="left", padx=(0, 14))
        minfo = tk.Frame(mrow, bg=BG2)
        minfo.pack(side="left")
        self.res_mood_lbl = tk.Label(minfo, text="Neutral", bg=BG2, fg=FG,
                                     font=("Segoe UI", 18, "bold"))
        self.res_mood_lbl.pack(anchor="w")
        self.res_desc_lbl = tk.Label(minfo, text="Balanced and composed",
                                     bg=BG2, fg=FG2, font=self.f_body)
        self.res_desc_lbl.pack(anchor="w")

        # Recommendations grid (3 columns)
        self.section_title(f, "RECOMMENDATIONS")
        rec_row = tk.Frame(f, bg=BG)
        rec_row.pack(fill="x", pady=(0, 14))
        rec_row.columnconfigure(0, weight=1)
        rec_row.columnconfigure(1, weight=1)
        rec_row.columnconfigure(2, weight=1)

        self.rec_frames = {}
        for col, (key, icon, title) in enumerate([
            ("games",  "🎮", "Games"),
            ("songs",  "🎵", "Songs"),
            ("movies", "🎬", "Movies"),
        ]):
            cf = self.card(rec_row)
            cf.grid(row=0, column=col, padx=5, sticky="nsew")
            tk.Label(cf, text=f"{icon} {title}", bg=BG2, fg=FG3,
                     font=self.f_tag).pack(anchor="w", padx=12, pady=(10, 4))
            self.rec_frames[key] = cf

        # AI Insight
        self.section_title(f, "AI INSIGHT")
        insight_card = self.card(f)
        insight_card.pack(fill="x", pady=(0, 14))
        self.insight_lbl = tk.Label(insight_card, text="", bg=BG2, fg=FG2,
                                    font=self.f_body, wraplength=700,
                                    justify="left")
        self.insight_lbl.pack(padx=14, pady=12)

        # QR Code
        self.section_title(f, "SAVE YOUR RECOMMENDATIONS")
        qr_card = self.card(f)
        qr_card.pack(fill="x", pady=(0, 14))
        qrow = tk.Frame(qr_card, bg=BG2)
        qrow.pack(padx=14, pady=12)
        self.qr_canvas = tk.Label(qrow, bg=BG2)
        self.qr_canvas.pack(side="left", padx=(0, 16))
        qinfo = tk.Frame(qrow, bg=BG2)
        qinfo.pack(side="left")
        tk.Label(qinfo, text="Scan to revisit your mood playlist",
                 bg=BG2, fg=FG, font=self.f_h3).pack(anchor="w")
        self.qr_detail = tk.Label(qinfo, text="", bg=BG2, fg=FG3,
                                  font=self.f_mono, justify="left",
                                  wraplength=360)
        self.qr_detail.pack(anchor="w", pady=(6, 0))

        # Chat
        self.section_title(f, "MOOD CHAT ASSISTANT")
        chat_outer = self.card(f)
        chat_outer.pack(fill="x", pady=(0, 14))

        self.chat_box = tk.Text(
            chat_outer, height=7, bg=BG3, fg=FG2, font=self.f_body,
            relief="flat", padx=12, pady=8, wrap="word",
            state="disabled", insertbackground=FG, bd=0)
        self.chat_box.pack(fill="x", padx=2, pady=(2, 0))

        chat_inp = tk.Frame(chat_outer, bg=BG4)
        chat_inp.pack(fill="x")
        self.chat_entry = tk.Entry(
            chat_inp, bg=BG4, fg=FG, font=self.f_body,
            relief="flat", bd=0, insertbackground=FG)
        self.chat_entry.pack(side="left", fill="x", expand=True,
                             padx=12, pady=10)
        self.chat_entry.bind("<Return>", lambda e: self.send_chat())
        self.btn(chat_inp, "Send ↑", self.send_chat,
                 primary=True, width=10).pack(side="right", padx=8, pady=6)

        # Restart
        self.btn(f, "🔄  Start Over", self.restart,
                 primary=False).pack(pady=(8, 4))

    # ── CAMERA LOGIC ────────────────────────────

    def start_camera(self):
        self.show_screen("camera")
        self.cam_running = True
        self.cam = cv2.VideoCapture(0)
        if not self.cam.isOpened():
            self.cam_status.config(text="Camera unavailable — using manual mode")
            self.root.after(1800, self.skip_to_questions)
            return
        self.cam_status.config(text="Ready — center your face in the frame")
        self.capture_btn.config(state="normal")
        self._update_camera()

    def _update_camera(self):
        if not self.cam_running:
            return
        ret, frame = self.cam.read()
        if ret:
            self.current_frame = frame
            frame_rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
            h, w = frame_rgb.shape[:2]
            target_w, target_h = 480, 360
            scale = min(target_w/w, target_h/h)
            nw, nh = int(w*scale), int(h*scale)
            frame_rgb = cv2.resize(frame_rgb, (nw, nh))
            # Draw face guide
            cx, cy = nw//2, nh//2
            cv2.ellipse(frame_rgb, (cx, cy), (80, 100), 0, 0, 360,
                        (124, 110, 245), 2)
            img = Image.fromarray(frame_rgb)
            # Pad to target size
            padded = Image.new("RGB", (target_w, target_h), (15, 15, 18))
            padded.paste(img, ((target_w-nw)//2, (target_h-nh)//2))
            photo = ImageTk.PhotoImage(padded)
            self.video_label.config(image=photo, width=target_w, height=target_h)
            self.video_label.image = photo
        self.root.after(30, self._update_camera)

    def capture_and_analyze(self):
        if self.current_frame is None:
            return
        frame = self.current_frame.copy()
        self.cam_running = False
        if self.cam:
            self.cam.release()
            self.cam = None

        # Show captured preview
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb).resize((220, 165))
        photo = ImageTk.PhotoImage(img)
        self.captured_lbl.config(image=photo)
        self.captured_lbl.image = photo

        self.show_screen("analyzing")
        threading.Thread(target=self._analyze_thread,
                         args=(frame,), daemon=True).start()

    def _animate_analyzing(self, icons, idx=0):
        if self.screens["analyzing"].winfo_ismapped():
            self.analyze_spinner_lbl.config(text=icons[idx % len(icons)])
            msgs = ["Processing facial cues…", "Mapping micro-expressions…",
                    "Detecting emotional signals…", "Almost done…"]
            self.analyze_msg.config(text=msgs[idx % len(msgs)])
            self.root.after(700, self._animate_analyzing, icons, idx+1)

    def _analyze_thread(self, frame):
        self.root.after(0, self._animate_analyzing,
                        ["⏳", "🔍", "🧠", "✨"])
        mood = "neutral"
        conf = 0
        if DEEPFACE_AVAILABLE:
            try:
                result = DeepFace.analyze(frame, actions=["emotion"],
                                          enforce_detection=False)
                raw = result[0]["dominant_emotion"]
                mood = EMOTION_MAP.get(raw, "neutral")
                conf = int(result[0]["emotion"].get(raw, 50))
            except Exception as e:
                print(f"[DeepFace error] {e}")
                mood = "neutral"
                conf = 0
        self.detected_mood = mood
        self.detected_conf  = conf
        self.root.after(0, self._after_analyze)

    def _after_analyze(self):
        badge = f"🎭  Camera detected: {self.detected_mood}"
        if self.detected_conf:
            badge += f"  ({self.detected_conf}% confidence)"
        self.detected_badge.config(text=badge)
        # Pre-select q_mood to detected mood
        if self.detected_mood in [o[1] for q in QUESTIONS
                                   for o in q["options"] if q["id"] == "q_mood"]:
            self.q_vars["q_mood"].set(self.detected_mood)
        self.show_screen("questions")

    def skip_to_questions(self):
        self.cam_running = False
        if self.cam:
            self.cam.release()
            self.cam = None
        self.show_screen("questions")

    # ── QUESTIONS LOGIC ─────────────────────────

    def submit_questions(self):
        for qid, var in self.q_vars.items():
            self.answers[qid] = var.get()
        self.show_screen("generating")

        gen_msgs = ["Matching your vibe…", "Curating your playlist…",
                    "Selecting perfect games…", "Tailoring insights…"]
        self._animate_gen(gen_msgs, 0)
        threading.Thread(target=self._generate_thread, daemon=True).start()

    def _animate_gen(self, msgs, idx):
        if self.screens["generating"].winfo_ismapped():
            self.gen_msg.config(text=msgs[idx % len(msgs)])
            icons = ["⚙️", "🔧", "✨", "🎯"]
            self.gen_spinner.config(text=icons[idx % len(icons)])
            self.root.after(750, self._animate_gen, msgs, idx+1)

    def _generate_thread(self):
        mood = self.answers.get("q_mood") or self.detected_mood or "neutral"
        self.final_mood = mood
        self.root.after(0, self._build_results_ui, mood)

    # ── RESULTS LOGIC ───────────────────────────

    def _build_results_ui(self, mood):
        md = MOOD_DATA.get(mood, MOOD_DATA["neutral"])
        self.res_emoji_lbl.config(text=md["emoji"])
        self.res_mood_lbl.config(text=mood.capitalize())
        self.res_desc_lbl.config(text=md["desc"])

        # Populate rec columns
        for key, items in [("games", md["games"]), ("songs", md["songs"]),
                            ("movies", md["movies"])]:
            cf = self.rec_frames[key]
            for w in cf.winfo_children()[1:]:  # keep title
                w.destroy()
            for item in items:
                tk.Label(cf, text=f"• {item}", bg=BG2, fg=FG2,
                         font=self.f_body, anchor="w",
                         wraplength=200).pack(
                    anchor="w", padx=12, pady=2)
            tk.Frame(cf, bg=BG2, height=6).pack()

        # Insight
        self.insight_lbl.config(
            text=f"{md['tip']}\n\nEnergy: {self.answers.get('q_energy','—')}  ·  "
                 f"Stress level: {self.answers.get('q_stress','—')}/5  ·  "
                 f"Activity mood: {self.answers.get('q_activity','—')}")

        # QR Code
        self._generate_qr(mood, md)

        # Chat welcome
        welcome = (f"Hi! I noticed you're feeling {mood}. {md['tip'].split('.')[0]}. "
                   f"Want to talk about it?")
        self._append_chat("Assistant", welcome)

        self.show_screen("results")

    def _generate_qr(self, mood, md):
        payload = {
            "mood": mood,
            "games": md["games"][:2],
            "songs": md["songs"][:2],
            "movies": md["movies"][:1],
            "date": datetime.now().strftime("%Y-%m-%d"),
            "energy": self.answers.get("q_energy", ""),
            "stress": self.answers.get("q_stress", ""),
        }
        url = f"moodboost://rec?mood={mood}&date={payload['date']}"

        qr = qrcode.QRCode(version=2, box_size=4, border=3,
                           error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(json.dumps(payload))
        qr.make(fit=True)
        img = qr.make_image(fill_color="#1a1a22", back_color="white")
        img = img.resize((140, 140), Image.NEAREST)
        photo = ImageTk.PhotoImage(img)
        self.qr_canvas.config(image=photo)
        self.qr_canvas.image = photo

        # Save QR to disk
        img.save("mood_qr.png")
        self.qr_detail.config(
            text=f"mood: {mood}  ·  {payload['date']}\n"
                 f"games: {', '.join(md['games'][:2])}\n"
                 f"songs: {', '.join(md['songs'][:2])}\n"
                 f"Saved: mood_qr.png")

    # ── CHAT ────────────────────────────────────

    def _append_chat(self, who, msg):
        self.chat_box.config(state="normal")
        tag = "user" if who == "You" else "bot"
        self.chat_box.tag_config("user", foreground=ACCENT2)
        self.chat_box.tag_config("bot",  foreground=SUCCESS)
        self.chat_box.insert("end", f"{who}: ", tag)
        self.chat_box.insert("end", f"{msg}\n\n")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def send_chat(self):
        msg = self.chat_entry.get().strip()
        if not msg:
            return
        self.chat_entry.delete(0, "end")
        self._append_chat("You", msg)
        threading.Thread(target=self._chat_thread,
                         args=(msg,), daemon=True).start()

    def _chat_thread(self, msg):
        reply = ai_chat_reply(self.final_mood, msg)
        self.root.after(0, self._append_chat, "Assistant", reply)

    # ── RESTART ─────────────────────────────────

    def restart(self):
        self.detected_mood  = "neutral"
        self.detected_conf  = 0
        self.final_mood     = "neutral"
        self.answers        = {}
        self.current_frame  = None
        for var in self.q_vars.values():
            var.set("")
        self.submit_btn.config(state="disabled")
        self.chat_box.config(state="normal")
        self.chat_box.delete("1.0", "end")
        self.chat_box.config(state="disabled")
        self.detected_badge.config(text="🎭  Camera detected: neutral")
        self.show_screen("start")

    def on_close(self):
        self.cam_running = False
        if self.cam:
            self.cam.release()
        self.root.destroy()


# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 52)
    print("  MoodBoost AI")
    print("=" * 52)
    if not DEEPFACE_AVAILABLE:
        print("[!] Install DeepFace for camera mood detection:")
        print("    pip install deepface tf-keras")
    if not ANTHROPIC_AVAILABLE:
        print("[!] Install anthropic for AI chat:")
        print("    pip install anthropic")
    elif not ANTHROPIC_API_KEY:
        print("[!] Set ANTHROPIC_API_KEY env var for AI chat")
    print("-" * 52)
    MoodBoosterApp()
