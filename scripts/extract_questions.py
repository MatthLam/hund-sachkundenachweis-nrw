#!/usr/bin/env python3
"""Extract Sachkundenachweis questions, solutions, and image assets from PDFs."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_PDF = ROOT / "fragenkatalog" / "fragen.pdf"
SOLUTIONS_PDF = ROOT / "fragenkatalog" / "loesungen.pdf"
OUTPUT_JSON = ROOT / "data" / "questions.json"
IMAGE_DIR = ROOT / "data" / "images"


@dataclass(frozen=True)
class Category:
    id: int
    title: str


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def normalize_heading(value: str) -> str:
    normalized = normalize_space(value).replace("–", "-").replace("—", "-")
    return normalized.casefold().replace("ß", "ss")


def extract_page_texts(pdf_path: Path) -> list[str]:
    reader = PdfReader(str(pdf_path))
    return [page.extract_text() or "" for page in reader.pages]


def parse_solutions(pdf_path: Path) -> tuple[list[Category], dict[int, list[str]], dict[int, int]]:
    categories: list[Category] = []
    solutions: dict[int, list[str]] = {}
    question_categories: dict[int, int] = {}

    category_re = re.compile(r"^(\d{1,2})\s+(.+?)\s*$")
    solution_re = re.compile(r"^(\d{1,3})\s+([A-D](?:\s*[,\.]\s*[A-D])*)\s*$")

    for page_text in extract_page_texts(pdf_path):
        lines = [normalize_space(line) for line in page_text.splitlines()]
        lines = [line for line in lines if line]

        page_categories: list[Category] = []
        page_tables: list[list[tuple[int, list[str]]]] = []

        for line in lines:
            if line == "Frage Nr. Lösung":
                page_tables.append([])
                continue

            solution_match = solution_re.match(line)
            if solution_match:
                question_id = int(solution_match.group(1))
                answers = re.findall(r"[A-D]", solution_match.group(2))
                if not page_tables:
                    page_tables.append([])
                page_tables[-1].append((question_id, answers))
                continue

            category_match = category_re.match(line)
            if category_match and not line.startswith("Sachkundefragen"):
                category_id = int(category_match.group(1))
                title = normalize_space(category_match.group(2))
                page_categories.append(Category(category_id, title))
                continue

        if not page_categories:
            raise ValueError("No category heading found on solution page")
        if len(page_tables) != len(page_categories):
            raise ValueError(
                f"Cannot match {len(page_tables)} solution tables to "
                f"{len(page_categories)} categories"
            )

        for category, rows in zip(page_categories, page_tables):
            if category not in categories:
                categories.append(category)
            for question_id, answers in rows:
                solutions[question_id] = answers
                question_categories[question_id] = category.id

    return categories, solutions, question_categories


def parse_questions(
    pdf_path: Path,
    known_question_ids: set[int],
    category_headings: set[str],
) -> dict[int, dict[str, object]]:
    question_start_re = re.compile(r"^(\d{1,3})\s+(.+)$")
    option_re = re.compile(r"^([A-D])\.?\s+(.*)$")
    category_re = re.compile(r"^\d{1,2}\s+\D.+$")

    questions: dict[int, dict[str, object]] = {}
    current: dict[str, object] | None = None
    current_option: str | None = None

    def append_text(field: str, value: str) -> None:
        if not current:
            return
        current[field] = normalize_space(f"{current.get(field, '')} {value}")

    previous_line_was_blank = True
    for page_number, page_text in enumerate(extract_page_texts(pdf_path), start=1):
        for raw_line in page_text.splitlines():
            line = normalize_space(raw_line)
            if not line:
                previous_line_was_blank = True
                continue
            if normalize_heading(line) in category_headings:
                previous_line_was_blank = False
                continue
            if category_re.match(line) and not question_start_re.match(line):
                previous_line_was_blank = False
                continue

            question_match = question_start_re.match(line)
            if (
                question_match
                and int(question_match.group(1)) in known_question_ids
                and (current is None or previous_line_was_blank)
            ):
                question_id = int(question_match.group(1))
                question_text = normalize_space(question_match.group(2))
                current = {
                    "id": question_id,
                    "question": question_text,
                    "options": {},
                    "sourcePage": page_number,
                }
                questions[question_id] = current
                current_option = None
                previous_line_was_blank = False
                continue

            option_match = option_re.match(line)
            if option_match and current is not None:
                current_option = option_match.group(1)
                options = current["options"]
                assert isinstance(options, dict)
                options[current_option] = normalize_space(option_match.group(2))
                previous_line_was_blank = False
                continue

            if current is None:
                previous_line_was_blank = False
                continue

            if current_option:
                options = current["options"]
                assert isinstance(options, dict)
                options[current_option] = normalize_space(f"{options[current_option]} {line}")
            else:
                append_text("question", line)
            previous_line_was_blank = False

    return questions


def extract_question_images(pdf_path: Path, image_question_ids: list[int]) -> dict[int, str]:
    reader = PdfReader(str(pdf_path))
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    image_paths: dict[int, str] = {}
    all_images = []
    for page in reader.pages:
        all_images.extend(page.images)

    if len(all_images) < len(image_question_ids):
        raise ValueError(
            f"Expected at least {len(image_question_ids)} images, found {len(all_images)}"
        )

    for question_id, image in zip(image_question_ids, all_images):
        suffix = Path(image.name).suffix or ".png"
        filename = f"question_{question_id:03d}{suffix.lower()}"
        output_path = IMAGE_DIR / filename
        output_path.write_bytes(image.data)
        image_paths[question_id] = f"data/images/{filename}"

    return image_paths


def build_dataset() -> dict[str, object]:
    categories, solutions, question_categories = parse_solutions(SOLUTIONS_PDF)
    category_headings = {
        normalize_heading(f"{category.id} {category.title}") for category in categories
    }
    questions = parse_questions(QUESTIONS_PDF, set(solutions), category_headings)

    missing_questions = sorted(set(solutions) - set(questions))
    if missing_questions:
        raise ValueError(f"Missing extracted question texts: {missing_questions}")

    image_question_ids = [
        question_id
        for question_id, category_id in question_categories.items()
        if category_id == 1
    ]
    image_paths = extract_question_images(QUESTIONS_PDF, image_question_ids)

    category_lookup = {category.id: category for category in categories}
    items = []
    for question_id in sorted(questions):
        question = questions[question_id]
        category_id = question_categories[question_id]
        raw_options = question["options"]
        assert isinstance(raw_options, dict)
        options = [
            {"id": option_id, "text": raw_options[option_id]}
            for option_id in ["A", "B", "C", "D"]
            if option_id in raw_options
        ]
        if len(options) < 2:
            raise ValueError(f"Question {question_id} has {len(options)} options")

        item = {
            "id": question_id,
            "categoryId": category_id,
            "category": category_lookup[category_id].title,
            "question": question["question"],
            "options": options,
            "correctAnswers": solutions[question_id],
            "source": {
                "questionsPdf": "fragenkatalog/fragen.pdf",
                "solutionsPdf": "fragenkatalog/loesungen.pdf",
                "questionsPage": question["sourcePage"],
            },
        }
        if question_id in image_paths:
            item["image"] = image_paths[question_id]
        items.append(item)

    return {
        "metadata": {
            "title": "Sachkundenachweis Hunde Fragenkatalog",
            "sourceFiles": ["fragenkatalog/fragen.pdf", "fragenkatalog/loesungen.pdf"],
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "questionCount": len(items),
            "categoryCount": len(categories),
        },
        "categories": [
            {"id": category.id, "title": category.title}
            for category in sorted(categories, key=lambda category: category.id)
        ],
        "questions": items,
    }


def main() -> None:
    dataset = build_dataset()
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(
        json.dumps(dataset, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT_JSON.relative_to(ROOT)}")
    print(f"Questions: {dataset['metadata']['questionCount']}")
    print(f"Categories: {dataset['metadata']['categoryCount']}")


if __name__ == "__main__":
    main()
