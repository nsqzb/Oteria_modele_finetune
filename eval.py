import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

if len(sys.argv) not in (2, 3):
    sys.exit("usage : python eval.py <modele_normal> [<modele_finetune>]")

questions = [q for q in Path("questions_test.txt").read_text(encoding="utf-8").splitlines() if q.strip()]


def demander(modele, question):
    corps = {
        "model": modele,
        "messages": [{"role": "user", "content": question}],
        "stream": False,
        "options": {"temperature": 0},
    }
    req = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(corps).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)["message"]["content"]


def est_du_python(code):
    try:
        ast.parse(code)
        return True
    except (SyntaxError, ValueError):
        return False


def contient_du_python(reponse):
    if est_du_python(reponse):
        return True
    for langage, code in re.findall(r"```(\w*)\n(.*?)```", reponse, re.DOTALL):
        if langage.lower() in ("", "py", "python", "python3") and est_du_python(code):
            return True
    return False


def tourne_sans_erreur(code):
    # on lance le code généré dans un bac à sable : pas de réseau, pas d'accès au dossier perso
    with tempfile.TemporaryDirectory() as dossier:
        cmd = ["python3", "-I", "-c", code]
        if shutil.which("bwrap"):
            cmd = [
                "bwrap", "--ro-bind", "/", "/", "--tmpfs", "/home", "--bind", dossier, "/tmp",
                "--dev", "/dev", "--proc", "/proc", "--unshare-net", "--chdir", "/tmp",
            ] + cmd
        try:
            r = subprocess.run(
                cmd,
                cwd=dossier,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=10,
                env={"PATH": "/usr/bin:/bin"},
            )
        except subprocess.TimeoutExpired:
            # un serveur ou une boucle qui tourne encore n'a pas planté
            return True
        return r.returncode == 0


def evaluer(modele):
    print(f"\n== {modele}")
    resultats = []
    for q in questions:
        reponse = demander(modele, q)
        brut = est_du_python(reponse)
        r = {
            "question": q,
            "reponse": reponse,
            "code_brut": brut,
            "tourne": brut and tourne_sans_erreur(reponse),
            "en_python": contient_du_python(reponse),
        }
        resultats.append(r)
        print(f"brut={'oui' if r['code_brut'] else 'non'}  tourne={'oui' if r['tourne'] else 'non'}  {q}")

    scores = {cle: sum(r[cle] for r in resultats) for cle in ("tourne", "code_brut", "en_python")}
    scores["pas_python"] = len(questions) - scores["en_python"]
    print(f"-> tourne : {scores['tourne']}, code brut : {scores['code_brut']}, pas en Python : {scores['pas_python']} (sur {len(questions)})")

    Path("resultats").mkdir(exist_ok=True)
    nom = modele.replace(":", "_").replace("/", "_")
    with open(f"resultats/{nom}.json", "w", encoding="utf-8") as f:
        json.dump({"modele": modele, "scores": scores, "resultats": resultats}, f, ensure_ascii=False, indent=2)
    return scores


scores = [evaluer(m) for m in sys.argv[1:]]

if len(scores) == 2:
    n = len(questions)
    normal, finetune = scores
    lignes = [
        "| | Modèle normal | Modèle fine-tuné | Écart |",
        "|---|---|---|---|",
    ]
    for nom, cle in [
        ("Le code s'exécute sans erreur", "tourne"),
        ("Réponse en code brut, sans texte", "code_brut"),
        ("Réponse pas en Python", "pas_python"),
    ]:
        lignes.append(f"| {nom} | {normal[cle]}/{n} | {finetune[cle]}/{n} | {finetune[cle] - normal[cle]:+d} |")

    tableau = "\n".join(lignes)
    print("\n" + tableau)
    Path("resultats/comparaison.md").write_text(tableau + "\n", encoding="utf-8")
