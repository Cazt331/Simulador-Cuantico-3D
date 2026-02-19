import flet as ft
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from mpl_toolkits.mplot3d import Axes3D
import io
import base64
import threading
import time

try:
    from scipy.special import sph_harm_y
    USE_NEW_SCIPY = True
except ImportError:
    from scipy.special import sph_harm
    USE_NEW_SCIPY = False

matplotlib.use("Agg")
plot_lock = threading.Lock()

class OrbitalMath:
    """Clase para cálculos de física cuántica optimizada"""
    @staticmethod
    def generar_puntos(n, l, m, num_particulas, corte_transversal=False):
        pool_size = num_particulas * 60 
        
        # Espacio de búsqueda
        limite_generacion = n * 5 + 5 
        
        x = np.random.uniform(-limite_generacion, limite_generacion, pool_size)
        y = np.random.uniform(-limite_generacion, limite_generacion, pool_size)
        z = np.random.uniform(-limite_generacion, limite_generacion, pool_size)
        
        r = np.sqrt(x**2 + y**2 + z**2)
        theta = np.arccos(z / (r + 1e-9))
        phi = np.arctan2(y, x)
        
        # Cálculos físicos
        if USE_NEW_SCIPY:
            Y_lm = sph_harm_y(l, m, phi, theta)
        else:
            Y_lm = sph_harm(m, l, phi, theta)
            
        R_nl = (r**l) * np.exp(-r / (n/1.0)) 
        
        psi = R_nl * Y_lm
        densidad = np.abs(psi)**2
        
        # Normalización
        max_densidad = np.max(densidad)
        if max_densidad > 0:
            probabilidad = densidad / max_densidad
        else:
            probabilidad = densidad 

        # Filtrado Monte Carlo
        filtro = np.random.random(len(probabilidad)) < probabilidad
        
        x_final = x[filtro]
        y_final = y[filtro]
        z_final = z[filtro]
        colores = probabilidad[filtro]

        if corte_transversal:
            mask_corte = y_final > 0
            x_final = x_final[mask_corte]
            y_final = y_final[mask_corte]
            z_final = z_final[mask_corte]
            colores = colores[mask_corte]

        return (x_final[:num_particulas], 
                y_final[:num_particulas], 
                z_final[:num_particulas], 
                colores[:num_particulas])

def main(page: ft.Page):
    page.title = "Simulador Cuántico 3D"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 10
    
    # --- ESTADO GLOBAL ---
    state = {
        "n": 3, "l": 2, "m": 0,
        "particulas": 5000,
        "corte": False,
        "colormap": "inferno",
        "azim": 45, "elev": 15,
        "auto_rotate": False,
        "zoom": 1.0,
        "max_range": 10.0,
        "fig": None, "ax": None
    }

    # --- INICIALIZACIÓN DE FIGURA ---
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(10, 10), facecolor='black') 
    ax = fig.add_subplot(111, projection='3d')
    ax.set_facecolor('black')
    
    state["fig"] = fig
    state["ax"] = ax

    # Componente de imagen
    plot_image = ft.Image(
        src_base64="", 
        width=800, height=600, 
        fit=ft.ImageFit.CONTAIN, 
        gapless_playback=True
    )

    # --- DEFINICIÓN DE ETIQUETAS DE CÁMARA (Previo a las funciones) ---
    # ### NUEVO: Definimos estas etiquetas aquí para poder actualizarlas luego
    lbl_cam_azim = ft.Text(f"Horizontal: {state['azim']}°", size=10)
    lbl_cam_elev = ft.Text(f"Vertical: {state['elev']}°", size=10)

    # --- LÓGICA DE ACTUALIZACIÓN ---
    def update_plot(recalc_math=True):
        with plot_lock:
            if recalc_math:
                ax.clear()
                ax.axis('off')
                ax.grid(False)
                ax.set_facecolor('black')
                
                x, y, z, c = OrbitalMath.generar_puntos(
                    state["n"], state["l"], state["m"], 
                    int(state["particulas"]), state["corte"]
                )
                
                sizes = np.random.uniform(2, 5, len(x)) 
                ax.scatter(x, y, z, c=c, cmap=state["colormap"], s=sizes, alpha=0.4)
                ax.scatter([0], [0], [0], color='white', s=30, alpha=1.0, edgecolors='red') 
                
                if len(x) > 0:
                    current_max = np.max(np.abs([x, y, z]))
                    state["max_range"] = current_max * 1.2
                else:
                    state["max_range"] = 10

            # Zoom y Cámara
            limite_visual = state["max_range"] / state["zoom"]
            ax.set_xlim(-limite_visual, limite_visual)
            ax.set_ylim(-limite_visual, limite_visual)
            ax.set_zlim(-limite_visual, limite_visual)
            
            state["ax"].view_init(elev=state["elev"], azim=state["azim"])
            
            buf = io.BytesIO()
            if state["fig"].canvas is None: return
            state["fig"].savefig(buf, format='png', bbox_inches='tight', pad_inches=0, facecolor='black')
            buf.seek(0)
            img_b64 = base64.b64encode(buf.read()).decode("utf-8")
        
        plot_image.src_base64 = img_b64
        try:
            plot_image.update()
        except:
            pass

    # --- MANEJADORES ---
    def on_param_change(e):
        val = e.control.value
        data = e.control.data
        
        if data == "densidad": state["particulas"] = int(val)
        elif data == "n": state["n"] = int(val)
        elif data == "l": state["l"] = int(val)
        elif data == "m": state["m"] = int(val)
        elif data == "corte": state["corte"] = val
        elif data == "color": state["colormap"] = val
        
        # Reglas cuánticas
        if state["l"] >= state["n"]: state["l"] = state["n"] - 1
        if abs(state["m"]) > state["l"]: state["m"] = state["l"]
        
        # Sincronizar UI
        slider_n.value = state["n"]
        slider_l.value = state["l"]
        slider_m.value = state["m"]
        lbl_info_orbital.value = f"Niveles: n={state['n']}, l={state['l']}, m={state['m']}"
        lbl_info_orbital.update()
        slider_n.update()
        slider_l.update()
        slider_m.update()
        # Actualizar etiqueta de densidad
        try:
            lbl_densidad.value = f"{int(state['particulas'])} pts"
            lbl_densidad.update()
        except:
            pass

        update_plot(recalc_math=True)

    def on_camera_change(e):
        val = int(e.control.value) # Convertimos a entero para mejor visualización
        if e.control.data == "azim": 
            state["azim"] = val
            # ### NUEVO: Actualizar texto horizontal
            lbl_cam_azim.value = f"Horizontal: {val}°"
            lbl_cam_azim.update()
        elif e.control.data == "elev": 
            state["elev"] = val
            # ### NUEVO: Actualizar texto vertical
            lbl_cam_elev.value = f"Vertical: {val}°"
            lbl_cam_elev.update()
            
        update_plot(recalc_math=False)

    def change_zoom(e):
        factor = 0.2 if e.control.data == "+" else -0.2
        new_zoom = state["zoom"] + factor
        if new_zoom < 0.2: new_zoom = 0.2
        if new_zoom > 5.0: new_zoom = 5.0
        state["zoom"] = new_zoom
        update_plot(recalc_math=False)

    def toggle_autorotate(e):
        state["auto_rotate"] = not state["auto_rotate"]
        btn_autorotate.icon = ft.Icons.PAUSE if state["auto_rotate"] else ft.Icons.PLAY_ARROW
        btn_autorotate.text = "Detener" if state["auto_rotate"] else "Girar"
        btn_autorotate.update()
        if state["auto_rotate"]:
            threading.Thread(target=rotation_loop, daemon=True).start()

    def rotation_loop():
        while state["auto_rotate"]:
            state["azim"] = (state["azim"] + 2) % 360
            try:
                update_plot(recalc_math=False)
            except:
                break
            time.sleep(0.05)

    def save_media(e):
        tipo = e.control.data
        nombre = f"orbital_n{state['n']}l{state['l']}m{state['m']}"
        
        if tipo == "img":
            with plot_lock:
                state["fig"].savefig(f"{nombre}.png", dpi=300, bbox_inches='tight', facecolor='black')
            page.snack_bar = ft.SnackBar(ft.Text(f"Guardado: {nombre}.png"))
            
        elif tipo == "video":
            btn_save_vid.disabled = True
            btn_save_vid.text = "Renderizando..."
            btn_save_vid.update()
            
            was_rotating = state["auto_rotate"]
            state["auto_rotate"] = False
            
            def render_thread():
                try:
                    fps = 24
                    frames = fps * 10
                    def anim_func(f):
                        ang = (360 / frames) * f
                        with plot_lock:
                            state["ax"].view_init(elev=15, azim=ang)
                            limite = state["max_range"] / state["zoom"]
                            state["ax"].set_xlim(-limite, limite)
                            state["ax"].set_ylim(-limite, limite)
                            state["ax"].set_zlim(-limite, limite)
                        return state["fig"],

                    ani = animation.FuncAnimation(state["fig"], anim_func, frames=frames)
                    ani.save(f"{nombre}.mp4", writer='ffmpeg', fps=fps, dpi=100)
                    page.snack_bar = ft.SnackBar(ft.Text(f"Video OK: {nombre}.mp4"))
                except Exception as ex:
                    print(ex)
                    page.snack_bar = ft.SnackBar(ft.Text("Error: Falta FFmpeg"))
                
                if was_rotating: 
                    state["auto_rotate"] = True
                    threading.Thread(target=rotation_loop, daemon=True).start()
                
                btn_save_vid.disabled = False
                btn_save_vid.text = "MP4"
                btn_save_vid.update()
                page.snack_bar.open = True
                page.update()

            threading.Thread(target=render_thread).start()
            
        page.snack_bar.open = True
        page.update()

    # --- DEFINICIÓN DE CONTROLES (UI) ---
    
    # Header del panel izquierdo
    lbl_info_orbital = ft.Text(f"Niveles: n=3, l=2, m=0", size=15, weight="bold", color="cyan")
    
    # Sliders Cuánticos
    slider_n = ft.Slider(min=1, max=5, divisions=4, value=3, label="n (Energía): {value}", data="n", on_change_end=on_param_change)
    slider_l = ft.Slider(min=0, max=4, divisions=4, value=2, label="l (Angular): {value}", data="l", on_change_end=on_param_change)
    slider_m = ft.Slider(min=-4, max=4, divisions=8, value=0, label="m (Magnético): {value}", data="m", on_change_end=on_param_change)
    
    # Controles de Estilo
    dd_color = ft.Dropdown(
        options=[
            ft.dropdown.Option("inferno"), ft.dropdown.Option("viridis"),
            ft.dropdown.Option("plasma"), ft.dropdown.Option("twilight"),
        ],
        value="inferno", width=120, label="Mapa Color", data="color", on_change=on_param_change, content_padding=5
    )
    chk_corte = ft.Checkbox(label="Corte", value=False, data="corte", on_change=on_param_change)
    slider_densidad = ft.Slider(min=1000, max=20000, value=5000, label="Pts: {value}", data="densidad", on_change_end=on_param_change)
    lbl_densidad = ft.Text(f"{int(state['particulas'])} pts", size=12)

    # Controles de Cámara (Para la barra inferior)
    # ### NUEVO: Agregamos label="Horizontal: {value}" para que salga en la burbuja al arrastrar también
    slider_cam_azim = ft.Slider(min=0, max=360, value=45, label="H: {value}°", width=150, data="azim", on_change_end=on_camera_change)
    slider_cam_elev = ft.Slider(min=-90, max=90, value=15, label="V: {value}°", width=150, data="elev", on_change_end=on_camera_change)
    
    # Botones de Acción
    btn_zoom_in = ft.IconButton(icon=ft.Icons.ADD_CIRCLE_OUTLINE, icon_color="green", data="+", on_click=change_zoom, tooltip="Acercar")
    btn_zoom_out = ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_color="red", data="-", on_click=change_zoom, tooltip="Alejar")
    btn_autorotate = ft.ElevatedButton("Girar", icon=ft.Icons.PLAY_ARROW, on_click=toggle_autorotate, bgcolor=ft.Colors.BLUE_GREY_900,tooltip="Rotación Automática")
    btn_save_img = ft.IconButton(icon=ft.Icons.CAMERA_ALT, data="img", on_click=save_media, tooltip="Guardar Imagen")
    btn_save_vid = ft.ElevatedButton("MP4", icon=ft.Icons.VIDEO_FILE, data="video", on_click=save_media,tooltip="Guardar Video")


    # --- ARMADO DEL LAYOUT ---
    
    # 1. Panel Izquierdo
    side_panel = ft.Container(
        content=ft.Column([
            ft.Text("Mecánica Cuántica", size=18, weight="bold"),
            lbl_info_orbital,
            ft.Divider(),
            ft.Text("Números Cuánticos", size=12, color="grey"),
            ft.Row([
                ft.Text("n", size=12, weight="bold", width=20), 
                slider_n
            ], alignment=ft.MainAxisAlignment.CENTER),

            ft.Row([
                ft.Text("l", size=12, weight="bold", width=20), 
                slider_l
            ], alignment=ft.MainAxisAlignment.CENTER),

            ft.Row([
                ft.Text("m", size=12, weight="bold", width=20), 
                slider_m
            ], alignment=ft.MainAxisAlignment.CENTER),
            ft.Divider(),
            ft.Text("Apariencia", size=14, weight="bold"),
            ft.Row([dd_color, chk_corte], alignment="spaceBetween"),
            ft.Row([
                ft.Column([ft.Text("Densidad", size=12), slider_densidad], expand=True),
                ft.Container(content=lbl_densidad, padding=ft.padding.only(left=8), alignment=ft.alignment.center)
            ]),
        ], scroll=ft.ScrollMode.AUTO),
        width=360,
        padding=20,
        bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
        border_radius=10,
        margin=ft.margin.only(right=10)
    )

    # 2. Barra Inferior
    bottom_bar = ft.Container(
        content=ft.Row([
            # Sección Cámara
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.THREED_ROTATION),
                    ft.Column([
                        lbl_cam_azim,  # ### NUEVO: Usamos la variable en lugar de texto estático
                        slider_cam_azim
                    ], spacing=0),
                    ft.Column([
                        lbl_cam_elev,  # ### NUEVO: Usamos la variable en lugar de texto estático
                        slider_cam_elev
                    ], spacing=0),
                ]),
                padding=5, border=ft.border.all(1, ft.Colors.WHITE24), border_radius=8
            ),
            
            # Sección Zoom
            ft.Container(
                content=ft.Row([
                    ft.Text("Zoom:", weight="bold"), btn_zoom_out, btn_zoom_in
                ]),
                padding=10
            ),
            
            # Espaciador
            ft.Container(expand=True), 
            
            # Sección Exportar
            ft.Row([
                btn_autorotate,
                ft.VerticalDivider(width=10, color="grey"),
                btn_save_img, 
                btn_save_vid
            ])
        ], alignment=ft.MainAxisAlignment.START),
        padding=10,
        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
        border_radius=10,
        height=90 
    )

    # 3. Layout Principal
    upper_row = ft.Row([
        side_panel,
        ft.Container(content=plot_image, expand=True, alignment=ft.alignment.center)
    ], expand=True)

    main_layout = ft.Column([
        upper_row,
        bottom_bar
    ], expand=True)

    page.add(main_layout)
    update_plot()

if __name__ == "__main__":
    ft.app(target=main)