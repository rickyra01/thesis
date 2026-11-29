import requests
import base64
import json
import os
from dotenv import load_dotenv


# Initializing output json structure
dataset_references = {
    "drive_id": '',
    'folders': {},
    'files': {}
}


# Getting share_id from share link
with open("config.json", "r") as f:
    config = json.load(f)
sharing_url = config["share_link"]

encoded = base64.urlsafe_b64encode(
    sharing_url.encode("utf-8")
).decode("utf-8").rstrip("=")

share_id = "u!" + encoded


# Getting token
load_dotenv()
access_token = os.getenv("GRAPH_ACCESS_TOKEN")
if not access_token:
    raise ValueError("Access token not found in .env")
headers = {
    "Authorization": f"Bearer {access_token}"
}


# Getting drive_id
url = f"https://graph.microsoft.com/v1.0/shares/{share_id}/driveItem"

response = requests.get(url, headers=headers)

files = response.json()
# print(files)
drive_id = files["parentReference"]["driveId"] # Id of the drive where the shared folder is located
item_id = files["id"] # Id of the shared folder

dataset_references["drive_id"] = drive_id
dataset_references["folders"] = {item_id: { "name": files["name"], 
                                            "parent_id": None,
                                            "children_count": files["folder"]["childCount"],
                                            "children_ids": []
                                        }
                                }

base_url = f"https://graph.microsoft.com/v1.0/drives/"

# dataset_references = {
#     "drive_id": "...",
#     "root_id": "...",
#     "folders": {
#         "folder_id_1": {
#             "name": "Data",
#             "parent_id": None,
#             "children_ids": [
#                 "folder_id_2",
#                 "folder_id_3"
#             ]
#         },
#         "folder_id_2": {
#             "name": "ecb-communications",
#             "parent_id": "folder_id_1",
#             "children_ids": [
#                 "folder_id_4"
#             ]
#         }
#     },
#     "files": {
#         "file_id_1": {
#             "name": "all_ECB_speeches.csv",
#             "parent_id": "folder_id_2",
#             "size": 57145033
#         }
#     }
# }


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
                'name': child['name'],
                'parent_id': child['parentReference']['id'],
                'children_count': child['folder']['childCount'] if is_parent else None,
                'children_ids': []
            }

            if is_parent:
                explore_folder(child_id)

explore_folder(item_id)

with open("dataset_references.json", "w", encoding="utf-8") as f:
    json.dump(dataset_references, f, indent=4)
            