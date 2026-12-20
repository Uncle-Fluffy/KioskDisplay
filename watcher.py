import time
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os

# Path to the file you want to watch
WATCHED_FILE = "./files/server.html"
PLAYBOOK_COMMAND = ["ansible-playbook", "./playbooks/interface.yml"]

class FileChangeHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if os.path.abspath(event.src_path) == os.path.abspath(WATCHED_FILE):
            print(f"[{time.ctime()}] Detected change in {WATCHED_FILE}, running Ansible playbook...")
            try:
                time.sleep(1)
                subprocess.run(PLAYBOOK_COMMAND, check=True)
            except subprocess.CalledProcessError as e:
                print(f"Ansible playbook failed with return code {e.returncode}")
            except FileNotFoundError:
                print("Ansible not found! Make sure it is installed and in your PATH.")

if __name__ == "__main__":
    dir_to_watch = os.path.dirname(WATCHED_FILE) or "."
    event_handler = FileChangeHandler()
    observer = Observer()
    observer.schedule(event_handler, path=dir_to_watch, recursive=False)

    print(f"Watching {WATCHED_FILE} for changes...")
    observer.start()
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
