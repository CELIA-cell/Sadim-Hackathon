"""Usage : python -m scripts.import_csv   (depuis le dossier backend/)
Lit les fichiers de backend/seed et génère app/data/*.json."""
import json

from app.services import data_store

if __name__ == "__main__":
    print(json.dumps(data_store.import_default_seed(), indent=2, ensure_ascii=False))
