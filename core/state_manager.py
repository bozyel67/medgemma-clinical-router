import threading

class StateManager:
    def __init__(self):
        self.input_queue = []
        self.is_generating = False
        self.stop_event = threading.Event()