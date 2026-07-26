# PharmaStock Simple (Tkinter)

Application Python de gestion de stock pour pharmacie, simple a comprendre pour debutant.

## Ce que fait l'application

- Tableau de bord clair (produits, stock total, valeur, alertes).
- Gestion des produits (ajouter, modifier, supprimer).
- Mouvements de stock (entree, sortie, ajustement).
- Alertes de stock bas et peremption proche.
- Base de donnees locale SQLite (pas de serveur complexe).

## Prerequis

- Python 3.10+ installe sur la machine.
- Tkinter (inclus par defaut dans la plupart des installations Python).

## Lancement rapide

1. Ouvrir un terminal dans le dossier du projet.
2. Lancer simplement:

```powershell
python app.py
```

Si `python` n'est pas reconnu sur Windows, essayez:

```powershell
py app.py
```

## Structure du projet

- `app.py`: interface desktop Tkinter.
- `database.py`: logique SQLite (produits, mouvements, statistiques).
- `data/pharmacie_stock.db`: base locale creee automatiquement au premier lancement.

## Notes

- Trois produits exemples sont ajoutes automatiquement au premier lancement.
- Vous pouvez supprimer ces produits et ajouter les votres.
