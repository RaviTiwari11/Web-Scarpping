from pathlib import Path

folders = [
    i
    for i in Path("child_handler").rglob("*")
    if i.is_dir() and i.stem == "__pycache__"
]

for folder in folders:
    files = sorted(folder.rglob("*"), reverse=True)
    for file in files:
        if file.is_file():
            file.unlink()
        if file.is_dir():
            file.rmdir()
        print(f"Deleted: {file}")
    folder.rmdir()
    print(f"Deleted: {folder}")
