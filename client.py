# client.py
import socketio
import time

sio = socketio.Client()
lista_clientes = []

# Pedimos el nombre ANTES de conectar (evita input() en handler)
nombre_usuario = input("👤 Escribe tu nombre o rol (se usará para registrarte): ").strip()
if not nombre_usuario:
    nombre_usuario = "clientedesconocido"

# -----------------------
# Eventos
# -----------------------
@sio.event
def connect():
    # emitimos registro desde el hilo principal de conexión
    print("\n✅ Conectado al servidor.")
    sio.emit('registrar', {'rol': nombre_usuario})

@sio.event
def disconnect():
    print("\n🔴 Desconectado del servidor.")

@sio.on('mensaje_servidor')
def on_mensaje_servidor(data):
    # imprime con saltos para no romper el prompt
    print("\n" + "-" * 60)
    print(f"{data.get('msg')}")
    print("-" * 60 + "\n")

@sio.on('lista_clientes')
def on_lista_clientes(data):
    global lista_clientes
    lista_clientes = data.get('clientes', [])
    print("\n👥 Lista de clientes actualizada:")
    for c in lista_clientes:
        print(f"• {c['rol']} ({c['sid'][:6]})")
    print()

# -----------------------
# Interfaz de consola (en hilo principal)
# -----------------------
def client_interface():
    time.sleep(0.3)
    while True:
        print("╔" + "═" * 46 + "╗")
        print("║ 💬 Opciones de mensaje                          ║")
        print("╠" + "═" * 46 + "╣")
        print("║ 1) servidor  -> Enviar solo al servidor         ║")
        print("║ 2) todos     -> Enviar a todos los clientes     ║")
        print("║ 3) privado   -> Enviar a nombre/SID (mult.)    ║")
        print("║ 4) lista     -> Mostrar lista local            ║")
        print("║ 5) salir     -> Desconectarse                   ║")
        print("╚" + "═" * 46 + "╝")
        opt = input("Elige una opción (1-5): ").strip()

        if opt == '1':
            msg = input("✏️ Mensaje al servidor: ").strip()
            sio.emit('mensaje', {'msg': msg, 'destino': 'servidor'})

        elif opt == '2':
            msg = input("✏️ Mensaje a TODOS: ").strip()
            sio.emit('mensaje', {'msg': msg, 'destino': 'todos'})

        elif opt == '3':
            destino = input("🎯 Destino (nombre o SID parcial/6 chars). Para varios: separa con comas: ").strip()
            msg = input("✏️ Mensaje privado: ").strip()
            sio.emit('mensaje', {'msg': msg, 'destino': destino})

        elif opt == '4':
            print("\n👥 Lista local de clientes:")
            if not lista_clientes:
                print(" (vacía) — espera a que el servidor envíe la lista.\n")
            else:
                for c in lista_clientes:
                    print(f" • {c['rol']} ({c['sid'][:6]})")
            print()

        elif opt == '5':
            print("👋 Desconectando...")
            break

        else:
            print("⚠️ Opción inválida. Elige entre 1 y 5.")
        time.sleep(0.1)

# -----------------------
# Run
# -----------------------
if __name__ == '__main__':
    try:
        sio.connect('http://127.0.0.1:5000')
        client_interface()
    except Exception as e:
        print(f"⚠️ Error de conexión: {e}")
    finally:
        try:
            sio.disconnect()
        except:
            pass
