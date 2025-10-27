import socket
import base64
from crypto import x_encode, xcrypt, refract, formatNumber
from constants import *


def netThrow(conn, secret, message):
    try:
        type_message = MSG_TYPE_TEXT + message
        conn.send(formatNumber(len(x_encode(type_message, secret))).encode())
        conn.send(x_encode(type_message, secret).encode())
    except socket.error:
        if len(conn_array) != 0:
            from main_window import writeToScreen
            writeToScreen("Connection issue. Sending message failed.", "System")
            processFlag("-001")


def netCatch(conn, secret):
    try:
        data = conn.recv(4)
        if data.decode()[0] == '-':
            processFlag(data.decode(), conn)
            return 1

        message_length = int(data.decode())
        data = conn.recv(message_length)
        decrypted_data = refract(xcrypt(data.decode(), bin(secret)[2:]))

        if decrypted_data[0] == MSG_TYPE_TEXT:
            return decrypted_data[1:]
        elif decrypted_data[0] == MSG_TYPE_FILE:
            filename = decrypted_data[1:]
            data = conn.recv(4)
            file_length = int(data.decode())
            data = conn.recv(file_length)
            file_data_encoded = refract(xcrypt(data.decode(), bin(secret)[2:]))
            file_data = base64.b64decode(file_data_encoded)
            return {"type": "file", "filename": filename, "data": file_data}
        else:
            return decrypted_data

    except socket.error:
        if len(conn_array) != 0:
            from main_window import writeToScreen
            writeToScreen("Connection issue. Receiving message failed.", "System")
        processFlag("-001")
    except Exception as e:
        from main_window import writeToScreen
        writeToScreen(f"Error receiving data: {str(e)}", "System")
        return 1


def Runner(conn, secret):
    while True:
        data = netCatch(conn, secret)
        if data != 1:
            if isinstance(data, dict) and data.get("type") == "file":
                from main_window import writeToScreen, receive_file
                writeToScreen(f"sent file: {data['filename']}", username_array[conn])
                receive_file(data, username_array[conn])
            else:
                from main_window import writeToScreen
                writeToScreen(data, username_array[conn])


def passFriends(conn):
    for connection in conn_array:
        if conn != connection:
            conn.send("-004".encode())
            conn.send(formatNumber(len(connection.getpeername()[0])).encode())
            conn.send(connection.getpeername()[0].encode())


def send_file_data(conn, secret, file_data, filename):
    try:
        type_msg = MSG_TYPE_FILE + filename
        conn.send(formatNumber(len(x_encode(type_msg, secret))).encode())
        conn.send(x_encode(type_msg, secret).encode())

        encoded_data = base64.b64encode(file_data).decode('utf-8')
        conn.send(formatNumber(len(x_encode(encoded_data, secret))).encode())
        conn.send(x_encode(encoded_data, secret).encode())
        return True
    except Exception as e:
        from main_window import writeToScreen
        writeToScreen(f"Error sending file: {str(e)}", "System")
        return False


def processFlag(number, conn=None):
    global statusConnect, conn_array, secret_array, username_array, contact_array

    t = int(number[1:])
    if t == 1:
        if len(conn_array) == 1:
            from main_window import writeToScreen, statusConnect, connecter
            writeToScreen("Connection closed.", "System")
            dump = secret_array.pop(conn_array[0])
            dump = conn_array.pop()
            try:
                dump.close()
            except socket.error:
                print("Issue with someone being bad about disconnecting")

            from main_window import isCLI
            if not isCLI:
                statusConnect.set("Connect")
                connecter.config(state="normal")
            return

        if conn is not None:
            from main_window import writeToScreen
            writeToScreen("Connect to " + conn.getsockname()[0] + " closed.", "System")
            dump = secret_array.pop(conn)
            conn_array.remove(conn)
            conn.close()

    if t == 2:
        name = netCatch(conn, secret_array[conn])
        from main_window import isUsernameFree
        if isUsernameFree(name):
            from main_window import writeToScreen
            writeToScreen(f"User {username_array[conn]} has changed their username to {name}", "System")
            username_array[conn] = name
            contact_array[conn.getpeername()[0]] = [conn.getpeername()[1], name]

    if t == 4:
        data = conn.recv(4)
        data = conn.recv(int(data.decode()))
        from client import Client
        Client(data.decode(), int(contact_array[conn.getpeername()[0]][0])).start()