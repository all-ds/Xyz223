# Importing Libraries
import numpy as np
import math
import cv2

import os, sys
import traceback
import pyttsx3
from keras.models import load_model
from cvzone.HandTrackingModule import HandDetector
from string import ascii_uppercase
import enchant
ddd=enchant.Dict("en-US")
hd = HandDetector(maxHands=1)
import tkinter as tk
from PIL import Image, ImageTk

offset=29


os.environ["THEANO_FLAGS"] = "device=cuda, assert_no_cpu_op=True"


# Application :

class Application:

    def __init__(self):
        self.vs = cv2.VideoCapture(0)
        self.current_image = None
        self.model = load_model(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cnn8grps_rad1_model.h5'), compile=False)
        self.speak_engine=pyttsx3.init()
        self.speak_engine.setProperty("rate",100)
        voices=self.speak_engine.getProperty("voices")
        self.speak_engine.setProperty("voice",voices[0].id)

        self.ct = {}
        self.ct['blank'] = 0
        self.blank_flag = 0
        self.space_flag=False
        self.next_flag=True
        self.prev_char=""
        self.count=-1
        self.ten_prev_char=[]
        for i in range(10):
            self.ten_prev_char.append(" ")


        for i in ascii_uppercase:
            self.ct[i] = 0
        print("Loaded model from disk")


        self.root = tk.Tk()
        self.root.title("SignBridge AI | Sign Language to Text & Speech")
        self.root.protocol('WM_DELETE_WINDOW', self.destructor)
        self.root.geometry("1150x780")
        self.root.minsize(800, 600)
        try:
            self.root.state("zoomed")
        except tk.TclError:
            pass
        bg, card, fg, muted = "#0B1120", "#172235", "#F8FAFC", "#94A3B8"
        self.root.configure(bg=bg)
        def label(parent, text, size=12, color=fg, **kw):
            return tk.Label(parent, text=text, font=("Segoe UI", size), bg=parent.cget("bg"), fg=color, **kw)
        def button(parent, text, command, color="#334155"):
            return tk.Button(parent, text=text, command=command, bg=color, fg=fg, activebackground="#475569", activeforeground=fg, font=("Segoe UI", 11, "bold"), relief="flat", bd=0, padx=12, pady=8, cursor="hand2")
        header = tk.Frame(self.root, bg=bg)
        header.pack(fill="x", padx=24, pady=(12, 6))
        button(header, "Text to Sign", self.open_text_to_sign, "#0369A1").pack(side="right", padx=4)
        label(header, "SignBridge AI", 25, "#38BDF8").pack(anchor="w")
        label(header, "Sign Language to Text & Speech", 12, muted).pack(anchor="w")
        views = tk.Frame(self.root, bg=bg)
        views.pack(fill="both", expand=True, padx=24, pady=6)
        for i in range(2):
            views.columnconfigure(i, weight=1, uniform="views")
        views.rowconfigure(0, weight=1)
        for i, name in enumerate(("LIVE CAMERA", "HAND TRACKING")):
            pane = tk.Frame(views, bg=card)
            pane.grid(row=0, column=i, sticky="nsew", padx=(0,6) if i==0 else (6,0))
            label(pane, name, 11, muted).pack(anchor="w", padx=12, pady=6)
            holder = tk.Frame(pane, bg="#0F172A")
            holder.pack(fill="both", expand=True, padx=10, pady=(0,10))
            holder.pack_propagate(False)
            panel = tk.Label(holder, bg="#0F172A", fg=muted, text="Waiting for camera..." if i==0 else "Show one hand")
            panel.pack(fill="both", expand=True)
            if i==0: self.panel=panel
            else: self.panel2=panel
        output = tk.Frame(self.root, bg=card)
        output.pack(fill="x", padx=24, pady=6)
        label(output, "DETECTED CHARACTER", 10, muted).pack(anchor="w", padx=12)
        self.panel3 = label(output, "Show one hand", 22, "#38BDF8")
        self.panel3.pack(anchor="w", padx=12)
        label(output, "GENERATED TEXT", 10, muted).pack(anchor="w", padx=12)
        self.panel5 = label(output, "", 20, fg, justify="left", wraplength=900)
        self.panel5.pack(fill="x", padx=12, pady=(0,6))
        suggestions = tk.Frame(self.root, bg=bg)
        suggestions.pack(fill="x", padx=24, pady=3)
        label(suggestions, "Suggestions", 11, muted).pack(side="left", padx=(0,10))
        self.b1, self.b2, self.b3, self.b4 = [button(suggestions, "", action) for action in (self.action1,self.action2,self.action3,self.action4)]
        for btn in (self.b1,self.b2,self.b3,self.b4): btn.pack(side="left", fill="x", expand=True, padx=3)
        controls = tk.Frame(self.root, bg=bg)
        controls.pack(fill="x", padx=24, pady=6)
        for text, action, color in (("Next / Enter",self.confirm_character,"#0369A1"),("Space",self.add_space,"#334155"),("Backspace",self.remove_character,"#334155"),("Speak",self.speak_fun,"#047857"),("Copy text",self.copy_text,"#334155"),("Clear",self.clear_fun,"#9F1239")):
            button(controls,text,action,color).pack(side="left",expand=True,fill="x",padx=3)
        label(self.root, "Enter: confirm  |  Spacebar: space  |  Backspace: delete", 10, muted).pack(pady=(0,8))

        self.str = " "
        self.ccc=0
        self.word = " "
        self.current_symbol = None
        self.photo = "Empty"


        self.word1=" "
        self.word2 = " "
        self.word3 = " "
        self.word4 = " "

        self.root.bind("<Return>", self.confirm_character)
        self.root.bind("<space>", self.add_space)
        self.root.bind("<BackSpace>", self.remove_character)
        self.root.after(100, self.video_loop)

    def open_text_to_sign(self):
        from tkinter import filedialog
        from pathlib import Path
        win = tk.Toplevel(self.root)
        win.title("SignBridge AI | Text to Sign")
        win.geometry("720x680")
        win.configure(bg="#0B1120")
        def label(text, size=12):
            return tk.Label(win, text=text, bg="#0B1120", fg="#F8FAFC", font=("Segoe UI", size), wraplength=650)
        label("Text to Sign | Alphabet fingerspelling", 20).pack(pady=12)
        entry = tk.Entry(win, font=("Segoe UI", 18))
        entry.pack(fill="x", padx=24, pady=8)
        entry.insert(0, "HELLO")
        status = label("Type English letters and press Convert.")
        status.pack(pady=5)
        picture = label("Sign preview", 16)
        picture.pack(fill="both", expand=True, padx=20)
        letter = label("", 24)
        letter.pack()
        state = {"images": {}, "letters": "", "index": 0, "job": None}
        def scan(folder):
            images = {}
            for ch in ascii_uppercase:
                candidates = [folder / ch, folder / ch.lower()]
                for sub in candidates:
                    if sub.is_dir():
                        for f in sorted(sub.rglob("*")):
                            if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp"):
                                try:
                                    with Image.open(f) as im: im.verify()
                                    images[ch] = f
                                    break
                                except Exception: pass
                        if ch in images: break
                if ch not in images:
                    for f in sorted(folder.glob(ch + ".*")):
                        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp"):
                            images[ch] = f; break
            state["images"] = images
            status.config(text=f"Reference images found: {len(images)}/26. Choose another folder if needed.")
        def choose():
            folder = filedialog.askdirectory(parent=win)
            if folder: scan(Path(folder))
        def stop():
            if state["job"] is not None:
                win.after_cancel(state["job"]); state["job"] = None
        def display():
            state["job"] = None
            i = state["index"]
            if i >= len(state["letters"]):
                status.config(text="Finished. Press Convert to replay."); return
            ch = state["letters"][i]
            letter.config(text=f"{ch if ch != ' ' else 'SPACE'}   ({i+1}/{len(state['letters'])})")
            picture.config(image="", text="Word break" if ch == " " else "No reference image for " + ch)
            picture.imgtk = None
            if ch in state["images"]:
                try:
                    with Image.open(state["images"][ch]) as im:
                        im = im.convert("RGB"); im.thumbnail((420, 350), Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(im)
                    picture.imgtk = photo; picture.config(image=photo, text="")
                except Exception as exc: picture.config(text=str(exc))
            state["index"] += 1
            state["job"] = win.after(1400, display)
        def convert(event=None):
            stop()
            raw = entry.get().upper()
            if any(c not in ascii_uppercase + " " for c in raw):
                status.config(text="Use English letters A-Z and spaces only."); return "break"
            state["letters"] = raw.strip(); state["index"] = 0
            if not state["letters"]:
                status.config(text="Enter a word or sentence."); return "break"
            status.config(text="Playing reference signs..."); display(); return "break"
        controls = tk.Frame(win, bg="#0B1120"); controls.pack(pady=12)
        for text, cmd in (("Convert / Replay", convert), ("Stop", stop), ("Choose sign images", choose)):
            tk.Button(controls, text=text, command=cmd, bg="#0369A1", fg="white", font=("Segoe UI", 11), padx=12, pady=8).pack(side="left", padx=4)
        entry.bind("<Return>", convert)
        win.protocol("WM_DELETE_WINDOW", lambda: (stop(), win.destroy()))
        scan(Path(__file__).resolve().parent / "AtoZ_3.1")
        entry.focus_set()

    def add_space(self, event=None):
        self.str += " "
        self.panel5.config(text=self.str)
        return "break"

    def remove_character(self, event=None):
        self.str = self.str[:-1]
        self.panel5.config(text=self.str)
        return "break"

    def copy_text(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.str.strip())

    def show_image(self, panel, image):
        image = image.copy()
        image.thumbnail((max(1,panel.winfo_width()-4), max(1,panel.winfo_height()-4)), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(image=image)
        panel.imgtk = photo
        panel.config(image=photo, text="")

    def confirm_character(self, event=None):
        ch = self.current_symbol
        if isinstance(ch, str) and len(ch) == 1 and ch in ascii_uppercase:
            self.str += ch
        elif ch == "Backspace":
            self.str = self.str[:-1]
        elif ch == " ":
            self.str += " "
        self.panel5.config(text=self.str, font=("Segoe UI", 20), wraplength=max(300,self.root.winfo_width()-80))
        return "break"

    def video_loop(self):
        self.current_symbol = None
        try:
            ok, frame = self.vs.read()
            if not ok or frame is None or frame.size == 0:
                self.panel3.config(text="Camera unavailable")
                return
            frame = cv2.flip(frame, 1)
            self.current_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            self.show_image(self.panel, self.current_image)
            result = hd.findHands(frame, draw=False, flipType=True)
            hands = result[0] if isinstance(result, tuple) else result
            if not hands:
                self.panel2.config(image="", text="Show one hand")
                self.panel3.config(text="Show one hand", font=("Segoe UI", 16))
                return
            hand = hands[0]
            x, y, w, h = hand['bbox']
            # Use landmarks already detected in the full frame; no second detection.
            # Keep the original crop-relative coordinates and model drawing scale.
            self.pts = [[int(p[0]-x+offset), int(p[1]-y+offset)] for p in hand['lmList']]
            white = np.full((400, 400, 3), 255, dtype=np.uint8)
            ox = (400-w)//2 - 15
            oy = (400-h)//2 - 15
            points = [(p[0]+ox, p[1]+oy) for p in self.pts]
            edges = [(i,i+1) for start in (0,5,9,13,17) for i in range(start, start+ (4 if start==0 else 3))]
            edges += [(5,9),(9,13),(13,17),(0,5),(0,17)]
            for i,j in edges:
                cv2.line(white, points[i], points[j], (0,255,0), 3)
            for point in points:
                cv2.circle(white, point, 2, (0,0,255), 1)
            self.current_image2 = Image.fromarray(cv2.cvtColor(white, cv2.COLOR_BGR2RGB))
            self.show_image(self.panel2, self.current_image2)
            self.predict(white)
            self.panel3.config(text=str(self.current_symbol), font=("Segoe UI", 22))
            self.panel5.config(text=self.str, font=("Segoe UI", 20), wraplength=max(300,self.root.winfo_width()-80))
            for button, word, action in zip((self.b1,self.b2,self.b3,self.b4), (self.word1,self.word2,self.word3,self.word4), (self.action1,self.action2,self.action3,self.action4)):
                button.config(text=word, font=("Segoe UI",11), command=action)
        except Exception:
            traceback.print_exc()
            self.panel3.config(text="Error: see terminal", font=("Segoe UI",11))
        finally:
            self.root.after(30, self.video_loop)

    def distance(self,x,y):
        return math.sqrt(((x[0] - y[0]) ** 2) + ((x[1] - y[1]) ** 2))

    def action1(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        last_idx = len(self.str)
        self.str = self.str[:idx_word]
        self.str = self.str + self.word1.upper()


    def action2(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        last_idx = len(self.str)
        self.str=self.str[:idx_word]
        self.str=self.str+self.word2.upper()
        #self.str[idx_word:last_idx] = self.word2


    def action3(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        last_idx = len(self.str)
        self.str = self.str[:idx_word]
        self.str = self.str + self.word3.upper()



    def action4(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        last_idx = len(self.str)
        self.str = self.str[:idx_word]
        self.str = self.str + self.word4.upper()


    def speak_fun(self):
        self.speak_engine.say(self.str)
        self.speak_engine.runAndWait()


    def clear_fun(self):
        self.str=" "
        self.panel5.config(text=self.str)
        for btn in (self.b1,self.b2,self.b3,self.b4): btn.config(text="")
        self.word1 = " "
        self.word2 = " "
        self.word3 = " "
        self.word4 = " "

    def predict(self, test_image):
        white=test_image
        white = white.reshape(1, 400, 400, 3)
        prob = np.array(self.model.predict(white, verbose=0)[0], dtype='float32')
        ch1 = np.argmax(prob, axis=0)
        prob[ch1] = 0
        ch2 = np.argmax(prob, axis=0)
        prob[ch2] = 0
        ch3 = np.argmax(prob, axis=0)
        prob[ch3] = 0

        pl = [ch1, ch2]

        # condition for [Aemnst]
        l = [[5, 2], [5, 3], [3, 5], [3, 6], [3, 0], [3, 2], [6, 4], [6, 1], [6, 2], [6, 6], [6, 7], [6, 0], [6, 5],
             [4, 1], [1, 0], [1, 1], [6, 3], [1, 6], [5, 6], [5, 1], [4, 5], [1, 4], [1, 5], [2, 0], [2, 6], [4, 6],
             [1, 0], [5, 7], [1, 6], [6, 1], [7, 6], [2, 5], [7, 1], [5, 4], [7, 0], [7, 5], [7, 2]]
        if pl in l:
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][
                1]):
                ch1 = 0

        # condition for [o][s]
        l = [[2, 2], [2, 1]]
        if pl in l:
            if (self.pts[5][0] < self.pts[4][0]):
                ch1 = 0
                print("++++++++++++++++++")
                # print("00000")

        # condition for [c0][aemnst]
        l = [[0, 0], [0, 6], [0, 2], [0, 5], [0, 1], [0, 7], [5, 2], [7, 6], [7, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[0][0] > self.pts[8][0] and self.pts[0][0] > self.pts[4][0] and self.pts[0][0] > self.pts[12][0] and self.pts[0][0] > self.pts[16][
                0] and self.pts[0][0] > self.pts[20][0]) and self.pts[5][0] > self.pts[4][0]:
                ch1 = 2

        # condition for [c0][aemnst]
        l = [[6, 0], [6, 6], [6, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[8], self.pts[16]) < 52:
                ch1 = 2


        # condition for [gh][bdfikruvw]
        l = [[1, 4], [1, 5], [1, 6], [1, 3], [1, 0]]
        pl = [ch1, ch2]

        if pl in l:
            if self.pts[6][1] > self.pts[8][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1] and self.pts[0][0] < self.pts[8][
                0] and self.pts[0][0] < self.pts[12][0] and self.pts[0][0] < self.pts[16][0] and self.pts[0][0] < self.pts[20][0]:
                ch1 = 3



        # con for [gh][l]
        l = [[4, 6], [4, 1], [4, 5], [4, 3], [4, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[4][0] > self.pts[0][0]:
                ch1 = 3

        # con for [gh][pqz]
        l = [[5, 3], [5, 0], [5, 7], [5, 4], [5, 2], [5, 1], [5, 5]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[2][1] + 15 < self.pts[16][1]:
                ch1 = 3

        # con for [l][x]
        l = [[6, 4], [6, 1], [6, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[4], self.pts[11]) > 55:
                ch1 = 4

        # con for [l][d]
        l = [[1, 4], [1, 6], [1, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.distance(self.pts[4], self.pts[11]) > 50) and (
                    self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] <
                    self.pts[20][1]):
                ch1 = 4

        # con for [l][gh]
        l = [[3, 6], [3, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[4][0] < self.pts[0][0]):
                ch1 = 4

        # con for [l][c0]
        l = [[2, 2], [2, 5], [2, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[1][0] < self.pts[12][0]):
                ch1 = 4

        # con for [l][c0]
        l = [[2, 2], [2, 5], [2, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[1][0] < self.pts[12][0]):
                ch1 = 4

        # con for [gh][z]
        l = [[3, 6], [3, 5], [3, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][
                1]) and self.pts[4][1] > self.pts[10][1]:
                ch1 = 5

        # con for [gh][pq]
        l = [[3, 2], [3, 1], [3, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[4][1] + 17 > self.pts[8][1] and self.pts[4][1] + 17 > self.pts[12][1] and self.pts[4][1] + 17 > self.pts[16][1] and self.pts[4][
                1] + 17 > self.pts[20][1]:
                ch1 = 5

        # con for [l][pqz]
        l = [[4, 4], [4, 5], [4, 2], [7, 5], [7, 6], [7, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[4][0] > self.pts[0][0]:
                ch1 = 5

        # con for [pqz][aemnst]
        l = [[0, 2], [0, 6], [0, 1], [0, 5], [0, 0], [0, 7], [0, 4], [0, 3], [2, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[0][0] < self.pts[8][0] and self.pts[0][0] < self.pts[12][0] and self.pts[0][0] < self.pts[16][0] and self.pts[0][0] < self.pts[20][0]:
                ch1 = 5

        # con for [pqz][yj]
        l = [[5, 7], [5, 2], [5, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[3][0] < self.pts[0][0]:
                ch1 = 7

        # con for [l][yj]
        l = [[4, 6], [4, 2], [4, 4], [4, 1], [4, 5], [4, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[6][1] < self.pts[8][1]:
                ch1 = 7

        # con for [x][yj]
        l = [[6, 7], [0, 7], [0, 1], [0, 0], [6, 4], [6, 6], [6, 5], [6, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[18][1] > self.pts[20][1]:
                ch1 = 7

        # condition for [x][aemnst]
        l = [[0, 4], [0, 2], [0, 3], [0, 1], [0, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[5][0] > self.pts[16][0]:
                ch1 = 6


        # condition for [yj][x]
        print("2222  ch1=+++++++++++++++++", ch1, ",", ch2)
        l = [[7, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[18][1] < self.pts[20][1] and self.pts[8][1] < self.pts[10][1]:
                ch1 = 6

        # condition for [c0][x]
        l = [[2, 1], [2, 2], [2, 6], [2, 7], [2, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[8], self.pts[16]) > 50:
                ch1 = 6

        # con for [l][x]

        l = [[4, 6], [4, 2], [4, 1], [4, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[4], self.pts[11]) < 60:
                ch1 = 6

        # con for [x][d]
        l = [[1, 4], [1, 6], [1, 0], [1, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[5][0] - self.pts[4][0] - 15 > 0:
                ch1 = 6

        # con for [b][pqz]
        l = [[5, 0], [5, 1], [5, 4], [5, 5], [5, 6], [6, 1], [7, 6], [0, 2], [7, 1], [7, 4], [6, 6], [7, 2], [5, 0],
             [6, 3], [6, 4], [7, 5], [7, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][
                1]):
                ch1 = 1

        # con for [f][pqz]
        l = [[6, 1], [6, 0], [0, 3], [6, 4], [2, 2], [0, 6], [6, 2], [7, 6], [4, 6], [4, 1], [4, 2], [0, 2], [7, 1],
             [7, 4], [6, 6], [7, 2], [7, 5], [7, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and
                    self.pts[18][1] > self.pts[20][1]):
                ch1 = 1

        l = [[6, 1], [6, 0], [4, 2], [4, 1], [4, 6], [4, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and
                    self.pts[18][1] > self.pts[20][1]):
                ch1 = 1

        # con for [d][pqz]
        fg = 19
        # print("_________________ch1=",ch1," ch2=",ch2)
        l = [[5, 0], [3, 4], [3, 0], [3, 1], [3, 5], [5, 5], [5, 4], [5, 1], [7, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and
                 self.pts[18][1] < self.pts[20][1]) and (self.pts[2][0] < self.pts[0][0]) and self.pts[4][1] > self.pts[14][1]):
                ch1 = 1

        l = [[4, 1], [4, 2], [4, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.distance(self.pts[4], self.pts[11]) < 50) and (
                    self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] <
                    self.pts[20][1]):
                ch1 = 1

        l = [[3, 4], [3, 0], [3, 1], [3, 5], [3, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and
                 self.pts[18][1] < self.pts[20][1]) and (self.pts[2][0] < self.pts[0][0]) and self.pts[14][1] < self.pts[4][1]):
                ch1 = 1

        l = [[6, 6], [6, 4], [6, 1], [6, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[5][0] - self.pts[4][0] - 15 < 0:
                ch1 = 1

        # con for [i][pqz]
        l = [[5, 4], [5, 5], [5, 1], [0, 3], [0, 7], [5, 0], [0, 2], [6, 2], [7, 5], [7, 1], [7, 6], [7, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and
                 self.pts[18][1] > self.pts[20][1])):
                ch1 = 1

        # con for [yj][bfdi]
        l = [[1, 5], [1, 7], [1, 1], [1, 6], [1, 3], [1, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[4][0] < self.pts[5][0] + 15) and (
            (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and
             self.pts[18][1] > self.pts[20][1])):
                ch1 = 7

        # con for [uvr]
        l = [[5, 5], [5, 0], [5, 4], [5, 1], [4, 6], [4, 1], [7, 6], [3, 0], [3, 5]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and
                 self.pts[18][1] < self.pts[20][1])) and self.pts[4][1] > self.pts[14][1]:
                ch1 = 1

        # con for [w]
        fg = 13
        l = [[3, 5], [3, 0], [3, 6], [5, 1], [4, 1], [2, 0], [5, 0], [5, 5]]
        pl = [ch1, ch2]
        if pl in l:
            if not (self.pts[0][0] + fg < self.pts[8][0] and self.pts[0][0] + fg < self.pts[12][0] and self.pts[0][0] + fg < self.pts[16][0] and
                    self.pts[0][0] + fg < self.pts[20][0]) and not (
                    self.pts[0][0] > self.pts[8][0] and self.pts[0][0] > self.pts[12][0] and self.pts[0][0] > self.pts[16][0] and self.pts[0][0] > self.pts[20][
                0]) and self.distance(self.pts[4], self.pts[11]) < 50:
                ch1 = 1

        # con for [w]

        l = [[5, 0], [5, 5], [0, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1]:
                ch1 = 1

        # -------------------------condn for 8 groups  ends

        # -------------------------condn for subgroups  starts
        #
        if ch1 == 0:
            ch1 = 'S'
            if self.pts[4][0] < self.pts[6][0] and self.pts[4][0] < self.pts[10][0] and self.pts[4][0] < self.pts[14][0] and self.pts[4][0] < self.pts[18][0]:
                ch1 = 'A'
            if self.pts[4][0] > self.pts[6][0] and self.pts[4][0] < self.pts[10][0] and self.pts[4][0] < self.pts[14][0] and self.pts[4][0] < self.pts[18][
                0] and self.pts[4][1] < self.pts[14][1] and self.pts[4][1] < self.pts[18][1]:
                ch1 = 'T'
            if self.pts[4][1] > self.pts[8][1] and self.pts[4][1] > self.pts[12][1] and self.pts[4][1] > self.pts[16][1] and self.pts[4][1] > self.pts[20][1]:
                ch1 = 'E'
            if self.pts[4][0] > self.pts[6][0] and self.pts[4][0] > self.pts[10][0] and self.pts[4][0] > self.pts[14][0] and self.pts[4][1] < self.pts[18][1]:
                ch1 = 'M'
            if self.pts[4][0] > self.pts[6][0] and self.pts[4][0] > self.pts[10][0] and self.pts[4][1] < self.pts[18][1] and self.pts[4][1] < self.pts[14][1]:
                ch1 = 'N'

        if ch1 == 2:
            if self.distance(self.pts[12], self.pts[4]) > 42:
                ch1 = 'C'
            else:
                ch1 = 'O'

        if ch1 == 3:
            if (self.distance(self.pts[8], self.pts[12])) > 72:
                ch1 = 'G'
            else:
                ch1 = 'H'

        if ch1 == 7:
            if self.distance(self.pts[8], self.pts[4]) > 42:
                ch1 = 'Y'
            else:
                ch1 = 'J'

        if ch1 == 4:
            ch1 = 'L'

        if ch1 == 6:
            ch1 = 'X'

        if ch1 == 5:
            if self.pts[4][0] > self.pts[12][0] and self.pts[4][0] > self.pts[16][0] and self.pts[4][0] > self.pts[20][0]:
                if self.pts[8][1] < self.pts[5][1]:
                    ch1 = 'Z'
                else:
                    ch1 = 'Q'
            else:
                ch1 = 'P'

        if ch1 == 1:
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][
                1]):
                ch1 = 'B'
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][
                1]):
                ch1 = 'D'
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][
                1]):
                ch1 = 'F'
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] > self.pts[20][
                1]):
                ch1 = 'I'
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] < self.pts[20][
                1]):
                ch1 = 'W'
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][
                1]) and self.pts[4][1] < self.pts[9][1]:
                ch1 = 'K'
            if ((self.distance(self.pts[8], self.pts[12]) - self.distance(self.pts[6], self.pts[10])) < 8) and (
                    self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] <
                    self.pts[20][1]):
                ch1 = 'U'
            if ((self.distance(self.pts[8], self.pts[12]) - self.distance(self.pts[6], self.pts[10])) >= 8) and (
                    self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] <
                    self.pts[20][1]) and (self.pts[4][1] > self.pts[9][1]):
                ch1 = 'V'

            if (self.pts[8][0] > self.pts[12][0]) and (
                    self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] <
                    self.pts[20][1]):
                ch1 = 'R'

        if ch1 == 1 or ch1 =='E' or ch1 =='S' or ch1 =='X' or ch1 =='Y' or ch1 =='B':
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1=" "



        print(self.pts[4][0] < self.pts[5][0])
        if ch1 in ('next', 'B', 'C', 'H', 'F', 'X'):
            if (self.pts[0][0] > self.pts[8][0] and self.pts[0][0] > self.pts[12][0] and self.pts[0][0] > self.pts[16][0] and self.pts[0][0] > self.pts[20][0]) and (self.pts[4][1] < self.pts[8][1] and self.pts[4][1] < self.pts[12][1] and self.pts[4][1] < self.pts[16][1] and self.pts[4][1] < self.pts[20][1]) and (self.pts[4][1] < self.pts[6][1] and self.pts[4][1] < self.pts[10][1] and self.pts[4][1] < self.pts[14][1] and self.pts[4][1] < self.pts[18][1]):
                ch1 = 'Backspace'


        self.prev_char=ch1
        self.current_symbol=ch1
        self.count += 1
        self.ten_prev_char[self.count%10]=ch1


        if len(self.str.strip())!=0:
            st=self.str.rfind(" ")
            ed=len(self.str)
            word=self.str[st+1:ed]
            self.word=word
            if len(word.strip())!=0:
                ddd.check(word)
                lenn = len(ddd.suggest(word))
                if lenn >= 4:
                    self.word4 = ddd.suggest(word)[3]

                if lenn >= 3:
                    self.word3 = ddd.suggest(word)[2]

                if lenn >= 2:
                    self.word2 = ddd.suggest(word)[1]

                if lenn >= 1:
                    self.word1 = ddd.suggest(word)[0]
            else:
                self.word1 = " "
                self.word2 = " "
                self.word3 = " "
                self.word4 = " "


    def destructor(self):
        print(self.ten_prev_char)
        self.root.destroy()
        self.vs.release()
        cv2.destroyAllWindows()


print("Starting Application...")

(Application()).root.mainloop()
