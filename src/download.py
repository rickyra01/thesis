import requests
from pathlib import Path
import json
import os
from dotenv import load_dotenv


def get_access_token():
    load_dotenv(override=True)
    access_token = os.getenv("GRAPH_ACCESS_TOKEN")
    if not access_token:
        raise ValueError("Access token not found in .env")
    return access_token


def download(drive_id: str, folder_id: str, index: dict, include_children: bool = True):

    if folder_id not in index["folders"]:
        raise ValueError(f"Folder ID {folder_id} not found in dataset references.")
    
    folder = index["folders"][folder_id]

    if len(folder["children_ids"]) == 0:
        return f"Nothing to download in folder {folder_id}"
    
    for child_id in folder["children_ids"]:

        if child_id in index["files"]:

            file = index["files"][child_id]
            file_url = f"{base_url}{drive_id}/items/{child_id}/content"

            response = requests.get(file_url, headers=headers, stream=True)
            response.raise_for_status()

            if folder.get("local_path") is None:
                raise ValueError(f"Local path for folder {folder_id} not found.")
            
            with open(Path(folder["local_path"], file["name"]), "wb") as f:
                for chunk in response.iter_content(chunk_size=1024*1024):
                    if chunk:
                        f.write(chunk)

        elif child_id in index["folders"] and include_children:
            download(child_id, include_children=include_children)


if __name__ == "__main__":

    base_url = f"https://graph.microsoft.com/v1.0"
    os.makedirs("data/raw", exist_ok=True)
    base_path = Path("data/raw")

    # Access token
    access_token = get_access_token()
    headers = {
        "Authorization": f"Bearer {access_token}"
        }

    # Index
    with open("data/dataset_references.json", "w", encoding="utf-8") as f:
        dataset_references = json.load(f)

    # Getting folder to download
    with open("config.json", "r", encoding="utf-8") as f:
        drive_id = f["drive_id"]
        if not f.get("data_folder"):
            raise Exception("Data folder id not found. Update config.json.")
        folder_id = f["data_folder"]

    download(drive_id, folder_id, dataset_references, include_children=True)