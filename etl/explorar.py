import pandas as pd

caminho = "dados_brutos/CAGEDMOV202610/CAGEDMOV202610.txt"

df = pd.read_csv(caminho, sep=";", nrows=10000, encoding="utf-8")

print("Colunas do ficheiro:")
for col in df.columns:
    print("-", col)

print("\nPrimeiras 5 linhas:")
print(df.head())