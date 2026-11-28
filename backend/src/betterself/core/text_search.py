import re
import unicodedata

from sqlalchemy import ColumnElement, Text, case, func, literal, type_coerce
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.sql.elements import Grouping

"""
Module pour la recherche textuelle et la manipulation de codes-barres.
Fournit des fonctions pour normaliser le texte, tokeniser les mots,
calculer le rang d'un nom selon les mots cherchés, et générer des candidats
de codes-barres à partir d'une requête.
"""


# Longueur d'un code EAN-13, format utilisé par Open Food Facts.
EAN13_LENGTH = 13

# Lettres accentuées et leur équivalent, pour comparer du texte dans PostgreSQL.
ACCENTED_LETTERS = "àâäáãåçèéêëìíîïñòóôöõùúûüýÿ"
PLAIN_LETTERS = "aaaaaaceeeeiiiinooooouuuuyy"


# Retire les accents et les majuscules.
def fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


# Équivalent de `fold` pour une colonne SQL.
def folded_column(column) -> ColumnElement[str]:
    return func.translate(func.lower(func.coalesce(column, "")), ACCENTED_LETTERS, PLAIN_LETTERS)


# Découpe un texte en mots, sans ponctuation.
def tokenize(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", fold(text))


# Mots d'une colonne, sans accents ni majuscules : équivalent SQL de `tokenize`.
def words_column(column) -> ColumnElement[list[str]]:
    words = func.regexp_split_to_array(folded_column(column), r"[^[:alnum:]]+")
    # Les parenthèses permettent d'en extraire une tranche : (…)[1:2].
    return type_coerce(Grouping(func.array_remove(words, "")), ARRAY(Text))


# Requête plein texte : chaque mot cherché doit commencer un mot du texte.
# Les mots viennent de `tokenize` et ne contiennent que des lettres et des chiffres :
# la syntaxe tsquery (&, |, !, :, *, parenthèses) saisie par l'utilisateur n'est jamais interprétée.
def prefix_query(words: list[str]) -> ColumnElement:
    return func.to_tsquery("simple", " & ".join(f"{word}:*" for word in words))


# Rang d'un nom selon les mots cherchés : plus il est petit, plus il est pertinent.
# `name_words` est la liste des mots du nom (colonne ou words_column).
def name_rank(name_words: ColumnElement[list[str]], words: list[str]) -> ColumnElement[int]:
    searched = literal(words, ARRAY(Text))
    return case(
        (name_words == searched, 0),                      # nom exact
        (name_words[1 : len(words)] == searched, 1),     # commence par les mots cherchés
        (name_words.contains(searched), 2),               # contient tous les mots cherchés
        else_=3,                                          # partie d'un mot, ou marque
    )


# Codes-barres possibles pour un terme, ou une liste vide si ce n'en est pas un.
# Les codes UPC (12 chiffres) sont complétés par des zéros chez Open Food Facts.
# À l'inverse, un UPC-A lu sous sa forme EAN-13 (0 en tête) retrouve un aliment
# enregistré avec ses 12 chiffres.
def barcode_candidates(query: str) -> list[str]:
    code = query.strip()
    if not (code.isascii() and code.isdigit() and 8 <= len(code) <= 14):
        return []
    candidates = [code, code.zfill(EAN13_LENGTH)]
    if len(code) == EAN13_LENGTH and code.startswith("0"):
        candidates.append(code[1:])
    return list(dict.fromkeys(candidates))
