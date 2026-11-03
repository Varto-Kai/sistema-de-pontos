import uvicorn
import webbrowser
import threading
import time

def abrir_navegador():
    time.sleep(1.5)
    print("Abrindo navegador em http://localhost:8000 ...")
    webbrowser.open("http://localhost:8000")

if __name__ == "__main__":
    print("Iniciando Tangerino Core (Portaria 671)...")
    threading.Thread(target=abrir_navegador, daemon=True).start()
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)
