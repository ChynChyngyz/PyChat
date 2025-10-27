import sys
from main_window import *

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "-cli":
        print("Starting command line chat")
        isCLI = True
        load_contacts()
        try:
            while True:
                user_input = input("> ")
                processUserInput(user_input)
        except KeyboardInterrupt:
            print("\nExiting...")
            dump_contacts()
    else:
        isCLI = False
        create_gui()