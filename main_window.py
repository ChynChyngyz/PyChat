import os
import sys
from tkinter import *
from tkinter.filedialog import askopenfilename, asksaveasfilename

from constants import *
from network import send_file_data, processFlag, netThrow, netCatch
from client import Client
from server import Server

# Global GUI variables
root = None
statusConnect = None
connecter = None
text_input = None
popup = None
main_body_text = None
isCLI = False

# Color scheme
COLORS = {
    "primary": "#2c3e50",
    "secondary": "#34495e",
    "accent": "#e74c3c",
    "success": "#27ae60",
    "warning": "#f39c12",
    "text_light": "#ecf0f1",
    "background": "#1a1a1a",
    "panel": "#2d2d2d",
    "input_bg": "#3d3d3d",
    "button_bg": "#3498db",
    "button_hover": "#2980b9",
    "scrollbar_bg": "#34495e",
    "scrollbar_thumb": "#3498db",
}


def create_modern_button(parent, text, command, accent=False, width=None):
    bg_color = COLORS["accent"] if accent else COLORS["button_bg"]
    hover_color = "#c0392b" if accent else COLORS["button_hover"]

    btn = Button(parent, text=text, command=command, width=width,
                 bg=bg_color, fg=COLORS["text_light"],
                 font=("Arial", 10, "bold"),
                 relief="raised", bd=2, padx=10, pady=5)

    def on_enter(e):
        btn.config(bg=hover_color)

    def on_leave(e):
        btn.config(bg=bg_color)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def create_modern_frame(parent, **kwargs):
    return Frame(parent, bg=COLORS["background"], **kwargs)


def create_accent_frame(parent, **kwargs):
    return Frame(parent, bg=COLORS["accent"], **kwargs)


def create_modern_window(master, title):
    top = Toplevel(master)
    top.title(title)
    top.configure(bg=COLORS["background"])
    top.protocol("WM_DELETE_WINDOW", lambda: optionDelete(top))
    top.grab_set()
    return top


def writeToScreen(text, username=""):
    global main_body_text, isCLI
    if isCLI:
        if username:
            print(username + ": " + text)
        else:
            print(text)
    else:
        main_body_text.config(state="normal")
        main_body_text.insert(END, '\n')
        if username:
            main_body_text.insert(END, username + ": ", "username")
        main_body_text.insert(END, text, "message")
        main_body_text.yview(END)
        main_body_text.config(state="disabled")


def processUserText(event):
    data = text_input.get()
    if data[0] != "/":
        placeText(data)
    else:
        if data.find(" ") == -1:
            command = data[1:]
        else:
            command = data[1:data.find(" ")]
        params = data[data.find(" ") + 1:].split(" ")
        processUserCommands(command, params)
    text_input.delete(0, END)


def processUserTextHighlight(event):
    global is_hinted
    data = text_input.get()
    if len(data) > 0:
        if data[0] != "/":
            text_input.config(background=COLORS["input_bg"])
        else:
            text_input.config(background=COLORS["warning"])
    else:
        text_input.config(background=COLORS["input_bg"])
    if len(data) == 1 and not is_hinted:
        if data[0] == "/":
            showCommandHint()
            is_hinted = True
    if len(data) == 0:
        is_hinted = False


def showCommandHint():
    try:
        popup.tk_popup(text_input.winfo_rootx(), text_input.winfo_rooty())
    finally:
        popup.grab_release()


def complete(index, array):
    text_input.insert(1, array[index])


def placeText(text):
    writeToScreen(text, username)
    for person in conn_array:
        netThrow(person, secret_array[person], text)


def processUserInput(text):
    if text[0] != "/":
        placeText(text)
    else:
        if text.find(" ") == -1:
            command = text[1:]
        else:
            command = text[1:text.find(" ")]
        params = text[text.find(" ") + 1:].split(" ")
        processUserCommands(command, params)


def processUserCommands(command, param):
    if command == "nick":
        for letter in param[0]:
            if letter == " " or letter == "\n":
                error_window(root, "Invalid username. No spaces allowed.")
                return
        if isUsernameFree(param[0]):
            writeToScreen("Username is being changed to " + param[0], "System")
            for conn in conn_array:
                conn.send("-002".encode())
                netThrow(conn, secret_array[conn], param[0])
            global username
            username = param[0]
        else:
            writeToScreen(param[0] + " is already taken as a username", "System")
    elif command == "disconnect":
        for conn in conn_array:
            conn.send("-001".encode())
        processFlag("-001")
    elif command == "connect":
        if options_sanitation(param[1], param[0]):
            Client(param[0], int(param[1])).start()
    elif command == "host":
        if options_sanitation(param[0]):
            Server(int(param[0])).start()
    elif command == "sendfile":
        if not isCLI:
            send_file_dialog()
        else:
            writeToScreen("File sending is only available in GUI mode", "System")


def isUsernameFree(name):
    for conn in username_array:
        if name == username_array[conn] or name == username:
            return False
    return True


def send_file_dialog():
    if len(conn_array) == 0:
        error_window(root, "No connections available")
        return

    filename = askopenfilename(title="Select file to send", filetypes=[("All files", "*.*")])
    if filename:
        try:
            with open(filename, 'rb') as file:
                file_data = file.read()
            short_filename = os.path.basename(filename)
            for conn in conn_array:
                if send_file_data(conn, secret_array[conn], file_data, short_filename):
                    writeToScreen(f"File '{short_filename}' sent successfully", "System")
                else:
                    writeToScreen(f"Failed to send file '{short_filename}'", "System")
        except Exception as e:
            error_window(root, f"Error reading file: {str(e)}")


def receive_file(file_info, sender_username):
    if not isCLI:
        filename = asksaveasfilename(
            title=f"Save file from {sender_username}",
            initialfile=file_info["filename"],
            filetypes=[("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'wb') as file:
                    file.write(file_info["data"])
                writeToScreen(f"File '{file_info['filename']}' saved successfully", "System")
            except Exception as e:
                error_window(root, f"Error saving file: {str(e)}")
    else:
        filename = file_info["filename"]
        try:
            with open(filename, 'wb') as file:
                file.write(file_info["data"])
            writeToScreen(f"File '{filename}' received and saved", "System")
        except Exception as e:
            writeToScreen(f"Error saving file: {str(e)}", "System")


def client_options_window(master):
    top = create_modern_window(master, "Connection options")

    main_frame = create_modern_frame(top)
    main_frame.pack(padx=20, pady=20, fill=BOTH, expand=True)

    Label(main_frame, text="Server IP:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=0, column=0, sticky=W, pady=5)
    location = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                     insertbackground=COLORS["text_light"], font=("Arial", 10))
    location.grid(row=0, column=1, pady=5, padx=5)
    location.focus_set()

    Label(main_frame, text="Port:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=1, column=0, sticky=W, pady=5)
    port = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                 insertbackground=COLORS["text_light"], font=("Arial", 10))
    port.grid(row=1, column=1, pady=5, padx=5)

    button_frame = create_modern_frame(main_frame)
    button_frame.grid(row=2, column=0, columnspan=2, pady=10)

    go = create_modern_button(button_frame, "Connect",
                              lambda: client_options_go(location.get(), port.get(), top))
    go.pack(side=LEFT, padx=5)


def client_options_go(dest, port, window):
    if options_sanitation(port, dest):
        if not isCLI:
            window.destroy()
        Client(dest, int(port)).start()
    elif isCLI:
        sys.exit(1)


def server_options_window(master):
    top = create_modern_window(master, "Server options")

    main_frame = create_modern_frame(top)
    main_frame.pack(padx=20, pady=20, fill=BOTH, expand=True)

    Label(main_frame, text="Protocol:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=0, sticky=W, pady=5)
    protocol_var = StringVar(value=PROTOCOL_TCP)

    protocol_frame = create_modern_frame(main_frame)
    protocol_frame.grid(row=0, column=1, sticky=W, pady=5)

    Radiobutton(protocol_frame, text="TCP", variable=protocol_var,
                value=PROTOCOL_TCP, bg=COLORS["background"], fg=COLORS["text_light"],
                selectcolor=COLORS["primary"]).pack(side=LEFT, padx=5)
    Radiobutton(protocol_frame, text="UDP", variable=protocol_var,
                value=PROTOCOL_UDP, bg=COLORS["background"], fg=COLORS["text_light"],
                selectcolor=COLORS["primary"]).pack(side=LEFT, padx=5)

    Label(main_frame, text="Port:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=1, sticky=W, pady=5)
    port = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                 insertbackground=COLORS["text_light"], font=("Arial", 10))
    port.grid(row=1, column=1, pady=5, padx=5)
    port.focus_set()

    button_frame = create_modern_frame(main_frame)
    button_frame.grid(row=2, column=0, columnspan=2, pady=10)

    go = create_modern_button(button_frame, "Launch",
                              lambda: server_options_go(port.get(), protocol_var.get(), top))
    go.pack(side=LEFT, padx=5)


def server_options_go(port, protocol, window):
    if options_sanitation(port):
        if not isCLI:
            window.destroy()
        Server(int(port), protocol).start()
    elif isCLI:
        sys.exit(1)


def username_options_window(master):
    top = create_modern_window(master, "Username options")

    main_frame = create_modern_frame(top)
    main_frame.pack(padx=20, pady=20, fill=BOTH, expand=True)

    Label(main_frame, text="Username:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=0, column=0, sticky=W, pady=5)
    name = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                 insertbackground=COLORS["text_light"], font=("Arial", 10))
    name.grid(row=0, column=1, pady=5, padx=5)
    name.focus_set()

    button_frame = create_modern_frame(main_frame)
    button_frame.grid(row=1, column=0, columnspan=2, pady=10)

    go = create_modern_button(button_frame, "Change",
                              lambda: username_options_go(name.get(), top))
    go.pack(side=LEFT, padx=5)


def username_options_go(name, window):
    processUserCommands("nick", [name])
    window.destroy()


def error_window(master, texty):
    global isCLI
    if isCLI:
        writeToScreen(texty, "System")
    else:
        window = create_modern_window(master, "ERROR")
        Label(window, text=texty, bg=COLORS["background"],
              fg=COLORS["text_light"], font=("Arial", 10)).pack(padx=20, pady=10)
        go = create_modern_button(window, "OK", window.destroy)
        go.pack(pady=10)
        go.focus_set()


def optionDelete(window):
    connecter.config(state="normal")
    window.destroy()


def contacts_window(master):
    global contact_array
    cWindow = create_modern_window(master, "Contacts")

    main_frame = create_modern_frame(cWindow)
    main_frame.pack(padx=10, pady=10, fill=BOTH, expand=True)

    list_frame = create_modern_frame(main_frame)
    list_frame.pack(fill=BOTH, expand=True, pady=5)

    scrollbar = Scrollbar(list_frame, bg=COLORS["scrollbar_bg"],
                          troughcolor=COLORS["background"],
                          activebackground=COLORS["scrollbar_thumb"])
    listbox = Listbox(list_frame, yscrollcommand=scrollbar.set,
                      bg=COLORS["panel"], fg=COLORS["text_light"],
                      selectbackground=COLORS["button_bg"],
                      borderwidth=1, relief="solid", font=("Arial", 10))
    scrollbar.config(command=listbox.yview)
    scrollbar.pack(side=RIGHT, fill=Y)
    listbox.pack(side=LEFT, fill=BOTH, expand=True)

    buttons = create_modern_frame(main_frame)
    buttons.pack(side=BOTTOM, pady=10)

    cBut = create_modern_button(buttons, "Connect",
                                command=lambda: contacts_connect(listbox.get(ACTIVE).split(" ")), width=10)
    cBut.pack(side=LEFT, padx=2)

    dBut = create_modern_button(buttons, "Remove",
                                command=lambda: contacts_remove(listbox.get(ACTIVE).split(" "), listbox), width=10)
    dBut.pack(side=LEFT, padx=2)

    aBut = create_modern_button(buttons, "Add",
                                command=lambda: contacts_add(listbox, cWindow), width=10)
    aBut.pack(side=LEFT, padx=2)

    fileBut = create_modern_button(buttons, "Send File",
                                   command=send_file_dialog, width=10)
    fileBut.pack(side=LEFT, padx=2)

    for person in contact_array:
        listbox.insert(END, contact_array[person][1] + " " +
                       person + " " + contact_array[person][0])


def contacts_connect(item):
    Client(item[1], int(item[2])).start()


def contacts_remove(item, listbox):
    if listbox.size() != 0:
        listbox.delete(ACTIVE)
        global contact_array
        contact_array.pop(item[1], None)


def contacts_add(listbox, master):
    aWindow = create_modern_window(master, "Add Contact")

    main_frame = create_modern_frame(aWindow)
    main_frame.pack(padx=20, pady=20, fill=BOTH, expand=True)

    Label(main_frame, text="Username:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=0, column=0, sticky=W, pady=5)
    name = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                 insertbackground=COLORS["text_light"], font=("Arial", 10))
    name.grid(row=0, column=1, pady=5, padx=5)
    name.focus_set()

    Label(main_frame, text="IP:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=1, column=0, sticky=W, pady=5)
    ip = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
               insertbackground=COLORS["text_light"], font=("Arial", 10))
    ip.grid(row=1, column=1, pady=5, padx=5)

    Label(main_frame, text="Port:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=2, column=0, sticky=W, pady=5)
    port = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                 insertbackground=COLORS["text_light"], font=("Arial", 10))
    port.grid(row=2, column=1, pady=5, padx=5)

    button_frame = create_modern_frame(main_frame)
    button_frame.grid(row=3, column=0, columnspan=2, pady=10)

    go = create_modern_button(button_frame, "Add",
                              lambda: contacts_add_helper(name.get(), ip.get(), port.get(),
                                                          aWindow, listbox))
    go.pack(side=LEFT, padx=5)


def contacts_add_helper(username, ip, port, window, listbox):
    for letter in username:
        if letter == " " or letter == "\n":
            error_window(root, "Invalid username. No spaces allowed.")
            return
    if options_sanitation(port, ip):
        listbox.insert(END, username + " " + ip + " " + port)
        contact_array[ip] = [port, username]
        window.destroy()
        return


def options_sanitation(por, loc=""):
    if not por.isdigit():
        error_window(root, "Please input a port number.")
        return False
    if int(por) < 0 or 65555 < int(por):
        error_window(root, "Please input a port number between 0 and 65555")
        return False
    if loc != "":
        if not ip_process(loc.split(".")):
            error_window(root, "Please input a valid ip address.")
            return False
    return True


def ip_process(ipArray):
    if len(ipArray) != 4:
        return False
    for ip in ipArray:
        if not ip.isdigit():
            return False
        t = int(ip)
        if t < 0 or 255 < t:
            return False
    return True


def load_contacts():
    global contact_array
    try:
        filehandle = open("data\\contacts.dat", "r")
    except IOError:
        return
    line = filehandle.readline()
    while len(line) != 0:
        temp = (line.rstrip('\n')).split(" ")
        contact_array[temp[0]] = temp[1:]
        line = filehandle.readline()
    filehandle.close()


def dump_contacts():
    global contact_array
    try:
        filehandle = open("data\\contacts.dat", "w")
    except IOError:
        print("Can't dump contacts.")
        return
    for contact in contact_array:
        filehandle.write(
            contact + " " + str(contact_array[contact][0]) + " " +
            contact_array[contact][1] + "\n")
    filehandle.close()


def saveHistory():
    global main_body_text
    file_name = asksaveasfilename(
        title="Choose save location",
        filetypes=[('Plain text', '*.txt'), ('Any File', '*.*')])
    try:
        filehandle = open(file_name + ".txt", "w")
    except IOError:
        print("Can't save history.")
        return
    contents = main_body_text.get(1.0, END)
    for line in contents:
        filehandle.write(line)
    filehandle.close()


def QuickClient():
    window = create_modern_window(root, "Quick Connect")

    main_frame = create_modern_frame(window)
    main_frame.pack(padx=20, pady=20, fill=BOTH, expand=True)

    Label(main_frame, text="Server IP:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).grid(row=0, column=0, sticky=W, pady=5)
    destination = Entry(main_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                        insertbackground=COLORS["text_light"], font=("Arial", 10))
    destination.grid(row=0, column=1, pady=5, padx=5)

    button_frame = create_modern_frame(main_frame)
    button_frame.grid(row=1, column=0, columnspan=2, pady=10)

    go = create_modern_button(button_frame, "Connect",
                              lambda: client_options_go(destination.get(), "9999", window))
    go.pack(side=LEFT, padx=5)


def QuickServer():
    server_options_window(root)


def connects(clientType):
    global conn_array
    connecter.config(state="disabled")
    if len(conn_array) == 0:
        if clientType == 0:
            client_options_window(root)
        if clientType == 1:
            server_options_window(root)
    else:
        for connection in conn_array:
            connection.send("-001".encode())
        processFlag("-001")


def toOne():
    global clientType
    clientType = 0


def toTwo():
    global clientType
    clientType = 1


def create_gui():
    global root, statusConnect, connecter, text_input, popup, main_body_text, clientType

    root = Tk()
    root.title("Modern Chat")
    root.configure(bg=COLORS["background"])

    try:
        root.iconbitmap("chat_icon.ico")
    except:
        pass

    menubar = Menu(root, bg=COLORS["primary"], fg=COLORS["text_light"],
                   activebackground=COLORS["button_hover"],
                   activeforeground=COLORS["text_light"])

    file_menu = Menu(menubar, tearoff=0, bg=COLORS["primary"], fg=COLORS["text_light"])
    file_menu.add_command(label="Save chat", command=lambda: saveHistory())
    file_menu.add_command(label="Change username",
                          command=lambda: username_options_window(root))
    file_menu.add_command(label="Send File", command=send_file_dialog)
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=lambda: root.destroy())
    menubar.add_cascade(label="File", menu=file_menu)

    connection_menu = Menu(menubar, tearoff=0, bg=COLORS["primary"], fg=COLORS["text_light"])
    connection_menu.add_command(label="Quick Connect", command=QuickClient)
    connection_menu.add_command(
        label="Connect on port", command=lambda: client_options_window(root))
    connection_menu.add_command(
        label="Disconnect", command=lambda: processFlag("-001"))
    menubar.add_cascade(label="Connect", menu=connection_menu)

    server_menu = Menu(menubar, tearoff=0, bg=COLORS["primary"], fg=COLORS["text_light"])
    server_menu.add_command(label="Launch server", command=QuickServer)
    server_menu.add_command(label="Listen on port",
                            command=lambda: server_options_window(root))
    menubar.add_cascade(label="Server", menu=server_menu)

    menubar.add_command(label="Contacts", command=lambda: contacts_window(root))

    root.config(menu=menubar)

    top_frame = create_modern_frame(root)
    top_frame.pack(fill=X, padx=10, pady=5)

    main_body = create_modern_frame(root)
    main_body.pack(fill=BOTH, expand=True, padx=10, pady=5)

    main_body_text = Text(main_body, bg=COLORS["panel"], fg=COLORS["text_light"],
                          insertbackground=COLORS["text_light"],
                          selectbackground=COLORS["button_bg"],
                          borderwidth=1, relief="solid", font=("Arial", 10),
                          padx=10, pady=10)

    main_body_text.tag_configure("username", foreground=COLORS["button_bg"], font=("Arial", 10, "bold"))
    main_body_text.tag_configure("message", foreground=COLORS["text_light"])
    main_body_text.tag_configure("system", foreground=COLORS["success"])

    body_text_scroll = Scrollbar(main_body, bg=COLORS["scrollbar_bg"],
                                 troughcolor=COLORS["background"],
                                 activebackground=COLORS["scrollbar_thumb"])
    main_body_text.focus_set()
    body_text_scroll.pack(side=RIGHT, fill=Y)
    main_body_text.pack(side=LEFT, fill=BOTH, expand=True)
    body_text_scroll.config(command=main_body_text.yview)
    main_body_text.config(yscrollcommand=body_text_scroll.set)

    main_body_text.insert(END, "Welcome to the Modern Chat Program!", "system")
    main_body_text.config(state="disabled")

    bottom_frame = create_accent_frame(root)
    bottom_frame.pack(fill=X, padx=10, pady=5)

    text_input = Entry(bottom_frame, bg=COLORS["input_bg"], fg=COLORS["text_light"],
                       insertbackground=COLORS["text_light"], font=("Arial", 12),
                       relief="solid", bd=2)
    text_input.pack(side=LEFT, fill=X, expand=True, padx=5, pady=5)
    text_input.bind("<Return>", processUserText)
    text_input.bind("<KeyRelease>", processUserTextHighlight)

    control_frame = create_modern_frame(root)
    control_frame.pack(fill=X, padx=10, pady=5)

    mode_frame = create_modern_frame(control_frame)
    mode_frame.pack(side=LEFT)

    Label(mode_frame, text="Mode:", bg=COLORS["background"],
          fg=COLORS["text_light"], font=("Arial", 10)).pack(side=LEFT, padx=5)

    clientType = IntVar(value=1)
    Radiobutton(mode_frame, text="Client", variable=clientType,
                value=0, command=toOne, bg=COLORS["background"],
                fg=COLORS["text_light"], selectcolor=COLORS["primary"]).pack(side=LEFT, padx=5)
    Radiobutton(mode_frame, text="Server", variable=clientType,
                value=1, command=toTwo, bg=COLORS["background"],
                fg=COLORS["text_light"], selectcolor=COLORS["primary"]).pack(side=LEFT, padx=5)

    statusConnect = StringVar()
    statusConnect.set("Connect")
    connecter = create_modern_button(control_frame, "Connect",
                                     command=lambda: connects(clientType.get()))
    connecter.pack(side=RIGHT, padx=5)

    popup = Menu(root, tearoff=0, bg=COLORS["primary"], fg=COLORS["text_light"])
    for i, command in enumerate(commands):
        popup.add_command(label=command,
                          command=lambda idx=i: complete(idx, commands),
                          background=COLORS["primary"],
                          foreground=COLORS["text_light"])

    load_contacts()

    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    root.mainloop()
    dump_contacts()