"""Ancien envoi d'email à chaque échec de job : remplacé par la section Santé du digest du lundi.

Gardé en no-op car les workflows l'appellent encore en `if: failure()`.
"""
print("échec signalé dans le digest du lundi (pas d'email séparé)")
