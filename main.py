import flet as ft
import requests
import json
import webbrowser
import os
from dotenv import load_dotenv

load_dotenv() 
API_KEY = os.getenv("API_KEY")
print("Bağlantı kuruluyor...")
BASE_URL = "https://api.themoviedb.org/3"
FAV_FILE = "favs.json"

GENRES = {
    "Tümü": 0,
    "Aksiyon": 28,
    "Macera": 12,
    "Animasyon": 16,
    "Komedi": 35,
    "Polisiye": 80,
    "Dram": 18,
    "Korku": 27,
    "Romantik": 10749,
    "Bilim Kurgu": 878,
    "Fantastik": 14,
    "Tarihi": 36,
    "Savaş": 10752,
    "Western": 37,
}

def main(page: ft.Page):
    page.title = "BingePicker"
    page.theme_mode = ft.ThemeMode.DARK
    page.scroll = ft.ScrollMode.AUTO
    page.window_width = 1400
    page.window_height = 900

    state = {
        "favs": [],
        "selected_genre": "Tümü",
        "current_menu": "KEŞFET",
        "page_num": 1
    }

    def save_favs():
        with open(FAV_FILE, "w", encoding="utf-8") as f:
            json.dump(state["favs"], f, ensure_ascii=False, indent=2)

    def show_message(title, text):
        dlg = ft.AlertDialog(
            title=ft.Text(title, weight="bold"),
            content=ft.Text(text, text_align="center"),
            actions=[ft.TextButton("Tamam", on_click=lambda e: close())],
        )
        def close():
            dlg.open = False
            page.update()
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def show_summary(movie):
        dlg = ft.AlertDialog(
            title=ft.Text(movie["title"], weight="bold"),
            content=ft.Container(
                ft.Text(movie.get("overview") or "Özet bulunamadı."),
                width=420,
                height=300,
            ),
            actions=[ft.TextButton("Kapat", on_click=lambda e: close())],
        )
        def close():
            dlg.open = False
            page.update()
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def watch_trailer(movie_id):
        try:
            url = f"{BASE_URL}/movie/{movie_id}/videos?api_key={API_KEY}&language=tr-TR"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            results = data.get("results", [])
            trailer = next((v for v in results if v["type"] == "Trailer" and v["site"] == "YouTube"), None)
            if trailer:
                webbrowser.open(f"https://www.youtube.com/watch?v={trailer['key']}")
            else:
                show_message("Fragman Bulunamadı", "Bu filmin fragmanı bulunamadı.")
        except Exception as e:
            show_message("Hata", str(e))

    def add_fav(movie):
        if any(f["id"] == movie["id"] for f in state["favs"]):
            show_message("❤️ Zaten Favorilerde", f"\"{movie['title']}\" zaten favorilerinizde.")
            return
        state["favs"].append(movie)
        save_favs()
        show_message("❤️ Favorilere Eklendi", f"\"{movie['title']}\" favorilerinize eklendi!")

    def remove_fav(movie):
        state["favs"] = [f for f in state["favs"] if f["id"] != movie["id"]]
        save_favs()
        show_message("❌ Favorilerden Çıkarıldı", f"\"{movie['title']}\" favorilerinizden çıkarıldı!")
        show_favs()

    def movie_card(movie, in_fav_screen=False):
        poster = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}" if movie.get("poster_path") else "https://via.placeholder.com/300x450"
        controls = [
            ft.Image(src=poster, width=200, height=280, fit="cover"),
            ft.Text(movie["title"], size=14, weight="bold", max_lines=2, overflow="ellipsis", text_align="center"),
            ft.Text(f"⭐ {movie.get('vote_average',0):.1f}", color="amber"),
            ft.Divider(height=1),
            ft.ElevatedButton("📖 Özet Oku", width=200, on_click=lambda e,m=movie: show_summary(m)),
            ft.ElevatedButton("🎬 Fragmanı İzle", width=200, style=ft.ButtonStyle(bgcolor="green600", color="white"), on_click=lambda e,m=movie: watch_trailer(m["id"]))
        ]
        if in_fav_screen:
            controls.append(ft.ElevatedButton("❌ Favorilerden Çıkar", width=200, style=ft.ButtonStyle(bgcolor="red600", color="white"), on_click=lambda e,m=movie: remove_fav(m)))
        else:
            controls.append(ft.ElevatedButton("❤️ Favorilere Ekle", width=200, style=ft.ButtonStyle(bgcolor="pink700", color="white"), on_click=lambda e,m=movie: add_fav(m)))
        return ft.Container(width=220, height=560, bgcolor="bluegrey900", border_radius=12, padding=10, content=ft.Column(spacing=8, horizontal_alignment="center", scroll=ft.ScrollMode.AUTO, controls=controls))

    grid = ft.GridView(expand=True, max_extent=240, spacing=20, run_spacing=20, child_aspect_ratio=0.65)

    # KEŞFET fonksiyonu
    def discover(load_more=False):
        if not load_more:
            state["page_num"] = 1
            grid.controls.clear()
            daha_fazla_btn.visible = False  # İlk başta gizli
        else:
            state["page_num"] += 1

        search_query = search_field.value.strip().lower()
        genre_id = GENRES[state["selected_genre"]]

        try:
            if search_query:
                url = f"{BASE_URL}/search/movie?api_key={API_KEY}&language=tr-TR&query={search_query}&page={state['page_num']}"
            else:
                url = f"{BASE_URL}/discover/movie?api_key={API_KEY}&language=tr-TR&page={state['page_num']}"
                if genre_id != 0:
                    url += f"&with_genres={genre_id}"

            data = requests.get(url, timeout=10).json()
            results = data.get("results", [])

            if results:  # Film geldiyse "Daha Fazla Göster" butonunu görünür yap
                daha_fazla_btn.visible = True

            for m in results:
                grid.controls.append(movie_card(m, in_fav_screen=False))
        except Exception as err:
            show_message("Hata", str(err))
        page.update()

    def show_favs(e=None):
        grid.controls.clear()
        daha_fazla_btn.visible = False  # Favorilerde "Daha Fazla" yok
        for f in state["favs"]:
            grid.controls.append(movie_card(f, in_fav_screen=True))
        page.update()

    def set_menu(menu_name):
        state["current_menu"] = menu_name
        genre_dropdown.visible = menu_name == "KEŞFET"
        search_field.visible = menu_name == "KEŞFET"
        daha_fazla_btn.visible = False
        if menu_name == "LISTEM":
            show_favs()
        else:
            grid.controls.clear()
        page.update()

    # Arama ve kategori
    search_field = ft.TextField(width=180, label="🎬 Film İsmi Ara")
    genre_dropdown = ft.Dropdown(width=180, label="🎭 Kategori Seç", value="Tümü", options=[ft.dropdown.Option(name) for name in GENRES])
    genre_dropdown.on_change = lambda e: setattr(state, "selected_genre", e.control.value)

    filmleri_getir_btn = ft.ElevatedButton(
        "✨ Filmleri Getir",
        on_click=lambda e: discover(load_more=False),
        style=ft.ButtonStyle(bgcolor="deep_orange_400", color="white", elevation=5)
    )

    daha_fazla_btn = ft.ElevatedButton(
        "⬇️ Daha Fazla Göster",
        on_click=lambda e: discover(load_more=True),
        visible=False,  # Başlangıçta gizli
        style=ft.ButtonStyle(bgcolor="orange600", color="white", elevation=5)
    )

    listem_btn = ft.ElevatedButton(
        "❤️ LISTEM",
        on_click=lambda e: set_menu("LISTEM"),
        style=ft.ButtonStyle(bgcolor="pink700", color="white", elevation=5)
    )

    # UI
    page.add(
        ft.Column(
            expand=True,
            controls=[
                ft.Text("🍿 BingePicker", size=32, weight="bold"),
                ft.Row([search_field, genre_dropdown, filmleri_getir_btn, listem_btn], spacing=15, alignment="center"),
                grid,
                daha_fazla_btn
            ]
        )
    )

    set_menu("KEŞFET")

ft.run(main)