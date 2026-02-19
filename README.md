# Simulador Cuántico 3D

Este proyecto contiene una pequeña aplicación en Python que genera y visualiza distribuciones de probabilidad electrónicas (orbitales atómicos) en 3D usando muestreo Monte Carlo y visualización con Matplotlib integrada en una interfaz creada con Flet.

## Resumen

La aplicación principal es `App.py`. Permite ajustar números cuánticos (n, l, m), densidad de puntos, mapa de color, cortar la mitad del espacio, controlar la cámara (azimut/ elevación), zoom y exportar imagen o video.

## Requisitos

- Python 3.11+
- Paquetes Python: `flet`, `numpy`, `matplotlib`, `scipy` (opcional según versión), `ffmpeg` (sistema) para exportar videos.

Instalación rápida (ejemplo):

```bash
pip install flet numpy matplotlib scipy
# Asegúrese de tener ffmpeg instalado en PATH si quiere exportar mp4
```

## Ejecutar

```bash
python App.py
```

La app abre una ventana web/GUI con controles y la visualización 3D.

## Estructura y funciones importantes

- `OrbitalMath.generar_puntos(n, l, m, num_particulas, corte_transversal=False)`
  - Descripción: genera posiciones (x, y, z) y valores de color (proporcionales a la densidad |ψ|^2) para un orbital con números cuánticos `n`, `l`, `m` mediante muestreo Monte Carlo.
  - Parámetros:
    - `n` (int): número cuántico principal.
    - `l` (int): número cuántico azimutal (0 ≤ l < n).
    - `m` (int): número cuántico magnético (|m| ≤ l).
    - `num_particulas` (int): cantidad máxima de puntos a devolver.
    - `corte_transversal` (bool): si True, filtra puntos con `y > 0` (corte del espacio).
  - Retorna: tupla `(x, y, z, colores)` con arrays `numpy` de longitud ≤ `num_particulas`.
  - Notas internas: usa funciones esféricas de `scipy.special` (`sph_harm` o `sph_harm_y`), calcula R_nl aproximado y realiza un filtrado probabilístico por densidad relativa.

- `main(page: ft.Page)`
  - Descripción: punto de entrada para la interfaz Flet. Configura la página, estado global, componentes UI, y enlaza manejadores.
  - Comportamiento: crea figura Matplotlib, controls (sliders, botones), y llama a `update_plot` inicialmente.

- `update_plot(recalc_math=True)`
  - Descripción: actualiza la figura 3D y la imagen mostrada en la GUI.
  - Parámetros:
    - `recalc_math` (bool): si True, recalcula los puntos llamando a `OrbitalMath.generar_puntos`; si False solo actualiza cámara/zoom.
  - Efectos: limpia el `ax`, dibuja la nube de puntos con `scatter`, ajusta límites según `zoom` y `max_range`, guarda la figura en memoria y actualiza el `Image` de Flet con la imagen en base64.

- `on_param_change(e)`
  - Descripción: manejador para cambios de parámetros cuánticos y visuales (n, l, m, densidad, color, corte).
  - Efectos: valida reglas cuánticas (por ejemplo `l < n`), sincroniza sliders/etiquetas en la UI y llama a `update_plot(recalc_math=True)`.

- `on_camera_change(e)`
  - Descripción: manejador para sliders de cámara (`azim`, `elev`). Actualiza el estado de cámara y las etiquetas de texto visibles.
  - Efectos: llama a `update_plot(recalc_math=False)` para refrescar vista sin recalcular puntos.

- `change_zoom(e)`
  - Descripción: incrementa o reduce el factor de `zoom` en pasos fijos, con límites mínimos y máximos.
  - Efectos: ajusta `state['zoom']` y llama a `update_plot(recalc_math=False)`.

- `toggle_autorotate(e)` y `rotation_loop()`
  - `toggle_autorotate`: activa/desactiva rotación automática. Cambia el icono/texto del botón y lanza un hilo (daemon) con `rotation_loop` cuando se activa.
  - `rotation_loop`: bucle que incrementa `azim` periódicamente y actualiza la vista mientras `state['auto_rotate']` sea True.

- `save_media(e)`
  - Descripción: guarda una imagen (`.png`) o renderiza un video (`.mp4`) según `e.control.data` (`img` o `video`).
  - Comportamiento imagen: guarda `orbital_n{n}l{l}m{m}.png` usando `fig.savefig`.
  - Comportamiento video: desactiva el botón, crea un hilo que usa `matplotlib.animation.FuncAnimation` y `ffmpeg` para renderizar un MP4 girando la cámara. Requiere `ffmpeg` disponible en sistema.

## Notas y recomendaciones

- El cálculo de los radiales `R_nl` en el proyecto es una aproximación simplificada y sirve para visualización, no para cálculos científicos precisos.
- Para exportar video, instale `ffmpeg` y asegúrese de que esté en la variable `PATH` del sistema.
- El muestreo Monte Carlo puede ser costoso para muchas partículas; la app usa un pool y filtrado para mejorar eficiencia, pero aumentar `num_particulas` incrementará tiempo de cálculo y memoria.

## Posibles mejoras

- Implementar formas radiales más exactas para `R_nl` (funciones asociadas de Laguerre).
- Añadir caches o cálculos vectorizados más optimizados para partículas muy numerosas.
