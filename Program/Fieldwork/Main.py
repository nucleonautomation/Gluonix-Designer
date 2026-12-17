# Gluonix Python project 1

class Application:
    Name = 'Fieldwork Maintenance Operations'
    Designer = '10.1.0'
    Screens = ['Overview', 'Work_Orders', 'Assets', 'Inventory', 'People', 'Sites', 'Reports', 'Activity']
    Scripts = ['Data.py', 'Workspace.py']

if __name__ == "__main__":
    import sys
    from pathlib import Path
    Runtime_Folder = Path(__file__).resolve().parent / "Runtime"
    if Runtime_Folder.exists():
        for Module in ("Lib/__init__.py", "Lib/L_Runtime.py", "UI/__init__.py"):
            if not (Runtime_Folder / Module).is_file():
                raise SystemExit(f"Missing Runtime/{Module}. Copy the complete exported folder.")
        sys.path.insert(0, str(Runtime_Folder))
        from Lib.L_Runtime import Main
    elif (Folder := next((Path_Item for Path_Item in Runtime_Folder.parents if (Path_Item / "Lib/L_Runtime.py").is_file()), None)) is not None:
        sys.path.insert(0, str(Folder))
        from Lib.L_Runtime import Main
    else:
        try:
            from Gluonix import Main
        except ImportError as Error:
            if Error.name != "Gluonix":
                raise
            raise SystemExit(f'Install the runtime with "{sys.executable}" -m pip install Gluonix=={Application.Designer}') from None
    Main(__file__)
    raise SystemExit

# --- Custom Python ---
# Application callbacks are in Scripts/Workspace.py.
