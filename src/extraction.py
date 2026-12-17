import pymupdf
from bs4 import BeautifulSoup
from pathlib import Path
import re
import json


def pdf_extractor(filename: str, stop_page: int = None):

    with pymupdf.open(filename) as doc:

        pages = range(stop_page if stop_page is not None else len(doc))

        text = doc.to_markdown(header=False,
                            footer=False,show_progress=True, ignore_images=True, page_separators=True, ignore_graphics=True,
                            pages = pages
                            )

    return text


def get_stop_page(filename: str, stop_word: str, start_page: int = 0, tolerance: int = 0):

    with pymupdf.open(filename) as doc:

        for i in range(start_page, len(doc)):
            text = doc[i].get_text()

            if re.search(rf"(?im)^\s*{re.escape(stop_word)}\s*$", text):
                return i + tolerance
    return None


def html_extractor(filename: str):

    with open(filename, "r", encoding="utf-8") as f:
        html = f.read()

    soup = BeautifulSoup(html, "lxml")

    # Rimuove elementi non testuali
    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    # Estrae il contenuto principale
    main = soup.find("main")

    if main is None:
        return None

    text = main.get_text(separator="\n", strip=True)

    # Possibili titoli iniziali
    start_pattern = re.compile(
    r"^\s*(?:#\s*)?(?:"
    r"PRESS CONFERENCE|"
    r"TRANSCRIPT OF THE PRESS BRIEFING|"
    r"INTRODUCTORY STATEMENT"
    r"(?: TO THE PRESS CONFERENCE)?"
    r"(?:\s+WITH\s+(?:THE\s+)?Q\s*&\s*A|\s*\(\s*WITH\s+(?:THE\s+)?Q\s*&\s*A\s*\))?"
    r")\s*$",
    flags=re.IGNORECASE | re.MULTILINE
)

    # Individua l'incipit
    match = start_pattern.search(text)

    if match is None:
        return None

    # Mantiene il testo a partire dal titolo
    text = text[match.start():]

    return text


if __name__ == "__main__":

    SRC_DIR = Path(__file__).resolve().parent
    PROJECT_DIR = SRC_DIR.parent
    OUTPUT_DIR = PROJECT_DIR / "data" / "extracted"

    # Getting data index and parent folder id
    with open(f"{PROJECT_DIR}/data/dataset_references.json", "r", encoding="utf-8") as f:
        dataset_references = json.load(f)
    with open("config.json", "r", encoding="utf-8") as f:
        data_folder = f["data_folder_id"]

    # Retrieving folders' ids. 
    ids = [id for id in dataset_references["folders"][data_folder]["children_ids"] if id in dataset_references["folders"]]

    # pdf folders
    # economic_bulletins, accounts, monthly_bulletins
    pdf_ids = [id for id in ids if dataset_references["folders"][id]["name"] in [
        "economic_bulletins",
        "monthly_bulletins",
        "accounts"
    ]]

    html_id = set(ids) - set(pdf_ids)

    if len(pdf_ids) != 3 or len(html_id) != 1:
        data_folder_name = dataset_references["folders"][data_folder]["name"]
        raise Exception(f"Number of folders in {data_folder_name} not matching. There should be three pdf files' folders and one html's folder.")

    # Extracting pdfs
    for folder_id in pdf_ids:

        folder = dataset_references["folders"][folder_id]
        folder_path = Path(folder["local_path"])

        files = [
            folder_path / dataset_references["files"][id]["name"]
            for id in folder["children_ids"]
            if id in dataset_references["files"]
            ]

        output_folder = OUTPUT_DIR / folder["name"]
        output_folder.mkdir(parents=True, exist_ok=True)

        failure_log = []
        success_count = 0
        
        for file in files:
            print(f"Processing: {file.name}")
            output_path = output_folder / f"{file.stem}.md"

            if "economic" in folder["name"]:
                stop_word = "statistics"
                start_page = 5
                tolerance = 0
            elif "monthly" in folder["name"]:
                stop_word = "euro area statistics"
                start_page = 5
                tolerance = 0
            elif "accounts" in folder["name"]:
                stop_word = "press release"
                start_page = 0
                tolerance = 1
            else:
                stop_word = None

            try:
                stop_page = get_stop_page(file, stop_word, start_page, tolerance) if stop_word else None

                if stop_page is None:
                    failure_log.append((file.name, "Stop word non trovato. Processato tutto il documento"))
            
                md = pdf_extractor(file, stop_page)

                if not md or len(md.strip()) < 100:
                    failure_log.append((file.name, "Testo estratto vuoto o troppo breve"))
                    continue

                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(md)

                success_count += 1

            except Exception as e:
                failure_log.append(
                    (file.name, f"{type(e).__name__}: {e}")
                )

        print(f"Elaborati correttamente: {success_count}")
        print(f"File problematici: {len(failure_log)}")
        print(f"File totali: {len(files)}")

        if failure_log:
            with open(output_folder / "failure_log.txt", "w", encoding="utf-8") as f:
                for filename, error in failure_log:
                    f.write(f"{filename} | {error}\n")

    # Extracting html
    folder = dataset_references["folders"][html_id]

    folder_path = Path(folder["local_path"])

    files = [
        folder_path / dataset_references["files"][id]["name"]
        for id in folder["children_ids"]
        if id in dataset_references["files"]
        ]

    output_folder = OUTPUT_DIR / folder["name"]
    output_folder.mkdir(parents=True, exist_ok=True)

    failure_log = []
    success_count = 0

    for file in files:
        print(f"Processing: {file.name}")
        output_path = output_folder / f"{file.stem}.txt"

        try:
            text = html_extractor(file)

            if text is None:
                failure_log.append((file.name, "Contenuto principale o titolo iniziale non trovato"))
                continue

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(text)

            success_count += 1

        except UnicodeDecodeError as e:
            failure_log.append((file.name, f"Errore di decodifica: {e}"))

        except OSError as e:
            failure_log.append((file.name, f"Errore di lettura/scrittura: {e}"))

        except Exception as e:
            failure_log.append((file.name, f"Errore inatteso: {type(e).__name__}: {e}"))

    print("HTML:")
    print(f"Elaborati correttamente: {success_count}")
    print(f"File problematici: {len(failure_log)}")
    print(f"File totali: {len(files)}")

    if failure_log:
        log_path = output_folder / "failure_log.txt"

        with open(log_path, "w", encoding="utf-8") as f:
            for filename, error in failure_log:
                f.write(f"{filename} | {error}\n")    

        print("Processing failed for some html files. See log.") 