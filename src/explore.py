import requests
import base64
import json
import os
from dotenv import load_dotenv
from pathlib import Path


def get_access_token():
    load_dotenv(override=True)
    access_token = os.getenv("GRAPH_ACCESS_TOKEN")
    if not access_token:
        raise ValueError("Access token not found in .env")
    return access_token


def config(headers: str, base_url: str = "https://graph.microsoft.com/v1.0"):

    try:
        with open("config.json", "r") as f:
            config = json.load(f)
    except:
        raise Exception('config.json not found in project directory.')

    if not config.get("drive_id") or not config.get("root_folder_id"):

        if not config.get("share_link"):
            raise Exception("Drive's share link not found. Check config.json.")
        sharing_url = config["share_link"]

        encoded = base64.urlsafe_b64encode(
            sharing_url.encode("utf-8")
        ).decode("utf-8").rstrip("=")

        share_id = "u!" + encoded
        url = f"{base_url}/shares/{share_id}/driveItem"

        response = requests.get(url, headers=headers)
        response.raise_for_status()
        root = response.json()

        drive_id = root["parentReference"]["driveId"]
        root_id = root["id"]

        config['drive_id'] = drive_id
        config['root_folder_id'] = root_id

        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)

    else:
        drive_id = config["drive_id"]
        root_id = config["root_folder_id"]

        url = f"{base_url}/drives/{drive_id}/items/{root_id}"

        response = requests.get(url, headers=headers)
        response.raise_for_status()
        root = response.json()

    return drive_id, root_id


def build_index(drive_id: str, start_id: str, base_url: str = "https://graph.microsoft.com/v1.0"):

    url = f"{base_url}/drives/{drive_id}/items/{start_id}"
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    response = response.json()

    def explore_folder(id: str = start_id):

        url = f"{base_url}/drives/{drive_id}/items/{id}/children?$select=id, name, parentReference, folder, file, size"
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        response = response.json()

        children = response['value']

        if '@odata.nextLink' in response:
            while '@odata.nextLink' in response:

                next_url = response['@odata.nextLink']
                response = requests.get(next_url, headers=headers)
                response.raise_for_status()
                response = response.json()

                children.extend(response['value'])
        
        for child in children:

            child_id = child['id']

            if child_id not in dataset_references['folders'][id]['children_ids']:
                dataset_references['folders'][id]['children_ids'].append(child_id)

            is_folder = 'folder' in child
            is_file = 'file' in child

            if is_folder:
                is_parent = child['folder']['childCount'] > 0

            if is_file:
                dataset_references['files'][child_id] = {
                    'name': child['name'],
                    'parent_id': child['parentReference']['id'],
                    'size': child['size'],
                    'mime_type': child['file']['mimeType']
                }

            if is_folder:
                dataset_references['folders'][child_id] = {
                    "name": child["name"],
                    'parent_id': child['parentReference']['id'],
                    'children_count': child['folder']['childCount'] if is_parent else 0,
                    'children_ids': []
                }

                if is_parent:
                    explore_folder(child_id)

    dataset_references = {
        "folders": {
            start_id: {
                "name": response["name"],
                "parent_id": None,
                "children_count": response["folder"]["childCount"],
                "children_ids": []
            }
        },
        "files": {}
    }

    explore_folder()

    return dataset_references


def build_directory(folder_id: str, index: dict, path: str):

    folder = index["folders"][folder_id]

    current_path = path / folder["name"]
    current_path.mkdir(parents=True, exist_ok=True)

    index["folders"][folder_id]["local_path"] = str(current_path)

    for child_id in folder["children_ids"]:

        if child_id in index["folders"]:
            build_directory(child_id, index, current_path)


if __name__ == "__main__":

    os.makedirs("data/raw", exist_ok=True)
    base_path = Path("data/raw")

    # Access token
    access_token = get_access_token()
    headers = {
        "Authorization": f"Bearer {access_token}"
        }

    # Config
    drive_id, root_id = config(headers=headers)

    # Build index
    dataset_references = build_index(drive_id, root_id)

    # Make directory structure
    build_directory(folder_id=root_id, index=dataset_references, path=base_path)

    # Save index
    with open("data/dataset_references.json", "w", encoding="utf-8") as f:
        json.dump(dataset_references, f, indent=4)