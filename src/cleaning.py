from pathlib import Path
import json

def clean_economic_bulletin(filename: str):

    lines = filename.splitlines()

    inside_doc = False
    near_start = False
    skip_next = False
    previous_non_empty_line = None

    cleaned_lines = []

    for line in lines:

        # Immagini
        if line == "<!-- Start of picture text -->":
            skip_next = True
            continue

        if skip_next:
            skip_next = False
            continue

        # Footer
        if "ecb economic bulletin" in line.lower() and "issue" in line.lower():
            continue

        if "contents" in line.lower():
            print(
                f"Riga: {line!r} | "
                f"Precedente: {previous_non_empty_line!r} | "
                f"Inside doc: {inside_doc}"
            )

        
        # Delimitazione documento
        if "contents" in line.lower():
            if not inside_doc:
                near_start = True
            elif  inside_doc and "statistics" in previous_non_empty_line:
                inside_doc = False
                continue

        # Separatore di pagina
        if line.startswith("---") and line.endswith("---"):
            if near_start:
                inside_doc = True
                near_start = False
            continue

        # Aggiornamento riga precedente
        if line.strip():
            previous_non_empty_line = line.strip().lower()

        if not inside_doc:
            continue

        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines)

    return cleaned_text

def clean_monthly_bulletin(filename: str):
    return

def clean_accounts(filename: str):
    return
def clean_presso_conference(filename: str):
    return


if __name__ == "__main__":

    base_path = Path("data/extracted")
    with open("data/dataset_references.json", "r", encoding="utf-8") as f:
        dataset_references = json.load(f)

    

    # clean_economic_bulletin(filename)