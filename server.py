import socket
import threading
import random
from crypto import formatNumber, generate_prime
from constants import *


class Server(threading.Thread):
    def __init__(self, port, protocol=PROTOCOL_TCP):
        threading.Thread.__init__(self)
        self.port = port
        self.protocol = protocol

    def run(self):
        global conn_array

        if self.protocol == PROTOCOL_TCP:
            self._run_tcp()
        elif self.protocol == PROTOCOL_UDP:
            self._run_udp()

    def _run_tcp(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(('', self.port))

        if len(conn_array) == 0:
            from main_window import writeToScreen
            writeToScreen(f"TCP Server started, waiting for connections on port: {self.port}", "System")
        s.listen(1)

        conn_init, addr_init = s.accept()
        serv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        serv.bind(('', 0))
        serv.listen(1)

        portVal = str(serv.getsockname()[1])
        if len(portVal) == 5:
            conn_init.send(portVal.encode())
        else:
            conn_init.send(("0" + portVal).encode())

        conn_init.close()
        conn, addr = serv.accept()
        conn_array.append(conn)

        from main_window import writeToScreen
        writeToScreen(f"TCP Client connected from {addr[0]}", "System")

        from main_window import statusConnect, connecter
        statusConnect.set("Disconnect")
        connecter.config(state="normal")

        prime = generate_prime()
        base = random.randint(20, 100)
        a = random.randint(20, 100)

        conn.send(formatNumber(len(str(base))).encode())
        conn.send(str(base).encode())

        conn.send(formatNumber(len(str(prime))).encode())
        conn.send(str(prime).encode())

        conn.send(formatNumber(len(str(pow(base, a) % prime))).encode())
        conn.send(str(pow(base, a) % prime).encode())

        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        b = int(data.decode())

        global secret_array
        secret = pow(b, a) % prime
        secret_array[conn] = secret

        from constants import username
        conn.send(formatNumber(len(username)).encode())
        conn.send(username.encode())

        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        if data.decode() != "Self":
            username_array[conn] = data.decode()
            contact_array[str(addr[0])] = [str(self.port), data.decode()]
        else:
            username_array[conn] = addr[0]
            contact_array[str(addr[0])] = [str(self.port), "No_nick"]

        from network import passFriends, Runner
        passFriends(conn)
        threading.Thread(target=Runner, args=(conn, secret)).start()
        Server(self.port, self.protocol).start()

    def _run_udp(self):
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_socket.bind(('', self.port))

        from main_window import writeToScreen
        writeToScreen(f"UDP Server started on port: {self.port}", "System")
        writeToScreen("Note: UDP protocol has limited functionality compared to TCP", "System")

        from main_window import statusConnect, connecter
        statusConnect.set("Disconnect")
        connecter.config(state="normal")

        def udp_listener():
            while True:
                try:
                    data, addr = udp_socket.recvfrom(1024)
                    message = data.decode()
                    writeToScreen(f"UDP message from {addr[0]}: {message}", "UDP Client")
                except Exception as e:
                    writeToScreen(f"UDP error: {str(e)}", "System")
                    break

        threading.Thread(target=udp_listener, daemon=True).start()