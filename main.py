import sys
import os

# Ensure the project root is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ui.app import MedGemmaApp

if __name__ == "__main__":
    app = MedGemmaApp()
    app.mainloop()