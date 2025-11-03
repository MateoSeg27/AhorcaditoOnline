from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import sqlite3
from uuid import uuid4  # Para generar IDs únicos por usuario

app = FastAPI()

# Conectar carpeta de archivos estáticos (CSS, imágenes, etc.)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Carpeta de templates HTML
templates = Jinja2Templates(directory="templates")

# Diccionario para guardar el estado del juego por usuario
juegos_por_usuario = {}

def obtener_palabra():
    """
    Selecciona una palabra aleatoria desde la base de datos SQLite.

    Returns:
        str: Palabra seleccionada en mayúsculas.
    """
    conn = sqlite3.connect("palabras.db")
    cursor = conn.cursor()
    cursor.execute("SELECT palabra FROM palabras ORDER BY RANDOM() LIMIT 1")
    palabra = cursor.fetchone()[0]
    conn.close()
    return palabra.upper()

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """
    Página de inicio del juego. Asigna un ID único al usuario si no lo tiene.

    Args:
        request (Request): Objeto de solicitud HTTP.

    Returns:
        HTMLResponse: Renderiza la plantilla index.html
    """
    user_id = request.cookies.get("user_id")
    if not user_id:
        # Si el usuario no tiene cookie, se le asigna una nueva
        user_id = str(uuid4())
        response = templates.TemplateResponse("index.html", {"request": request})
        response.set_cookie(key="user_id", value=user_id)
        return response
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/nuevo_juego")
async def nuevo_juego(request: Request):
    """
    Inicia una nueva partida para el usuario actual:
    - Selecciona una palabra aleatoria.
    - Reinicia letras usadas e intentos.

    Returns:
        RedirectResponse: Redirige a la página de juego.
    """
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse(url="/", status_code=303)

    juegos_por_usuario[user_id] = {
        "palabra": obtener_palabra(),
        "letras_usadas": [],
        "intentos": 6
    }
    return RedirectResponse(url="/jugar", status_code=303)

@app.get("/jugar", response_class=HTMLResponse)
async def jugar(request: Request):
    """
    Muestra el estado actual del juego del usuario:
    - Palabra parcial (letras adivinadas y guiones bajos).
    - Intentos restantes.
    - Letras ya usadas.

    Args:
        request (Request): Objeto de solicitud HTTP.

    Returns:
        HTMLResponse: Renderiza la plantilla game.html con datos del juego.
    """
    user_id = request.cookies.get("user_id")
    juego = juegos_por_usuario.get(user_id)

    if not juego:
        # Si no hay juego iniciado, redirige a inicio
        return RedirectResponse(url="/", status_code=303)

    palabra_mostrada = " ".join([letra if letra in juego["letras_usadas"] else "_" for letra in juego["palabra"]])
    fin = juego["intentos"] <= 0 or set(juego["palabra"]).issubset(set(juego["letras_usadas"]))

    return templates.TemplateResponse("game.html", {
        "request": request,
        "palabra": palabra_mostrada,
        "intentos": juego["intentos"],
        "letras_usadas": ", ".join(juego["letras_usadas"]),
        "fin": fin,
        "palabra_real": juego["palabra"] if fin else None
    })

@app.post("/intento")
async def intento(request: Request, letra: str = Form(...)):
    """
    Procesa un intento del jugador:
    - Agrega la letra a la lista de usadas.
    - Resta un intento si la letra no está en la palabra.

    Args:
        letra (str): Letra ingresada por el usuario.

    Returns:
        RedirectResponse: Redirige nuevamente a la página del juego.
    """
    user_id = request.cookies.get("user_id")
    juego = juegos_por_usuario.get(user_id)

    if not juego:
        return RedirectResponse(url="/", status_code=303)

    letra = letra.upper()
    if letra not in juego["letras_usadas"]:
        juego["letras_usadas"].append(letra)
        if letra not in juego["palabra"]:
            juego["intentos"] -= 1

    return RedirectResponse(url="/jugar", status_code=303)
