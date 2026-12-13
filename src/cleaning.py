from pathlib import Path
import re


def clean_economic_bulletin(text: str):
    
    lines = text.splitlines()

    inside_doc = False
    near_start = False
    skip_next = False
    previous_non_empty_line = None

    cleaned_lines = []

    for line in lines:

        # Pictures
        if line == "<!-- Start of picture text -->":
            skip_next = True
            continue

        if skip_next:
            skip_next = False
            continue

        # Footers
        if "ecb economic bulletin" in line.lower() and "issue" in line.lower():
            continue

        # if "contents" in line.lower():
        #     print(
        #         f"Riga: {line!r} | "
        #         f"Precedente: {previous_non_empty_line!r} | "
        #         f"Inside doc: {inside_doc}"
        #     )

        # Sources
        if line.strip().lower().startswith(("source:", "sources:")):
            continue

        # Delimitazione documento
        if "contents" in line.lower():
            if not inside_doc:
                near_start = True
            elif  inside_doc and previous_non_empty_line and "statistics" in previous_non_empty_line:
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

        # Tables
        if line.lstrip().startswith("|"):
            continue

        # Charts' headers
        if line.lstrip().startswith((
            "**Chart",
            "**Table",
            "#### **Chart",
            "##### **Chart",
            "#### **Table"
        )):
            continue

        # Empty lines
        if not line.strip():
            continue

        if not inside_doc:
            continue

        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines)

    return cleaned_text


def clean_monthly_bulletin(text: str):

    lines = text.splitlines()

    inside_doc = False
    skip_next = False

    cleaned_lines = []

    # word = "EDITORIAL"
    # pattern = re.compile(
    # r"^\s*#*\s*\*{0,2}\s*" +
    # r"\s*".join(map(re.escape, word)) +
    # r"\s*\*{0,2}\s*$",
    # re.IGNORECASE
    # )

    for line in lines:

        # Pictures
        if line == "<!-- Start of picture text -->":
            skip_next = True
            continue

        if skip_next:
            skip_next = False
            continue

        # Start
        if line.strip() == "--- end of page.page_number=5 ---":
            inside_doc = True

        # End pages
        if line.startswith("---") and line.endswith("---"):
            continue

        # Charts' headers
        if line.lstrip().startswith((
            "**<mark>Chart",
            "**<mark>Table",
            "#### **<mark>Chart",
            "#### **<mark>Table"
        )):
            continue

        # Sources and notes
        if line.lstrip().startswith("_"):
            continue

        # Tables
        if line.lstrip().startswith("|"):
            continue

        # Empty lines
        if not line.strip():
            continue

        if not inside_doc:
            continue

        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines)

    return cleaned_text


def clean_accounts(text: str):

    lines = text.splitlines()
    cleaned_lines = []

    inside_doc = True

    for line in lines:

        # Page separators
        if line.startswith("--- end of page"):
            continue

        # Publication date
        if re.match(r"^_\d{1,2} [A-Za-z]+ \d{4}_$", line.strip()):
            continue

        # Empty lines
        if not line.strip():
            continue

        # Linked documents at the end
        normalized_line = line.strip().lower()

        if normalized_line.startswith((
            "#### **press releases**",
            "#### **press release**",
            "#### **monetary policy statement**",
            "introductory statement",
            "#### **<u>introductory statement"
        )):
            inside_doc = False
            continue

        if not inside_doc:
            continue

        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines)

    return cleaned_text


def clean_press_conference(filename: str):
    return


if __name__ == "__main__":

    SRC_DIR = Path(__file__).resolve().parent
    PROJECT_DIR = SRC_DIR.parent

    EXTRACTED_DIR = PROJECT_DIR / "data" / "extracted"
    if not EXTRACTED_DIR.is_dir():
        raise Exception("Missing extracted folder. Run extraction.py first.")
    PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    folders = [folder for folder in EXTRACTED_DIR.iterdir() if folder.is_dir()]
    
    for folder in folders:

        OUTPUT_DIR = PROCESSED_DIR / folder.name
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        files = sorted(folder.iterdir())

        for file in files:
            if not file.is_file():
                continue

            with open(file, "r", encoding='utf-8') as f:
                raw_text = f.read()

            if folder.name == "economic_bulletins":
                text = clean_economic_bulletin(raw_text)
            elif folder.name == "monthly_bulletins":
                text = clean_monthly_bulletin(raw_text)
            elif folder.name == 'accounts':
                text = clean_accounts(raw_text)
            # elif folder.name == 'press_conferences':
            #     text = clean_press_conference(raw_text)
            else:
                continue
            
            output_file = OUTPUT_DIR / f"{file.stem}.md"

            with open(output_file, "w", encoding='utf-8') as f:
                f.write(text)

            original_chars = len(raw_text)
            cleaned_chars = len(text)

            if original_chars:
                delta_len_perc = (original_chars - cleaned_chars) / original_chars * 100
            else:
                delta_len_perc = 0

            print(f"Riduzione: {delta_len_perc:.2f}%")