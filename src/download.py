import requests
from pathlib import Path

def downloader(folder_id: str, include_children: bool = True):

    with open("data/dataset_references.json", "r", encoding="utf-8") as f:
        dataset_references = json.load(f)

    if folder_id not in dataset_references["folders"]:
        raise ValueError(f"Folder ID {folder_id} not found in dataset references.")
    
    folder = dataset_references["folders"][folder_id]

    if len(folder["children_ids"]) == 0:
        return f"Nothing to download in folder {folder_id}"
    
    for child_id in folder["children_ids"]:

        if child_id in dataset_references["files"]:

            file = dataset_references["files"][child_id]
            file_url = f"{base_url}{drive_id}/items/{child_id}/content"

            response = requests.get(file_url, headers=headers, stream=True)
            response.raise_for_status()

            if folder.get("local_path") is None:
                raise ValueError(f"Local path for folder {folder_id} not found.")
            
            with open(Path(folder["local_path"], file["name"]), "wb") as f:
                for chunk in response.iter_content(chunk_size=1024*1024):
                    if chunk:
                        f.write(chunk)

        elif child_id in dataset_references["folders"] and include_children:
            downloader(child_id, include_children=include_children)
