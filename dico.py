import pandas as pd

# Load the TSV (tab-separated values)
lexique = pd.read_csv("Lexique383.tsv", sep="\t")


def is_in_lexique(word):
    """Check if a word is in the Lexique383 dataset."""
    if word.lower() in lexique["ortho"].str.lower().values:
        print(f"    '{word}' is in lexique")
        return True
    else:
        print(f"    '{word}' is NOT in lexique")
        return False
