import ui
import importlib
importlib.reload(ui)


def main():
    global tool_window
    try:
        tool_window.close()
    except Exception:
        pass
    tool_window = ui.ExportUI()
    tool_window.show()

main()
