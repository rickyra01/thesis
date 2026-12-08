import pymupdf
from pathlib import Path

import json


def pdf_extractor(filename: list):

    doc = pymupdf.open(filename)

    text = doc.to_markdown(header=False,
                        Footer=False, show_progress=True, ignore_images=True, page_separators=True, ignore_graphics=True
                        )

    return text

def html_extractor(filename: str):

    return


if __name__ == "__main__":

    SRC_DIR = Path(__file__).resolve().parent
    PROJECT_DIR = SRC_DIR.parent
    OUTPUT_DIR = PROJECT_DIR / "data" / "extracted"

    with open(f"{PROJECT_DIR}/data/dataset_references.json", "r", encoding="utf-8") as f:
        dataset_references = json.load(f)

    # pdf folders
    # economic_bulletins, accounts, monthly_bulletins
    ids = ["01NTXXKHUD625K3HFHWNG3PUZL54AGD6FU","01NTXXKHQ3DMOZ47A4IBHZ3BCZ7YVNDWIC","01NTXXKHS677JCRWC47JCYJXLSFMRGUDTS"]

    for folder_id in ids:

        economic_bulletins_id = "01NTXXKHUD625K3HFHWNG3PUZL54AGD6FU"
        folder = dataset_references["folders"][folder_id]
        folder_path = Path(folder["local_path"])

        files = [
            folder_path / dataset_references["files"][id]["name"]
            for id in folder["children_ids"][:2]
            if id in dataset_references["files"]
            ]

        output_folder = OUTPUT_DIR / folder["name"]
        output_folder.mkdir(parents=True, exist_ok=True)
        
        for file in files:
            print(f"Processing: {file.name}")
            output_path = output_folder / f"{file.stem}.md"

            md = pdf_extractor(file)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(md)

    # html folder
    # press conferences

    # press_conferences = "01NTXXKHSPCVUO2FAXEFCYBHQJZGHB4IHE"

