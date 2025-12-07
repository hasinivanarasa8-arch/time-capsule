"""
time_capsule_gui.py
Personal Digital Time Capsule — intermediate version

Features:
- Tkinter GUI with light/dark theme
- Emoji-enhanced UI
- Add message + unlock date
- Attach files (images, audio or any file) -> copied into attachments/<capsule_id>/
- Optional audio recording (if sounddevice installed)
- Hover effects & subtle same-color shadow effect on buttons
- View capsules; only open if unlock date <= today
- Export selected capsule or all capsules as ZIP
- Generate PDF of selected capsule, or monthly/yearly PDF report (uses fpdf2)
- Data stored in capsules.json

Third-party libs (recommended):
- pillow (PIL)       -> pip install pillow
- fpdf2             -> pip install fpdf2
- (optional) sounddevice + scipy -> pip install sounddevice scipy
"""

import os
import json
import shutil
import zipfile
import subprocess
import platform
from datetime import datetime, date
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog
import tkinter as tk
from tkinter import ttk

# Optional imports
try:
    from PIL import Image, ImageTk
    PIL_OK = True
except Exception:
    PIL_OK = False

try:
    from fpdf import FPDF
    FPDF_OK = True
except Exception:
    FPDF_OK = False

# Optional: recording
try:
    import sounddevice as sd
    from scipy.io.wavfile import write as wav_write
    SD_OK = True
except Exception:
    SD_OK = False

# -----------------------------
# Data paths
# -----------------------------
DATA_FILE = "capsules.json"
ATTACH_ROOT = "attachments"  # attachments/<capsule_id>/*

os.makedirs(ATTACH_ROOT, exist_ok=True)
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump([], f, indent=4, ensure_ascii=False)


# -----------------------------
# Utility functions
# -----------------------------
def load_capsules():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_capsules(caps):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(caps, f, indent=4, ensure_ascii=False)


def next_id(caps):
    if not caps:
        return 1
    return max(c["id"] for c in caps) + 1


def open_file_crossplatform(path):
    try:
        if platform.system() == 'Windows':
            os.startfile(path)
        elif platform.system() == 'Darwin':  # macOS
            subprocess.call(['open', path])
        else:  # linux
            subprocess.call(['xdg-open', path])
    except Exception as e:
        messagebox.showerror("Open file", f"Failed to open file: {e}")


# -----------------------------
# Styling / hover helpers
# -----------------------------
def stylize_button(btn, base_color="#00bcd4", hover_color=None, shadow_offset=3):
    """
    btn: tk.Button
    base_color: button normal background
    hover_color: color on hover (if None, lighten base_color)
    Adds enter/leave bindings to change bg and show a simple same-color shadow
    """
    if hover_color is None:
        # simple lighten by mixing with white
        def lighten(hexc, factor=0.18):
            hexc = hexc_to_rgb(hexc)
            return rgb_to_hex(tuple(int(c + (255 - c) * factor) for c in hexc))
        hover_color = lighten(base_color)

    # place a shadow frame behind the button by creating a Label sibling (simple approach)
    parent = btn.master
    # create shadow widget
    shadow = tk.Label(parent, bg=base_color, bd=0)
    # position shadow - we'll manage via pack/grid/place similar to button
    # We will attach attributes for packing after button is packed by user
    btn._shadow_widget = shadow
    btn._shadow_offset = shadow_offset
    btn._base_bg = base_color
    btn._hover_bg = hover_color

    def on_enter(e):
        btn.configure(bg=btn._hover_bg, activebackground=btn._hover_bg)
        # try to place shadow slightly offset under button
        try_place_shadow(btn)

    def on_leave(e):
        btn.configure(bg=btn._base_bg, activebackground=btn._base_bg)
        remove_shadow(btn)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.configure(bg=base_color, fg="white", activeforeground="white", relief="flat", bd=0, padx=10, pady=8)


def hexc_to_rgb(hexc):
    hexc = hexc.lstrip("#")
    return tuple(int(hexc[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{int(v):02x}" for v in rgb)


def try_place_shadow(btn):
    # place shadow behind using place geometry relative to button
    try:
        shadow = btn._shadow_widget
        off = btn._shadow_offset
        # get absolute position
        x = btn.winfo_x()
        y = btn.winfo_y()
        # use place to position shadow slightly offset
        shadow.place(in_=btn.master, x=x + off, y=y + off, width=btn.winfo_width(), height=btn.winfo_height())
    except Exception:
        pass


def remove_shadow(btn):
    try:
        btn._shadow_widget.place_forget()
    except Exception:
        pass


# -----------------------------
# Main App
# -----------------------------
class TimeCapsuleApp:
    def __init__(self, root):
        self.root = root
        root.title("🕰️ Personal Digital Time Capsule")
        root.geometry("820x640")
        self.theme = "light"
        self.base_bg = "#ffffff"
        self._setup_ui()

    def _setup_ui(self):
        # top frame header
        self.header = tk.Frame(self.root, height=80, bg="#0aa3b2")
        self.header.pack(fill="x")
        tk.Label(self.header, text="🕰️ Personal Digital Time Capsule", bg="#0aa3b2",
                 fg="white", font=("Segoe UI", 20, "bold")).pack(pady=18)

        main = tk.Frame(self.root, bg=self.base_bg)
        main.pack(fill="both", expand=True, padx=12, pady=12)

        # left: create capsule
        left = tk.Frame(main, bg=self.base_bg)
        left.pack(side="left", fill="y", padx=(0, 12), pady=6)

        tk.Label(left, text="Title ✨", bg=self.base_bg, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.title_entry = tk.Entry(left, width=36, font=("Segoe UI", 11))
        self.title_entry.pack(pady=6)

        tk.Label(left, text="Message 💬", bg=self.base_bg, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.msg_text = tk.Text(left, width=40, height=10, font=("Segoe UI", 11))
        self.msg_text.pack(pady=6)

        tk.Label(left, text="Open Date 📅 (YYYY-MM-DD)", bg=self.base_bg, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.date_entry = tk.Entry(left, width=20, font=("Segoe UI", 11))
        self.date_entry.pack(pady=6)

        # attachments area
        att_frame = tk.Frame(left, bg=self.base_bg)
        att_frame.pack(fill="x", pady=6)
        tk.Label(att_frame, text="Attachments 📎", bg=self.base_bg).pack(anchor="w")
        attach_row = tk.Frame(att_frame, bg=self.base_bg)
        attach_row.pack(fill="x", pady=4)

        self.attach_list = []  # temp holder of selected files for this new capsule
        self.attach_label = tk.Label(attach_row, text="No attachments", bg=self.base_bg, fg="gray")
        self.attach_label.pack(side="left")

        b_add = tk.Button(attach_row, text="Add Files", command=self.add_attachment)
        b_add.pack(side="right", padx=4)
        stylize_button(b_add, base_color="#0aa3b2")

        # voice note (upload or record)
        voice_row = tk.Frame(left, bg=self.base_bg)
        voice_row.pack(fill="x", pady=6)
        tk.Label(voice_row, text="Voice Note 🎤", bg=self.base_bg).pack(anchor="w")
        vbtn_row = tk.Frame(voice_row, bg=self.base_bg)
        vbtn_row.pack(anchor="w", pady=4)
        b_voice_upload = tk.Button(vbtn_row, text="Upload Audio", command=self.upload_voice)
        b_voice_upload.pack(side="left", padx=(0, 8))
        stylize_button(b_voice_upload, base_color="#0aa3b2")

        if SD_OK:
            b_record = tk.Button(vbtn_row, text="Record (mic)", command=self.record_voice_dialog)
            b_record.pack(side="left")
            stylize_button(b_record, base_color="#007c91")
        else:
            # small hint
            tk.Label(vbtn_row, text="(Recording optional, install sounddevice)", fg="gray", bg=self.base_bg).pack(side="left")

        self.voice_path = None

        # save + export buttons
        action_row = tk.Frame(left, bg=self.base_bg)
        action_row.pack(pady=10)
        b_save = tk.Button(action_row, text="💾 Save Capsule", command=self.save_capsule)
        b_save.pack(side="left", padx=6)
        stylize_button(b_save, base_color="#0aa3b2")

        b_zip = tk.Button(action_row, text="📦 Export All as ZIP", command=self.export_all_zip)
        b_zip.pack(side="left", padx=6)
        stylize_button(b_zip, base_color="#0aa3b2")

        b_pdf_all = tk.Button(action_row, text="📄 Export Year/Month PDF", command=self.export_pdf_prompt)
        b_pdf_all.pack(side="left", padx=6)
        stylize_button(b_pdf_all, base_color="#0aa3b2")

        # right: list & viewer
        right = tk.Frame(main, bg=self.base_bg)
        right.pack(side="left", fill="both", expand=True)

        # search / filter
        top_r = tk.Frame(right, bg=self.base_bg)
        top_r.pack(fill="x")
        tk.Label(top_r, text="Search / Filter:", bg=self.base_bg).pack(side="left", padx=(0,8))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(top_r, textvariable=self.search_var, width=28)
        search_entry.pack(side="left")
        b_search = tk.Button(top_r, text="Search", command=self.refresh_list)
        b_search.pack(side="left", padx=8)
        stylize_button(b_search, base_color="#6aa84f")

        b_refresh = tk.Button(top_r, text="Refresh", command=self.refresh_list)
        b_refresh.pack(side="left")
        stylize_button(b_refresh, base_color="#6aa84f")

        # capsules listbox
        tk.Label(right, text="Your Capsules", bg=self.base_bg, font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(8,4))
        list_frame = tk.Frame(right, bg=self.base_bg)
        list_frame.pack(fill="both", expand=False)
        self.caps_listbox = tk.Listbox(list_frame, height=12, activestyle="dotbox", selectmode="browse", font=("Segoe UI", 11))
        self.caps_listbox.pack(side="left", fill="both", expand=True, padx=(0,6))
        self.caps_listbox.bind("<<ListboxSelect>>", self.on_select_capsule)

        sb = tk.Scrollbar(list_frame, command=self.caps_listbox.yview)
        sb.pack(side="left", fill="y")
        self.caps_listbox.configure(yscrollcommand=sb.set)

        # viewer area
        tk.Label(right, text="Capsule Viewer", bg=self.base_bg, font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(10,4))
        self.viewer_frame = tk.Frame(right, bg=self.base_bg, relief="groove", bd=1)
        self.viewer_frame.pack(fill="both", expand=True, padx=(0,6))

        # viewer contents
        self.viewer_title = tk.Label(self.viewer_frame, text="(Select a capsule)", bg=self.base_bg, font=("Segoe UI", 13, "bold"))
        self.viewer_title.pack(anchor="w", pady=(8,4), padx=8)
        self.viewer_meta = tk.Label(self.viewer_frame, text="", bg=self.base_bg, fg="gray")
        self.viewer_meta.pack(anchor="w", padx=8)
        self.viewer_text = tk.Text(self.viewer_frame, height=10, wrap="word")
        self.viewer_text.pack(fill="both", expand=False, padx=8, pady=8)
        self.viewer_text.config(state="disabled")

        # attachments area in viewer
        tk.Label(self.viewer_frame, text="Attachments:", bg=self.base_bg).pack(anchor="w", padx=8)
        self.attachments_list_frame = tk.Frame(self.viewer_frame, bg=self.base_bg)
        self.attachments_list_frame.pack(fill="x", padx=8, pady=(4,8))

        # open selected or export selected
        viewer_actions = tk.Frame(self.viewer_frame, bg=self.base_bg)
        viewer_actions.pack(fill="x", padx=8, pady=(0,8))
        b_open = tk.Button(viewer_actions, text="🔓 Open (if unlocked)", command=self.open_selected_capsule)
        b_open.pack(side="left", padx=4)
        stylize_button(b_open, base_color="#ff8c42")

        b_export_zip = tk.Button(viewer_actions, text="Export Selected as ZIP", command=self.export_selected_zip)
        b_export_zip.pack(side="left", padx=4)
        stylize_button(b_export_zip, base_color="#0aa3b2")

        b_export_pdf = tk.Button(viewer_actions, text="Export Selected to PDF", command=self.export_selected_pdf)
        b_export_pdf.pack(side="left", padx=4)
        stylize_button(b_export_pdf, base_color="#0aa3b2")

        # bottom status
        self.status_label = tk.Label(self.root, text="Ready ✨", anchor="w")
        self.status_label.pack(fill="x", side="bottom")

        # initial load
        self.refresh_list()

        # schedule a recurring placement attempt for shadows (to position shadows after layout)
        self.root.after(300, self._place_shadows_periodic)

    # periodic function to place shadows under buttons that are visible
    def _place_shadows_periodic(self):
        for widget in self.root.winfo_children():
            # look for buttons with shadow attribute
            for child in widget.winfo_children():
                if isinstance(child, tk.Button) and hasattr(child, "_shadow_widget"):
                    try_place_shadow(child)
        self.root.after(300, self._place_shadows_periodic)

    # ---------------------
    # attachments & voice
    # ---------------------
    def add_attachment(self):
        files = filedialog.askopenfilenames(title="Select attachments")
        if not files:
            return
        for f in files:
            self.attach_list.append(f)
        self.attach_label.config(text=f"{len(self.attach_list)} file(s) added")

    def upload_voice(self):
        f = filedialog.askopenfilename(title="Select audio file", filetypes=[("Audio","*.mp3 *.wav *.m4a *.ogg"),("All files","*.*")])
        if not f:
            return
        self.voice_path = f
        messagebox.showinfo("Voice", "Voice note attached ✔")
        self.attach_label.config(text=f"{len(self.attach_list)} file(s) + voice attached")

    def record_voice_dialog(self):
        if not SD_OK:
            messagebox.showerror("Not available", "sounddevice/scipy not installed.")
            return
        # ask seconds
        try:
            secs = int(simpledialog.askstring("Record", "Record seconds (e.g. 5):", initialvalue="5"))
        except Exception:
            return
        fs = 44100
        messagebox.showinfo("Recording", f"Recording {secs} seconds. Speak now...")
        try:
            rec = sd.rec(int(secs * fs), samplerate=fs, channels=1)
            sd.wait()
            fname = f"record_{int(datetime.now().timestamp())}.wav"
            path = os.path.join(ATTACH_ROOT, fname)
            wav_write(path, fs, rec)
            self.attach_list.append(path)
            self.attach_label.config(text=f"{len(self.attach_list)} file(s) added (including recording)")
            messagebox.showinfo("Saved", f"Recording saved to {path}")
        except Exception as e:
            messagebox.showerror("Error", f"Recording failed: {e}")

    # ---------------------
    # save capsule
    # ---------------------
    def save_capsule(self):
        title = self.title_entry.get().strip() or "(No title)"
        msg = self.msg_text.get("1.0", "end").strip()
        odate = self.date_entry.get().strip()
        if not msg:
            messagebox.showerror("Error", "Message cannot be empty.")
            return
        try:
            datetime.strptime(odate, "%Y-%m-%d")
        except Exception:
            messagebox.showerror("Error", "Open date must be YYYY-MM-DD")
            return

        caps = load_capsules()
        cid = next_id(caps)
        created_on = date.today().isoformat()
        # create folder for attachments
        c_folder = os.path.join(ATTACH_ROOT, f"capsule_{cid}")
        os.makedirs(c_folder, exist_ok=True)
        attached_paths = []
        # copy attachments
        for f in list(self.attach_list):
            try:
                dest = os.path.join(c_folder, os.path.basename(f))
                shutil.copy(f, dest)
                attached_paths.append(dest)
            except Exception:
                pass
        # voice (if provided via upload)
        if self.voice_path:
            try:
                dest = os.path.join(c_folder, os.path.basename(self.voice_path))
                shutil.copy(self.voice_path, dest)
                attached_paths.append(dest)
            except Exception:
                pass

        capsule = {
            "id": cid,
            "title": title,
            "message": msg,
            "created_on": created_on,
            "open_on": odate,
            "attachments": attached_paths,
            "opened": False
        }
        caps.append(capsule)
        save_capsules(caps)
        # reset fields
        self.title_entry.delete(0, "end")
        self.msg_text.delete("1.0", "end")
        self.date_entry.delete(0, "end")
        self.attach_list = []
        self.voice_path = None
        self.attach_label.config(text="No attachments")
        messagebox.showinfo("Saved", "Your capsule has been saved!")
        self.refresh_list()

    # ---------------------
    # list & viewer
    # ---------------------
    def refresh_list(self):
        caps = load_capsules()
        self.caps_listbox.delete(0, "end")
        q = self.search_var.get().strip().lower()
        for c in sorted(caps, key=lambda x: x["id"], reverse=True):
            title = c.get("title", "(No title)")
            open_on = c.get("open_on", "")
            status = "🔓" if datetime.strptime(open_on, "%Y-%m-%d").date() <= date.today() else "🔒"
            text = f"{status} [{c['id']}] {title} — {open_on}"
            if q and q not in text.lower():
                continue
            self.caps_listbox.insert("end", text)
        self.status_label.config(text=f"{len(self.caps_listbox.get(0, 'end'))} items")

    def on_select_capsule(self, evt):
        sel = self.caps_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        text = self.caps_listbox.get(idx)
        # parse id from text like "[12]"
        try:
            cid = int(text.split("]")[0].split("[")[-1])
        except Exception:
            return
        caps = load_capsules()
        target = next((c for c in caps if c["id"] == cid), None)
        if not target:
            return
        # populate viewer
        self.viewer_title.config(text=f"{target.get('title','(No title)')}")
        meta = f"Created: {target.get('created_on','-')}  •  Open on: {target.get('open_on','-')}"
        self.viewer_meta.config(text=meta)
        self.viewer_text.config(state="normal")
        self.viewer_text.delete("1.0", "end")
        self.viewer_text.insert("end", target.get("message", ""))
        self.viewer_text.config(state="disabled")
        # attachments
        for w in self.attachments_list_frame.winfo_children():
            w.destroy()
        if target.get("attachments"):
            for ap in target["attachments"]:
                fn = os.path.basename(ap)
                btn = tk.Button(self.attachments_list_frame, text=fn, command=lambda p=ap: open_file_crossplatform(p))
                btn.pack(anchor="w", pady=2)
                stylize_button(btn, base_color="#6aa84f", hover_color="#8fd19b")
        else:
            tk.Label(self.attachments_list_frame, text="No attachments", bg=self.base_bg, fg="gray").pack(anchor="w")

    # ---------------------
    # Open (if unlocked)
    # ---------------------
    def open_selected_capsule(self):
        sel = self.caps_listbox.curselection()
        if not sel:
            messagebox.showerror("Select", "Select a capsule first.")
            return
        text = self.caps_listbox.get(sel[0])
        cid = int(text.split("]")[0].split("[")[-1])
        caps = load_capsules()
        target = next((c for c in caps if c["id"] == cid), None)
        if not target:
            return
        open_on = datetime.strptime(target["open_on"], "%Y-%m-%d").date()
        if open_on > date.today():
            messagebox.showwarning("Locked", f"This capsule unlocks on {target['open_on']}. Come back then!")
            return
        # show a popup with content and list attachments (also mark opened)
        view = tk.Toplevel(self.root)
        view.title(f"🔓 {target.get('title')}")
        tk.Label(view, text=f"Opened: {target.get('title')}", font=("Segoe UI", 14, "bold")).pack(pady=8)
        tk.Label(view, text=f"Created: {target.get('created_on')}  •  Open on: {target.get('open_on')}", fg="gray").pack()
        txt = tk.Text(view, wrap="word", width=60, height=12)
        txt.pack(padx=8, pady=8)
        txt.insert("end", target.get("message",""))
        txt.config(state="disabled")
        # attachments area
        if target.get("attachments"):
            tk.Label(view, text="Attachments:", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=8)
            for ap in target["attachments"]:
                fn = os.path.basename(ap)
                b = tk.Button(view, text=fn, command=lambda p=ap: open_file_crossplatform(p))
                b.pack(anchor="w", padx=12, pady=2)
                stylize_button(b, base_color="#0aa3b2")
        # mark opened
        target["opened"] = True
        save_capsules(caps)

    # ---------------------
    # Export: zip selected or all
    # ---------------------
    def export_selected_zip(self):
        sel = self.caps_listbox.curselection()
        if not sel:
            messagebox.showerror("Select", "Select a capsule first.")
            return
        text = self.caps_listbox.get(sel[0])
        cid = int(text.split("]")[0].split("[")[-1])
        caps = load_capsules()
        target = next((c for c in caps if c["id"] == cid), None)
        if not target:
            return
        default = f"capsule_{cid}.zip"
        out = filedialog.asksaveasfilename(defaultextension=".zip", initialfile=default)
        if not out:
            return
        with zipfile.ZipFile(out, "w") as zf:
            # add a text summary
            summary = f"Title: {target.get('title')}\nCreated: {target.get('created_on')}\nOpen on: {target.get('open_on')}\n\nMessage:\n{target.get('message')}\n"
            zf.writestr("summary.txt", summary)
            for ap in target.get("attachments", []):
                if os.path.exists(ap):
                    zf.write(ap, arcname=os.path.join("attachments", os.path.basename(ap)))
        messagebox.showinfo("Exported", f"Wrote {out}")

    def export_all_zip(self):
        out = filedialog.asksaveasfilename(defaultextension=".zip", initialfile="capsules_all.zip")
        if not out:
            return
        caps = load_capsules()
        with zipfile.ZipFile(out, "w") as zf:
            for c in caps:
                # add summary per capsule
                summary = f"ID: {c['id']}\nTitle: {c.get('title')}\nCreated: {c.get('created_on')}\nOpen on: {c.get('open_on')}\n\nMessage:\n{c.get('message')}\n"
                zf.writestr(f"capsule_{c['id']}_summary.txt", summary)
                for ap in c.get("attachments", []):
                    if os.path.exists(ap):
                        zf.write(ap, arcname=os.path.join(f"capsule_{c['id']}_attachments", os.path.basename(ap)))
        messagebox.showinfo("Exported", f"Wrote {out}")

    # ---------------------
    # PDF export functions
    # ---------------------
    def export_selected_pdf(self):
        if not FPDF_OK:
            messagebox.showerror("Missing library", "fpdf2 not installed (pip install fpdf2).")
            return
        sel = self.caps_listbox.curselection()
        if not sel:
            messagebox.showerror("Select", "Select a capsule first.")
            return
        text = self.caps_listbox.get(sel[0])
        cid = int(text.split("]")[0].split("[")[-1])
        caps = load_capsules()
        target = next((c for c in caps if c["id"] == cid), None)
        if not target:
            return
        out = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=f"capsule_{cid}.pdf")
        if not out:
            return
        self._write_capsule_pdf(target, out)
        messagebox.showinfo("PDF", f"Saved PDF to {out}")

    def export_pdf_prompt(self):
        if not FPDF_OK:
            messagebox.showerror("Missing library", "fpdf2 not installed (pip install fpdf2).")
            return
        # ask for type: month, year, all
        choice = simpledialog.askstring("PDF Export", "Type: 'month' (YYYY-MM), 'year' (YYYY), or 'all' ?")
        if not choice:
            return
        choice = choice.strip().lower()
        if choice == "all":
            out = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile="capsules_all.pdf")
            if not out:
                return
            caps = load_capsules()
            self._write_multiple_capsules_pdf(caps, out)
            messagebox.showinfo("PDF", f"Saved {out}")
            return
        elif choice.startswith("month"):
            # expecting month like YYYY-MM or prompt
            param = choice.split()[-1] if " " in choice else simpledialog.askstring("Month", "Enter month (YYYY-MM):")
            if not param:
                return
            try:
                year, mon = param.split("-")
                assert len(year) == 4
            except Exception:
                messagebox.showerror("Format", "Use YYYY-MM")
                return
            caps = load_capsules()
            chosen = []
            for c in caps:
                dt = datetime.strptime(c["created_on"], "%Y-%m-%d")
                if f"{dt.year}-{dt.month:02d}" == param:
                    chosen.append(c)
            if not chosen:
                messagebox.showinfo("Empty", "No capsules for that month.")
                return
            out = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=f"capsules_{param}.pdf")
            if not out:
                return
            self._write_multiple_capsules_pdf(chosen, out)
            messagebox.showinfo("PDF", f"Saved {out}")
            return
        elif choice.startswith("year"):
            param = choice.split()[-1] if " " in choice else simpledialog.askstring("Year", "Enter year (YYYY):")
            if not param:
                return
            try:
                y = int(param)
            except Exception:
                messagebox.showerror("Format", "Use YYYY")
                return
            caps = load_capsules()
            chosen = []
            for c in caps:
                dt = datetime.strptime(c["created_on"], "%Y-%m-%d")
                if dt.year == y:
                    chosen.append(c)
            if not chosen:
                messagebox.showinfo("Empty", "No capsules for that year.")
                return
            out = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=f"capsules_{param}.pdf")
            if not out:
                return
            self._write_multiple_capsules_pdf(chosen, out)
            messagebox.showinfo("PDF", f"Saved {out}")
            return
        else:
            messagebox.showinfo("Cancel", "Export cancelled.")

    def _write_capsule_pdf(self, capsule, out_path):
        # create a PDF with text and images
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, txt=f"Capsule {capsule['id']} - {capsule.get('title','')}", ln=True)
        pdf.set_font("Arial", size=11)
        pdf.cell(0, 8, txt=f"Created: {capsule.get('created_on')}   Open on: {capsule.get('open_on')}", ln=True)
        pdf.ln(6)
        msg = capsule.get("message","")
        for line in msg.splitlines():
            pdf.multi_cell(0, 8, line)
        # attachments: images appended on new pages
        for ap in capsule.get("attachments", []):
            if not os.path.exists(ap):
                continue
            ext = os.path.splitext(ap)[1].lower()
            if ext in (".png", ".jpg", ".jpeg", ".bmp"):
                try:
                    pdf.add_page()
                    # use PIL to get size and optionally resize
                    if PIL_OK:
                        img = Image.open(ap)
                        w, h = img.size
                        # convert to mm by ratio (approx) — keep width 180mm max
                        max_w = 180.0
                        ratio = min(max_w / w, 1.0)
                        display_w = w * ratio
                        display_h = h * ratio
                        img.save("._tmp_image_for_pdf.jpg", format="JPEG")
                        pdf.image("._tmp_image_for_pdf.jpg", x=10, y=20, w=display_w)
                        try:
                            os.remove("._tmp_image_for_pdf.jpg")
                        except:
                            pass
                    else:
                        # fallback - add page and mention file name
                        pdf.add_page()
                        pdf.multi_cell(0, 8, txt=f"[Image file: {os.path.basename(ap)}]")
                except Exception:
                    pass
            else:
                pdf.add_page()
                pdf.multi_cell(0, 8, txt=f"[Attachment file: {os.path.basename(ap)}]")
        pdf.output(out_path)

    def _write_multiple_capsules_pdf(self, caps_list, out_path):
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        for cap in caps_list:
            pdf.add_page()
            pdf.set_font("Arial", "B", 14)
            pdf.cell(0, 10, txt=f"Capsule {cap['id']} - {cap.get('title','')}", ln=True)
            pdf.set_font("Arial", size=11)
            pdf.cell(0, 8, txt=f"Created: {cap.get('created_on')}   Open on: {cap.get('open_on')}", ln=True)
            pdf.ln(6)
            msg = cap.get("message","")
            for line in msg.splitlines():
                pdf.multi_cell(0, 8, line)
        pdf.output(out_path)


# -----------------------------
# Run the app
# -----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = TimeCapsuleApp(root)
    root.mainloop()
