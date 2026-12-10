"""Extraction : PDF -> Dossier structuré.

Deux extracteurs :
- heuristique : sans IA, gratuit, local. Calibré sur un format de documents
  « propre » (tableaux, libellés explicites). Sert aux tests et au mode hors ligne.
- ia : Claude lit les documents et remplit le modèle. Nécessaire pour les vrais
  dossiers (mises en page variées, scans, clauses rédigées librement).
"""
