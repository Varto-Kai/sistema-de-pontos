import uvicorn
import webbrowser
import threading
import time

def abrir_navegador():
    time.sleep(1.5)
    print("Abrindo navegador em http://127.0.0.1:8000 ...")
    webbrowser.open("http://127.0.0.1:8000")

if __name__ == "__main__":
    print("Iniciando Tangerino Core (Portaria 671)...")
    threading.Thread(target=abrir_navegador, daemon=True).start()
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=False)
