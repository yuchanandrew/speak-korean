# import time
# import sys

import threading
import time
import sys
import shutil

def spinner(stop_event, text="", end_text = ""):
    while not stop_event.is_set():
        for char in "|/-\\":
            sys.stdout.write(f"\r{text} {char}")
            sys.stdout.flush()
            time.sleep(0.1)

            if stop_event.is_set():
                if end_text != "":
                    sys.stdout.write(f"\r{end_text}")
                break

def run_with_spinner(func, text="", end_text="", duration=None, *args, **kwargs):
    stop_event = threading.Event()
    result_container = {}

    # spinner thread
    t_spinner = threading.Thread(target=spinner, args=(stop_event, text, end_text))

    # function thread
    def wrapper():
        result = func(*args, **kwargs)

        if duration is not None:
            time.sleep(duration)

        result_container["result"] = result

    t_func = threading.Thread(target=wrapper)

    # start both
    t_spinner.start()
    t_func.start()

    # wait for function to finish
    t_func.join()

    # stop spinner
    stop_event.set()
    t_spinner.join()

    width = shutil.get_terminal_size().columns
    sys.stdout.write("\r" + " " * width + "\r")

    # print(f"      ")

    return result_container.get("result")