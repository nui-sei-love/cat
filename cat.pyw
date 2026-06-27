import os
import secrets
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import requests
from PIL import Image, ImageTk
import io
import subprocess
import sys

# ==========================================
# 保存先フォルダをここで指定してください
# ==========================================
SAVE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "cat")

CAT_API_URL = "https://api.thecatapi.com/v1/images/search"


class CatTimerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("猫タイマー")

        self.root.attributes("-topmost", True)

        self.base_width = 150
        self.base_height = 150

        self.timer_id = None

        # ★追加：連続保存防止用
        self.last_save_time = None

        self.create_widgets()

        self.root.bind("<Configure>", self.on_window_resize)

        self.shrink_window()

        self.set_window_position_top_right()

        self.current_image_bytes = None
        self.current_extension = ".jpg"
        self.is_showing_image = False

        self.check_time_loop()

    def create_widgets(self):
        self.button_frame = tk.Frame(self.root)
        self.button_frame.pack(fill=tk.BOTH, expand=True, side=tk.TOP)

        self.top_button_frame = tk.Frame(self.button_frame)
        self.top_button_frame.pack()

        self.btn_show = tk.Button(
            self.top_button_frame,
            text="🐾🐾🐾",
            command=self.trigger_manual,
            font=("MS Gothic", 11),
            width=9
        )
        self.btn_show.pack(side=tk.LEFT, padx=2, pady=5)

        self.btn_folder = tk.Button(
            self.top_button_frame,
            text="📁",
            command=self.open_save_folder,
            font=("MS Gothic", 10),
            width=2
        )
        self.btn_folder.pack(side=tk.LEFT, padx=2, pady=5)

        self.image_label = tk.Label(self.root, bg="gray")
        self.image_label.bind("<Button-3>", self.save_image)

    def open_save_folder(self):
        try:
            if not os.path.exists(SAVE_DIR):
                os.makedirs(SAVE_DIR)

            if sys.platform.startswith("win"):
                os.startfile(SAVE_DIR)
            elif sys.platform == "darwin":
                subprocess.run(["open", SAVE_DIR])
            else:
                subprocess.run(["xdg-open", SAVE_DIR])

        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}")

    def set_window_position_top_right(self):
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        x_position = screen_width - 150 - 40
        y_position = 30
        self.root.geometry(f"+{x_position}+{y_position}")

    def shrink_window(self):
        current_geo = self.root.geometry()
        pos_x, pos_y = 0, 0

        if "+" in current_geo:
            _, pos_x, pos_y = current_geo.split("+")

        self.is_showing_image = False
        self.image_label.pack_forget()
        self.button_frame.pack(fill=tk.BOTH, expand=True, side=tk.TOP)

        self.root.geometry("")

        if pos_x and pos_y:
            self.root.geometry(f"+{pos_x}+{pos_y}")

        self.root.resizable(False, False)
        self.timer_id = None

    def expand_window(self):
        current_geo = self.root.geometry()
        pos_x, pos_y = 0, 0

        if "+" in current_geo:
            parts = current_geo.split("+")
            pos_x, pos_y = parts[-2], parts[-1]

        self.is_showing_image = True

        self.button_frame.pack(fill=tk.X, expand=False, side=tk.TOP)
        self.image_label.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        if pos_x and pos_y:
            self.root.geometry(
                f"{self.base_width}x{self.base_height}+{pos_x}+{pos_y}"
            )
        else:
            self.root.geometry(
                f"{self.base_width}x{self.base_height}"
            )

        self.root.resizable(True, True)

    def fetch_cat_image(self):
        try:
            r = requests.get(CAT_API_URL, timeout=5)

            if r.status_code == 200:
                data = r.json()

                if not data:
                    return False

                url = data[0].get("url")
                if not url:
                    return False

                _, ext = os.path.splitext(url.lower())
                self.current_extension = ext if ext in [".jpg", ".jpeg", ".png", ".gif"] else ".jpg"

                img_r = requests.get(url, timeout=5)

                if img_r.status_code == 200:
                    self.current_image_bytes = img_r.content
                    return True

        except Exception as e:
            print(f"画像取得エラー: {e}")

        return False

    def load_image_safe(self, retry=2):
        for _ in range(retry + 1):
            try:
                return Image.open(io.BytesIO(self.current_image_bytes))
            except Exception:
                if not self.fetch_cat_image():
                    break
        return None

    def show_image(self):
        if not self.current_image_bytes:
            return

        img = self.load_image_safe()
        if img is None:
            return

        w = self.root.winfo_width()
        h = self.root.winfo_height()

        if w < 50 or h < 50:
            w, h = self.base_width, self.base_height

        h_offset = self.button_frame.winfo_reqheight()

        aw = max(w - 4, 10)
        ah = max(h - h_offset - 4, 10)

        iw, ih = img.size

        ratio = aw / float(iw)
        nw = aw
        nh = int(ih * ratio)

        if nh > ah:
            ratio = ah / float(ih)
            nh = ah
            nw = int(iw * ratio)

        img = img.resize((nw, nh), Image.Resampling.LANCZOS)

        self.tk_image = ImageTk.PhotoImage(img)
        self.image_label.config(image=self.tk_image)

        if not self.is_showing_image:
            self.expand_window()

    def on_window_resize(self, event):
        if self.is_showing_image and event.widget == self.root:
            rid = getattr(self, "_resize_after_id", None)
            if rid:
                self.root.after_cancel(rid)

            self._resize_after_id = self.root.after(100, self.show_image)

    def trigger_image_cycle(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

        if self.fetch_cat_image():
            self.show_image()
            self.timer_id = self.root.after(60000, self.shrink_window)

    def trigger_manual(self):
        self.trigger_image_cycle()

    # =========================
    # 保存（GIFのみ静止画変換）
    # =========================
    def save_image(self, event):
        if not self.current_image_bytes:
            return

        try:
            now = datetime.now()

            if self.last_save_time is not None:
                delta = (now - self.last_save_time).total_seconds()
                if delta < 3:
                    return

            if not os.path.exists(SAVE_DIR):
                os.makedirs(SAVE_DIR)

            now_str = now.strftime("%Y%m%d_%H%M%S")
            rnd = secrets.token_hex(3)

            # GIFだけPNGに変換、それ以外はそのまま
            if self.current_extension == ".gif":
                img = Image.open(io.BytesIO(self.current_image_bytes))
                img = img.convert("RGBA")
                path = os.path.join(SAVE_DIR, f"{now_str}_{rnd}.png")
                img.save(path, "PNG")
            else:
                path = os.path.join(SAVE_DIR, f"{now_str}_{rnd}{self.current_extension}")
                with open(path, "wb") as f:
                    f.write(self.current_image_bytes)

            self.last_save_time = now

            title = self.root.title()
            self.root.title("保存しました！")
            self.root.after(1500, lambda: self.root.title(title))

        except Exception as e:
            messagebox.showerror("エラー", str(e))

    def check_time_loop(self):
        now = datetime.now()

        if now.minute % 10 == 0 and now.second == 0:
            if not self.is_showing_image:
                self.trigger_image_cycle()
                self.root.after(2000, self.check_time_loop)
                return

        self.root.after(1000, self.check_time_loop)


if __name__ == "__main__":
    root = tk.Tk()
    app = CatTimerApp(root)
    root.mainloop()