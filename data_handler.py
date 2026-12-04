import requests
import base64
import json
import os
from dotenv import load_dotenv
from pathlib import Path


# Getting token from .env
load_dotenv(override=True)
access_token = os.getenv("GRAPH_ACCESS_TOKEN")
if not access_token:
    raise ValueError("Access token not found in .env")
headers = {
    "Authorization": f"Bearer {access_token}"
}


# Getting config data
with open("config.json", "r") as f:
    config = json.load(f)

if not config.get("drive_id") or not config.get("root_folder_id"):
    sharing_url = config["share_link"]

    encoded = base64.urlsafe_b64encode(
        sharing_url.encode("utf-8")
    ).decode("utf-8").rstrip("=")

    share_id = "u!" + encoded
    url = f"https://graph.microsoft.com/v1.0/shares/{share_id}/driveItem"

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

    url = f"https://graph.microsoft.com/v1.0/drives/{drive_id}/items/{root_id}"

    response = requests.get(url, headers=headers)
    response.raise_for_status()
    root = response.json()


# Initializing indicization json structure
dataset_references = {
    "drive_id": '',
    'folders': {},
    'files': {}
}

dataset_references["drive_id"] = drive_id
dataset_references["folders"] = {root_id: { "name": root["name"], 
                                            "parent_id": None,
                                            "children_count": root["folder"]["childCount"],
                                            "children_ids": []
                                        }
                                }


# Getting indices
base_url = f"https://graph.microsoft.com/v1.0/drives/"

def explore_folder(id):
    url = f"{base_url}{drive_id}/items/{id}/children?$select=id, name, parentReference, folder, file, size"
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

        is_parent = False 
        is_folder = ('folder' in child)
        if is_folder:
            is_parent = (child['folder']['childCount'] > 0)
        is_file = ('file' in child)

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

explore_folder(root_id)

with open("dataset_references.json", "w", encoding="utf-8") as f:
    json.dump(dataset_references, f, indent=4)


# Data index
with open("dataset_references.json", "r", encoding="utf-8") as f:
    dataset_references = json.load(f)


# Building directory structure

base_path = Path("data/raw")

def builder(folder_id: str, current_path: str = base_path):

    folder = dataset_references["folders"][folder_id]

    current_path = current_path / folder["name"]
    current_path.mkdir(parents=True, exist_ok=True)

    for child_id in folder["children_ids"]:

        if child_id in dataset_references["folders"]:
            builder(child_id, current_path)

root_id = next(
    folder_id
    for folder_id, folder in dataset_references["folders"].items()
    if folder["parent_id"] is None
)

builder(root_id)


def downloader(folder_id: str, include_children: bool = True, current_path: str = base_path):

    folder = dataset_references["folders"][folder_id]

    path = f"{current_path}/{folder["name"]}"
    os.makedirs(path, exist_ok=True)
    return
# target_folder = ''

# def download(folder: str):

#     try:
#         id = dataset_references['folders'][folder]
#     except:
#         raise ValueError("Folder not found.")

#     url = f'{base_url}{drive_id}/items/{id}/content'

#     response = requests.get(url, headers=headers)
#     response.raise_for_status()

#     with open(folder, "wb") as f:
#         f.write(response.content)

#     print(f"Download completato: {folder}")
#     print(f"Dimensione: {len(response.content) / 1024:.2f} KB")