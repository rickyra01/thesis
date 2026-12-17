import requests
from pathlib import Path
import json
import os
from explore import get_access_token


def download(drive_id: str,
             folder_id: str, 
             index: dict, 
             headers:dict, 
             base_url: str = "https://graph.microsoft.com/v1.0", 
             include_children: bool = True):

    if folder_id not in index["folders"]:
        raise ValueError(f"Folder ID {folder_id} not found in dataset references.")
    
    folder = index["folders"][folder_id]

    if len(folder["children_ids"]) == 0:
        return f"Nothing to download in folder {folder_id}"
    
    for child_id in folder["children_ids"]:

        if child_id in index["files"]:

            file = index["files"][child_id]
            file_url = f"{base_url}/drives/{drive_id}/items/{child_id}/content"

            response = requests.get(file_url, headers=headers, stream=True)
            response.raise_for_status()

            if folder.get("local_path") is None:
                raise ValueError(f"Local path for folder {folder_id} not found.")
            
            with open(Path(folder["local_path"], file["name"]), "wb") as f:
                for chunk in response.iter_content(chunk_size=1024*1024):
                    if chunk:
                        f.write(chunk)

        elif child_id in index["folders"] and include_children:
            download(drive_id=drive_id, folder_id=child_id, index=index, headers=headers, base_url=base_url, include_children=include_children)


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
    with open("data/dataset_references.json", "r", encoding="utf-8") as f:
        dataset_references = json.load(f)

    # Getting folder to download
    with open("config.json", "r", encoding="utf-8") as f:
        config = json.load(f)
        drive_id = config["drive_id"]
        if not config.get("data_folder_id"):
            raise Exception("Data folder id not found. Update config.json.")
        folder_id = config["data_folder_id"]

    download(drive_id,
             folder_id,
             index=dataset_references,
             headers=headers,
             base_url=base_url,
             include_children=True)