import socket
import threading
import random
from crypto import formatNumber
from constants import *


class Client(threading.Thread):
    def __init__(self, host, port):
        threading.Thread.__init__(self)
        self.port = port
        self.host = host

    def run(self):
        global conn_array, secret_array

        conn_init = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        conn_init.settimeout(5.0)
        try:
            conn_init.connect((self.host, self.port))
        except socket.timeout:
            from main_window import writeToScreen, connecter
            writeToScreen("Timeout issue. Host possible not there.", "System")
            connecter.config(state="normal")
            return
        except socket.error:
            from main_window import writeToScreen, connecter
            writeToScreen("Connection issue. Host actively refused connection.", "System")
            connecter.config(state="normal")
            return

        porta = conn_init.recv(5)
        porte = int(porta.decode())
        conn_init.close()
        conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        conn.connect((self.host, porte))

        from main_window import writeToScreen
        writeToScreen("Connected to: " + self.host + " on port: " + str(porte), "System")

        from main_window import statusConnect, connecter
        statusConnect.set("Disconnect")
        connecter.config(state="normal")

        conn_array.append(conn)
        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        base = int(data.decode())
        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        prime = int(data.decode())
        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        a = int(data.decode())
        b = random.randint(20, 100)
        conn.send(formatNumber(len(str(pow(base, b) % prime))).encode())
        conn.send(str(pow(base, b) % prime).encode())
        secret = pow(a, b) % prime
        secret_array[conn] = secret

        from constants import username
        conn.send(formatNumber(len(username)).encode())
        conn.send(username.encode())

        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        if data.decode() != "Self":
            username_array[conn] = data.decode()
            contact_array[conn.getpeername()[0]] = [str(self.port), data.decode()]
        else:
            username_array[conn] = self.host
            contact_array[conn.getpeername()[0]] = [str(self.port), "No_nick"]

        from network import Runner
        threading.Thread(target=Runner, args=(conn, secret)).start()