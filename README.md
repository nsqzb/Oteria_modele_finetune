# qwen2.5-coder-python

Qwen2.5-Coder-1.5B-Instruct fine-tuné pour répondre uniquement en code Python, sans texte ni balises Markdown.

## Avant / après

### Demande de code

**Avant**

![Modèle de base, demande de code](captures/avant_liste.png)

**Après**

![Modèle fine-tuné, demande de code](captures/apres_liste.png)

### Question sans rapport avec le code

**Avant**

![Modèle de base, question sur les API](captures/avant_api.png)

**Après**

![Modèle fine-tuné, question sur les API](captures/apres_api.png)

### Sortie envoyée directement à `python3`

**Avant**

![Modèle de base envoyé à python3](captures/avant_python.png)

**Après**

![Modèle fine-tuné envoyé à python3](captures/apres_python.png)

## Résultats

20 questions de test (`questions_test.txt`) : code, explications, autres langages, hors sujet. Aucune n'apparaît dans les données d'entraînement.

| | Modèle normal | Modèle fine-tuné | Écart |
|---|---|---|---|
| Le code s'exécute sans erreur | 0/20 | 15/20 | +15 |
| Réponse en code brut, sans texte | 0/20 | 19/20 | +19 |
| Réponse pas en Python | 12/20 | 1/20 | -11 |

- **S'exécute sans erreur** : réponse brute lancée avec Python dans un bac à sable sans réseau.
- **Code brut** : réponse entière valide selon `ast.parse`.
- **Pas en Python** : aucun code Python dans la réponse, même entre balises.

## Entraînement

- **Données** : 3 000 exemples tirés de [python_code_instructions_18k_alpaca](https://huggingface.co/datasets/iamtarun/python_code_instructions_18k_alpaca) (Python valide uniquement), plus 90 exemples écrits à la main répétés 5 fois, soit 3 450 exemples
- **Prompt système** : `prompt_systeme.txt`
- **LoRA** : rang 16, alpha 32, 1 epoch, learning rate 2e-4, loss calculée sur la réponse uniquement
- **Matériel** : Google Colab, GPU T4, environ 15 minutes
- **Export** : fusion de LoRA puis conversion en GGUF Q8_0 avec llama.cpp

## Utilisation

Le GGUF (1,6 Go) est disponible dans la [release v1.0](https://github.com/nsqzb/Oteria_modele_finetune/releases/tag/v1.0). Il se place à côté du `Modelfile`.

```bash
ollama create qwen2.5-coder-python -f Modelfile
ollama run qwen2.5-coder-python "Écris une fonction qui calcule la moyenne d'une liste."
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `prepare_dataset.py` | construit `data/train.jsonl` |
| `exemples_fr.py` | exemples écrits à la main |
| `prompt_systeme.txt` | prompt système |
| `finetune_colab.ipynb` | entraînement LoRA, fusion et export GGUF |
| `Modelfile` | import du GGUF dans Ollama |
| `eval.py` | comparaison des deux modèles |
| `questions_test.txt` | questions de test |
| `resultats/` | réponses des modèles et tableau comparatif |
| `captures/` | captures avant / après |

## Limites

- Le code généré n'est pas toujours correct : 15 réponses sur 20 s'exécutent sans erreur.
- Répond encore en Go quand ce langage est demandé explicitement.
- Pour PowerShell, appelle `powershell` depuis Python au lieu d'écrire l'équivalent en Python.
