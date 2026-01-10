import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText
from PIL import Image, ImageTk
import requests
from io import BytesIO
import threading
import json
import os
from functools import partial
from datetime import datetime
import textwrap
import webbrowser


API_BASE = "https://www.themealdb.com/api/json/v1/1/"
FAV_FILE = "favorites_dark.json"
WINDOW_SIZE = "1024x720"
THUMB = (140, 100)
DETAIL_IMG = (420, 300)
TIMEOUT = 10


DARK_BG = "#121212"
DARK_PANEL = "#1E1E1E"
DARK_ACCENT = "#FF6B6B"
DARK_TEXT = "#E6E6E6"
DARK_MUTED = "#A0A0A0"
CARD_BG = "#232323"

# ----------------------------
# Helper utilities
# ----------------------------


def request_json(url: str, params: dict | None = None, timeout: int = TIMEOUT):
    """Simple GET wrapper returning parsed JSON or None on error."""
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print("request_json error:", e)
        return None


def download_pil_image(url: str, max_size: tuple):
    """Download image and return PIL Image (not ImageTk)."""
    try:
        r = requests.get(url, timeout=TIMEOUT)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content)).convert("RGBA")
        img.thumbnail(max_size, Image.LANCZOS)
        return img
    except Exception as e:
        print("download image error:", e)
        return None


def wrap(text: str, width: int = 80):
    return "\n".join(textwrap.wrap(text or "", width=width))


def ensure_file(path: str, default):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f, indent=2)


class MealAPI:
    def __init__(self, base: str = API_BASE):
        self.base = base

    def search_name(self, name: str):
        if not name:
            return None
        return request_json(self.base + "search.php", {"s": name})

    def random_meal(self):
        return request_json(self.base + "random.php")

    def list_categories(self):
        return request_json(self.base + "categories.php")

    def filter_by_category(self, category: str):
        return request_json(self.base + "filter.php", {"c": category})

    def filter_by_ingredient(self, ingredient: str):
        return request_json(self.base + "filter.php", {"i": ingredient})

    def lookup(self, meal_id: str):
        return request_json(self.base + "lookup.php", {"i": meal_id})

    def list_areas(self):
        return request_json(self.base + "list.php", {"a": "list"})

    def list_ingredients(self):
        return request_json(self.base + "list.php", {"i": "list"})


# ----------------------------
# Favorites manager
# ----------------------------
class FavoritesManager:
    def __init__(self, filename: str = FAV_FILE):
        self.filename = filename
        ensure_file(self.filename, {})
        self._load()

    def _load(self):
        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        except Exception:
            self.data = {}

    def _save(self):
        try:
            with open(self.filename, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            print("favorites save error:", e)

    def add(self, meal: dict):
        if not meal or "idMeal" not in meal:
            return
        mid = str(meal["idMeal"])
        self.data[mid] = {
            "idMeal": mid,
            "strMeal": meal.get("strMeal"),
            "strCategory": meal.get("strCategory"),
            "strArea": meal.get("strArea"),
            "strMealThumb": meal.get("strMealThumb"),
            "saved_at": datetime.utcnow().isoformat() + "Z",
        }
        self._save()

    def remove(self, meal_id: str):
        if str(meal_id) in self.data:
            del self.data[str(meal_id)]
            self._save()

    def list_all(self):
        return list(self.data.values())

    def is_fav(self, meal_id: str):
        return str(meal_id) in self.data

    def export_to(self, filepath: str):
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            return True
        except Exception as e:
            print("export error:", e)
            return False


# ----------------------------
# Main application (Tk)
# ----------------------------
class MealFinderDark(tk.Tk):
    def __init__(self, api: MealAPI, favmgr: FavoritesManager):
        super().__init__()
        self.api = api
        self.fav = favmgr
        self.title("Dishes Around THe World")
        self.geometry(WINDOW_SIZE)
        self.configure(bg=DARK_BG)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # image refs
        self._imgs = {}

        # build UI
        self._setup_styles()
        self._build_header()
        self._build_body()
        self._bind_shortcuts()

        # initial load
        self.after(100, self._load_categories_async)
        self.after(200, self._load_areas_async)
        self._current_meal = None

    def _setup_styles(self):
        style = ttk.Style(self)
        # prefer default theme but configure colors where possible
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=DARK_BG)
        style.configure("Panel.TFrame", background=DARK_PANEL)
        style.configure("Card.TFrame", background=CARD_BG)
        style.configure("TLabel", background=DARK_PANEL, foreground=DARK_TEXT)
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"), foreground=DARK_TEXT, background=DARK_PANEL)
        style.configure("Accent.TButton", background=DARK_ACCENT, foreground="#ffffff", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#ff8b8b")])
        style.configure("Muted.TLabel", foreground=DARK_MUTED)

    def _build_header(self):
        header = ttk.Frame(self, style="Panel.TFrame", padding=10)
        header.pack(side="top", fill="x")

        title = ttk.Label(header, text="World Dish", style="Title.TLabel")
        title.pack(side="left", padx=(6, 12))

        subtitle = ttk.Label(header, text="Search meals, browse categories, save favorites", style="Muted.TLabel")
        subtitle.pack(side="left")

        btn_frame = ttk.Frame(header, style="Panel.TFrame")
        btn_frame.pack(side="right")

        rnd_btn = ttk.Button(btn_frame, text="Random Meal (Ctrl+R)", command=self._random_async, style="Accent.TButton")
        rnd_btn.pack(side="right", padx=6)

        export_btn = ttk.Button(btn_frame, text="Export Favorites (Ctrl+E)", command=self._export_favorites, style="Accent.TButton")
        export_btn.pack(side="right", padx=6)

        fav_btn = ttk.Button(btn_frame, text="Open Favorites", command=self._open_favorites_window)
        fav_btn.pack(side="right", padx=6)

    def _build_body(self):
        main = ttk.Frame(self, style="TFrame", padding=8)
        main.pack(side="top", fill="both", expand=True)

        # left: controls & categories
        left = ttk.Frame(main, width=320, style="Panel.TFrame", padding=(8, 8))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        # search frame
        sframe = ttk.LabelFrame(left, text="Search", padding=8, style="Panel.TFrame")
        sframe.pack(side="top", fill="x", pady=6)

        self.search_var = tk.StringVar()
        ent = ttk.Entry(sframe, textvariable=self.search_var)
        ent.pack(side="left", fill="x", expand=True, padx=(4, 6))
        ent.bind("<Return>", lambda e: self._search_async())

        search_btn = ttk.Button(sframe, text="Search", command=self._search_async, style="Accent.TButton")
        search_btn.pack(side="right")

        # ingredient filter
        ing_frame = ttk.LabelFrame(left, text="Filter by Ingredient", padding=8)
        ing_frame.pack(side="top", fill="x", pady=6)

        self.ingredient_var = tk.StringVar()
        ing_entry = ttk.Entry(ing_frame, textvariable=self.ingredient_var)
        ing_entry.pack(side="left", fill="x", expand=True, padx=(4, 6))
        ing_entry.bind("<Return>", lambda e: self._filter_by_ingredient_async())

        ing_btn = ttk.Button(ing_frame, text="Filter", command=self._filter_by_ingredient_async)
        ing_btn.pack(side="right")

        # categories list (scrollable)
        cat_frame = ttk.LabelFrame(left, text="Categories", padding=6)
        cat_frame.pack(side="top", fill="both", expand=True, pady=6)

        self.cat_canvas = tk.Canvas(cat_frame, bg=DARK_PANEL, highlightthickness=0)
        cscroll = ttk.Scrollbar(cat_frame, orient="vertical", command=self.cat_canvas.yview)
        self.cat_canvas.configure(yscrollcommand=cscroll.set)
        cscroll.pack(side="right", fill="y")
        self.cat_canvas.pack(side="left", fill="both", expand=True)

        self.cat_inner = ttk.Frame(self.cat_canvas, style="Panel.TFrame")
        self.cat_canvas.create_window((0, 0), window=self.cat_inner, anchor="nw")
        self.cat_inner.bind("<Configure>", lambda e: self.cat_canvas.configure(scrollregion=self.cat_canvas.bbox("all")))

        # right: results + details
        right = ttk.Frame(main, style="TFrame", padding=(8, 0))
        right.pack(side="left", fill="both", expand=True)

        # results area (top)
        results_panel = ttk.LabelFrame(right, text="Results", padding=6)
        results_panel.pack(side="top", fill="both", expand=True)

        self.results_canvas = tk.Canvas(results_panel, bg=DARK_PANEL, highlightthickness=0)
        rscroll = ttk.Scrollbar(results_panel, orient="vertical", command=self.results_canvas.yview)
        self.results_canvas.configure(yscrollcommand=rscroll.set)
        rscroll.pack(side="right", fill="y")
        self.results_canvas.pack(side="left", fill="both", expand=True)

        self.results_inner = ttk.Frame(self.results_canvas, style="Panel.TFrame")
        self.results_canvas.create_window((0, 0), window=self.results_inner, anchor="nw")
        self.results_inner.bind("<Configure>", lambda e: self.results_canvas.configure(scrollregion=self.results_canvas.bbox("all")))

        # detail area (bottom)
        detail_panel = ttk.LabelFrame(right, text="Meal Detail", padding=8)
        detail_panel.pack(side="bottom", fill="x", pady=(8, 0))

        self.detail_img_lbl = ttk.Label(detail_panel)
        self.detail_img_lbl.pack(side="left", padx=(4, 12))

        detail_info = ttk.Frame(detail_panel, style="Panel.TFrame")
        detail_info.pack(side="left", fill="both", expand=True)

        self.detail_title = ttk.Label(detail_info, text="Select a meal...", font=("Segoe UI", 14, "bold"), foreground=DARK_TEXT)
        self.detail_title.pack(anchor="w")

        self.detail_meta = ttk.Label(detail_info, text="", style="Muted.TLabel")
        self.detail_meta.pack(anchor="w", pady=(2, 6))

        self.ing_text = ScrolledText(detail_info, height=7, wrap="word", background=CARD_BG, foreground=DARK_TEXT)
        self.ing_text.pack(fill="both", expand=True)

        btn_row = ttk.Frame(detail_info, style="Panel.TFrame")
        btn_row.pack(fill="x", pady=(6, 0))

        self.save_btn = ttk.Button(btn_row, text="Save Favorite", command=self._save_current_favorite, style="Accent.TButton")
        self.save_btn.pack(side="left")

        self.open_video_btn = ttk.Button(btn_row, text="Open YouTube", command=self._open_video_link)
        self.open_video_btn.pack(side="left", padx=(6, 6))

        self.clear_btn = ttk.Button(btn_row, text="Clear", command=self._clear_detail)
        self.clear_btn.pack(side="left")

    def _bind_shortcuts(self):
        self.bind("<Control-r>", lambda e: self._random_async())
        self.bind("<Control-R>", lambda e: self._random_async())
        self.bind("<Control-e>", lambda e: self._export_favorites())
        self.bind("<Control-E>", lambda e: self._export_favorites())


    def _clear_results(self):
        for child in self.results_inner.winfo_children():
            child.destroy()
        self.results_canvas.yview_moveto(0)

    def _clear_categories(self):
        for child in self.cat_inner.winfo_children():
            child.destroy()
        self.cat_canvas.yview_moveto(0)

    def _clear_detail(self):
        self._current_meal = None
        self.detail_img_lbl.config(image="")
        self.detail_title.config(text="Select a meal...")
        self.detail_meta.config(text="")
        self.ing_text.delete("1.0", "end")

    # ----------------------------
    # Category handling
    # ----------------------------
    def _load_categories_async(self):
        def worker():
            data = self.api.list_categories()
            cats = data.get("categories") if data else None
            self.after(0, lambda: self._render_categories(cats))
        threading.Thread(target=worker, daemon=True).start()

    def _render_categories(self, categories):
        self._clear_categories()
        if not categories:
            ttk.Label(self.cat_inner, text="Failed to load categories", foreground=DARK_MUTED).pack(pady=8)
            return

        for c in categories:
            frame = ttk.Frame(self.cat_inner, style="Card.TFrame", padding=8)
            frame.pack(fill="x", pady=(4, 4), padx=4)

            title = ttk.Label(frame, text=c.get("strCategory"), font=("Segoe UI", 11, "bold"))
            title.pack(anchor="w")

            desc = ttk.Label(frame, text=wrap(c.get("strCategoryDescription", "")[:200], 60), style="Muted.TLabel", wraplength=280)
            desc.pack(anchor="w", pady=(4, 6))

            thumb = None
            if c.get("strCategoryThumb"):
                pil = download_pil_image(c.get("strCategoryThumb"), (280, 140))
                if pil:
                    tkimg = ImageTk.PhotoImage(pil)
                    self._imgs[f"cat_{c.get('idCategory')}"] = tkimg
                    thumb = ttk.Label(frame, image=tkimg)
                    thumb.pack(pady=(4, 4))

            btn = ttk.Button(frame, text="Show Meals", command=partial(self._load_category_meals_async, c.get("strCategory")))
            btn.pack(anchor="e")

    def _load_category_meals_async(self, category):
        def worker(cat):
            data = self.api.filter_by_category(cat)
            meals = data.get("meals") if data else None
            # filter endpoint returns limited info; we render that
            self.after(0, lambda: self._render_results(meals, meta_category=cat))
        threading.Thread(target=worker, args=(category,), daemon=True).start()

  
    def _search_async(self):
        q = self.search_var.get().strip()
        if not q:
            messagebox.showinfo("Search", "Enter a meal name to search.")
            return

        def worker(qs):
            data = self.api.search_name(qs)
            meals = data.get("meals") if data else None
            self.after(0, lambda: self._render_results(meals))
        threading.Thread(target=worker, args=(q,), daemon=True).start()

    def _filter_by_ingredient_async(self):
        ing = self.ingredient_var.get().strip()
        if not ing:
            messagebox.showinfo("Filter", "Enter an ingredient to filter by.")
            return

        def worker(i):
            data = self.api.filter_by_ingredient(i)
            meals = data.get("meals") if data else None
            self.after(0, lambda: self._render_results(meals))
        threading.Thread(target=worker, args=(ing,), daemon=True).start()

 
    def _render_results(self, meals, meta_category: str | None = None):
        self._clear_results()
        if not meals:
            ttk.Label(self.results_inner, text="No meals found.", foreground=DARK_MUTED).pack(pady=12)
            return

        for m in meals:
            card = ttk.Frame(self.results_inner, style="Card.TFrame", padding=8)
            card.pack(fill="x", pady=6, padx=6)

            left = ttk.Frame(card, width=160, style="Card.TFrame")
            left.pack(side="left")
            # thumb
            if m.get("strMealThumb"):
                pil = download_pil_image(m.get("strMealThumb"), THUMB)
                if pil:
                    tkimg = ImageTk.PhotoImage(pil)
                    self._imgs[f"res_{m.get('idMeal')}"] = tkimg
                    lbl = ttk.Label(left, image=tkimg)
                    lbl.pack()
                else:
                    ttk.Label(left, text="[no image]").pack()
            else:
                ttk.Label(left, text="[no image]").pack()

            # right side
            right = ttk.Frame(card, style="Card.TFrame")
            right.pack(side="left", fill="both", expand=True, padx=(8, 0))

            name = ttk.Label(right, text=m.get("strMeal"), font=("Segoe UI", 11, "bold"))
            name.pack(anchor="w")

            meta = m.get("strCategory", meta_category or "")
            meta_label = ttk.Label(right, text=meta, style="Muted.TLabel")
            meta_label.pack(anchor="w")

            btns = ttk.Frame(right)
            btns.pack(anchor="e", pady=(6, 0))

            view_btn = ttk.Button(btns, text="View", command=partial(self._view_meal_async, m.get("idMeal")))
            view_btn.pack(side="left", padx=(0, 6))

            heart_text = "♥" if self.fav.is_fav(m.get("idMeal")) else "♡"
            fav_btn = ttk.Button(btns, text=heart_text, command=partial(self._toggle_favorite_from_list, m.get("idMeal")))
            fav_btn.pack(side="left")

    # ----------------------------
    # View meal details
    # ----------------------------
    def _view_meal_async(self, meal_id: str):
        if not meal_id:
            return

        def worker(mid):
            data = self.api.lookup(mid)
            meal = data.get("meals")[0] if data and data.get("meals") else None
            self.after(0, lambda: self._display_detail(meal))
        threading.Thread(target=worker, args=(meal_id,), daemon=True).start()

    def _display_detail(self, meal: dict):
        if not meal:
            messagebox.showerror("Error", "Meal details not available.")
            return
        self._current_meal = meal
        self.detail_title.config(text=meal.get("strMeal", ""))
        meta = f"{meal.get('strCategory','')} • {meal.get('strArea','')}"
        if meal.get("strTags"):
            meta += f"  •  {meal.get('strTags')}"
        self.detail_meta.config(text=meta)

        # ingredients & measures
        lines = []
        for i in range(1, 21):
            ing = meal.get(f"strIngredient{i}")
            meas = meal.get(f"strMeasure{i}")
            if ing and ing.strip():
                lines.append(f"- {meas or ''} {ing}".strip())
        instr = meal.get("strInstructions", "")
        text = "Ingredients:\n" + "\n".join(lines) + "\n\nInstructions:\n" + wrap(instr, 80)
        self.ing_text.delete("1.0", "end")
        self.ing_text.insert("1.0", text)

        # image
        if meal.get("strMealThumb"):
            pil = download_pil_image(meal.get("strMealThumb"), DETAIL_IMG)
            if pil:
                tkimg = ImageTk.PhotoImage(pil)
                self._imgs["detail"] = tkimg
                self.detail_img_lbl.config(image=tkimg)
            else:
                self.detail_img_lbl.config(image="")
        else:
            self.detail_img_lbl.config(image="")

    def _open_video_link(self):
        if not self._current_meal:
            messagebox.showinfo("No Meal", "Select a meal first.")
            return
        link = self._current_meal.get("strYoutube")
        if link:
            webbrowser.open(link)
        else:
            messagebox.showinfo("No Video", "No YouTube link available for this meal.")

  
    def _save_current_favorite(self):
        if not self._current_meal:
            messagebox.showinfo("No Meal", "Select a meal first.")
            return
        if self.fav.is_fav(self._current_meal.get("idMeal")):
            messagebox.showinfo("Already Saved", "This meal is already in favorites.")
            return
        self.fav.add(self._current_meal)
        messagebox.showinfo("Saved", f"{self._current_meal.get('strMeal')} saved to favorites.")

    def _toggle_favorite_from_list(self, meal_id: str):
        if self.fav.is_fav(meal_id):
            self.fav.remove(meal_id)
            messagebox.showinfo("Removed", "Removed from favorites.")
        else:
            
            def worker(mid):
                data = self.api.lookup(mid)
                meal = data.get("meals")[0] if data and data.get("meals") else None
                if meal:
                    self.fav.add(meal)
                    self.after(0, lambda: messagebox.showinfo("Saved", f"{meal.get('strMeal')} saved to favorites."))
                else:
                    self.after(0, lambda: messagebox.showerror("Error", "Could not save favorite."))
            threading.Thread(target=worker, args=(meal_id,), daemon=True).start()

    def _open_favorites_window(self):
        favs = self.fav.list_all()
        win = tk.Toplevel(self)
        win.title("Favorites")
        win.geometry("720x480")
        win.configure(bg=DARK_BG)

        frame = ttk.Frame(win, padding=8, style="Panel.TFrame")
        frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(frame, bg=DARK_PANEL, highlightthickness=0)
        s = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=s.set)
        s.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = ttk.Frame(canvas, style="Panel.TFrame")
        canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        if not favs:
            ttk.Label(inner, text="No favorites saved yet.", foreground=DARK_MUTED).pack(pady=12)
            return

        for f in favs:
            fr = ttk.Frame(inner, style="Card.TFrame", padding=8)
            fr.pack(fill="x", pady=6, padx=6)

            if f.get("strMealThumb"):
                pil = download_pil_image(f.get("strMealThumb"), (90, 64))
                if pil:
                    tkimg = ImageTk.PhotoImage(pil)
                    self._imgs[f"fav_{f.get('idMeal')}"] = tkimg
                    lbl = ttk.Label(fr, image=tkimg)
                    lbl.pack(side="left", padx=(0, 8))
            info = ttk.Frame(fr, style="Card.TFrame")
            info.pack(side="left", fill="both", expand=True)
            ttk.Label(info, text=f.get("strMeal"), font=("Segoe UI", 11, "bold")).pack(anchor="w")
            ttk.Label(info, text=f"{f.get('strCategory','')} • {f.get('strArea','')}", style="Muted.TLabel").pack(anchor="w")

            actions = ttk.Frame(fr, style="Card.TFrame")
            actions.pack(side="right")
            view_btn = ttk.Button(actions, text="View", command=partial(self._view_meal_async, f.get("idMeal")))
            view_btn.pack(fill="x", pady=(4, 4))
            rem_btn = ttk.Button(actions, text="Remove", command=partial(self._remove_favorite_and_refresh, f.get("idMeal"), win))
            rem_btn.pack(fill="x")

    def _remove_favorite_and_refresh(self, meal_id: str, win: tk.Toplevel):
        if not messagebox.askyesno("Confirm", "Remove favorite?"):
            return
        self.fav.remove(meal_id)
        messagebox.showinfo("Removed", "Removed successfully.")
        win.destroy()
        

    # ----------------------------
    # Random & export
    # ----------------------------
    def _random_async(self):
        def worker():
            data = self.api.random_meal()
            meal = data.get("meals")[0] if data and data.get("meals") else None
            self.after(0, lambda: self._display_detail(meal))
        threading.Thread(target=worker, daemon=True).start()

    def _export_favorites(self):
        dest = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")], title="Export Favorites As")
        if not dest:
            return
        ok = self.fav.export_to(dest)
        if ok:
            messagebox.showinfo("Exported", f"Favorites exported to {dest}")
        else:
            messagebox.showerror("Export Failed", "Could not export favorites.")

   
    def _load_areas_async(self):
        # optional: loads list of areas and doesn't yet use them in UI — demonstrates extension
        def worker():
            data = self.api.list_areas()
            # we won't render now, but keep available if you extend the UI
            self.areas = [a.get("strArea") for a in (data.get("meals") if data else [])]
        threading.Thread(target=worker, daemon=True).start()


    def on_close(self):
        self.destroy()


# ----------------------------
# Entry point
# ----------------------------
def main():
    api = MealAPI()
    fav = FavoritesManager()
    app = MealFinderDark(api, fav)
    app.mainloop()


if __name__ == "__main__":
    main()