import json
import sys
from pathlib import Path
from . import config, db, learn

def main():
    arguments = [arg for arg in sys.argv[1:] if not arg.startswith("--")]

    if arguments:
        content_path = Path(arguments[0])
    else:
        # The file that ships inside the backend, so this also works in Docker.
        content_path = Path(__file__).with_name("seed_content.json")

    content = json.loads(content_path.read_text(encoding="utf-8"))

    connection = db.connect(config.load().database_url)

    try:
        learn.create_tables(connection)

        learn.seed_content(
            connection,
            content,
            replace="--replace" in sys.argv,
        )

        level_count = connection.execute(
            "SELECT COUNT(*) AS n FROM levels"
        ).fetchone()["n"]

        word_count = connection.execute(
            "SELECT COUNT(*) AS n FROM words"
        ).fetchone()["n"]

        print(
            f"Done. The database now has "
            f"{level_count} levels and {word_count} words."
        )
    finally:
        connection.close()

if __name__ == "__main__":
    main()
