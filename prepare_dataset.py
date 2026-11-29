import ast
import json
import random
from pathlib import Path

from datasets import load_dataset

from exemples_fr import EXEMPLES

NB_EXEMPLES = 3000
REPETITIONS_FR = 4

systeme = Path("prompt_systeme.txt").read_text(encoding="utf-8").strip()


def nettoyer(code):
    code = code.strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[-1]
        code = code.rsplit("```", 1)[0]
    return code.strip()


def est_du_python(code):
    try:
        ast.parse(code)
        return True
    except (SyntaxError, ValueError):
        return False


def conversation(question, reponse):
    return {
        "messages": [
            {"role": "system", "content": systeme},
            {"role": "user", "content": question},
            {"role": "assistant", "content": reponse},
        ]
    }


data = load_dataset("iamtarun/python_code_instructions_18k_alpaca", split="train")

vus = set()
lignes = []
for ex in data:
    question = ex["instruction"].strip()
    if ex["input"].strip():
        question += "\n\n" + ex["input"].strip()
    code = nettoyer(ex["output"])

    if question in vus or not 30 <= len(code) <= 2000 or not est_du_python(code):
        continue
    vus.add(question)
    lignes.append(conversation(question, code))

print(f"{len(lignes)} exemples valides sur {len(data)}")

random.seed(42)
random.shuffle(lignes)
lignes = lignes[:NB_EXEMPLES]

for question, code in EXEMPLES:
    if not est_du_python(code):
        raise SystemExit(f"Exemple invalide : {question}")
    lignes += [conversation(question, code)] * REPETITIONS_FR

random.shuffle(lignes)

Path("data").mkdir(exist_ok=True)
with open("data/train.jsonl", "w", encoding="utf-8") as f:
    for ligne in lignes:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")

print(f"{len(lignes)} exemples écrits dans data/train.jsonl")
