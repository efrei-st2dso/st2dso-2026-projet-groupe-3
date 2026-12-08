"""Tâche planifiée : supprime les documents 30 jours après la décision. Lancée par un job Container Apps."""
from . import service

if __name__ == "__main__":
    print(f"dossiers purgés : {service.purger()}")
