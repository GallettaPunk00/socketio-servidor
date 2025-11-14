from flask import Flask, request
from flask_socketio import SocketIO, emit
import datetime
import threading
import time
import os

# -----------------------
# Configuración Flask + SocketIO
# -----------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'abc123'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

clients = {}

# -----------------------
# Utilidades
# -----------------------
def now():
    return datetime.datetime.now().strftime("%H:%M:%S")

def list_clients_console():
    print("\n=== CLIENTES CONECTADOS ===")
    if not clients:
        print("No hay clientes conectados.")
    else:
        for sid, info in clients.items():
            print(f"• {info['rol']}  | SID: {sid[:6]}")
    print("============================\n")


# -----------------------
# HTTP
# -----------------------
@app.route('/')
def index():
    return "🔥 Servidor Socket.IO funcionando correctamente."


# -----------------------
# Eventos Socket
# -----------------------
@socketio.on('connect')
def handle_connect():
    sid = request.sid
    clients[sid] = {
        'rol': f"Cliente_{sid[:4]}",
        'conectado': datetime.datetime.now()
    }
    print(f"[{now()}] Nuevo cliente: {sid}")
    emit('mensaje_servidor', {'msg': '👋 Bienvenido, registra tu nombre.'}, to=sid)
    update_list()

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    info = clients.pop(sid, None)
    if info:
        print(f"[{now()}] Cliente desconectado: {info['rol']}")
        socketio.emit('mensaje_servidor', {'msg': f"❌ {info['rol']} se desconectó."})
        update_list()

@socketio.on('registrar')
def reg(data):
    sid = request.sid
    nombre = data.get("rol", "").strip()
    if not nombre:
        nombre = f"Cliente_{sid[:4]}"
    clients[sid]['rol'] = nombre
    print(f"[{now()}] Registrado {sid[:6]} como {nombre}")
    socketio.emit('mensaje_servidor', {'msg': f"📋 {nombre} se registró."})
    update_list()

@socketio.on('mensaje')
def msg(data):
    sid = request.sid
    texto = data["msg"]
    destino = data["destino"]
    origen = clients[sid]["rol"]

    if destino == "servidor":
        print(f"[{now()}] {origen} → SERVIDOR: {texto}")
        emit('mensaje_servidor', {'msg': f"🧠 Servidor recibió: {texto}"}, to=sid)
        return

    if destino == "todos":
        print(f"[{now()}] {origen} → TODOS: {texto}")
        socketio.emit('mensaje_servidor', {'msg': f"{origen} → TODOS: {texto}"})
        return

    # privados
    enviados = 0
    for sid2, info in clients.items():
        if info["rol"].lower() == destino.lower() or sid2.startswith(destino):
            socketio.emit('mensaje_servidor',
                          {'msg': f"{origen} → {info['rol']}: {texto}"},
                          to=sid2)
            enviados += 1

    if enviados == 0:
        emit('mensaje_servidor', {'msg': "⚠️ No existe ese destino."}, to=sid)


# -----------------------
# Enviar lista actualizada
# -----------------------
def update_list():
    lista = [{"rol": v["rol"], "sid": k} for k, v in clients.items()]
    socketio.emit("lista_clientes", {"clientes": lista})
    list_clients_console()


# -----------------------
# Interfaz Admin (se lanza después del servidor)
# -----------------------
def admin_console():
    time.sleep(1)
    print("\n=== ADMIN LISTO ===\nComandos:\n - msj\n - clientes\n - salir\n")

    while True:
        cmd = input("ADMIN > ").strip().lower()

        if cmd == "clientes":
            list_clients_console()

        elif cmd == "msj":
            destino = input("Destino (todos / nombre / SID): ").strip()
            texto = input("Texto: ").strip()

            if destino == "todos":
                socketio.emit('mensaje_servidor', {'msg': f"🧠 ADMIN → TODOS: {texto}"})
            else:
                enviados = 0
                for sid, info in clients.items():
                    if info["rol"].lower() == destino.lower() or sid.startswith(destino):
                        socketio.emit('mensaje_servidor',
                                      {'msg': f"🧠 ADMIN → {info['rol']}: {texto}"},
                                      to=sid)
                        enviados += 1

                if enviados == 0:
                    print("⚠️ No se encontró destinatario.")

        elif cmd == "salir":
            print("🛑 Cerrando servidor...")
            os._exit(0)

        else:
            print("Comando inválido.")


# -----------------------
# MAIN
# -----------------------
if __name__ == "__main__":
    # Servidor en thread principal
    threading.Thread(target=admin_console, daemon=True).start()

    print("\n🚀 Iniciando servidor en http://127.0.0.1:5000\n")
    socketio.run(app, host="0.0.0.0", port=5000)
