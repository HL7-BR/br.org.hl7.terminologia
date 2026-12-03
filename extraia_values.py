import json


def extrair_e_ordenar_valueset(caminho_arquivo: str) -> list[str]:
    with open(caminho_arquivo, "r", encoding="utf-8") as f:
        dados = json.load(f)

    itens = []

    # Percorre os blocos em compose -> include -> concept
    includes = dados.get("compose", {}).get("include", [])
    if (len(includes) == 0):
        print('dentro', type(dados))
        includes = [dados]
    for include in includes:
        for concept in include.get("concept", []):
            code = concept.get("code", "")
            designations = concept.get("designation", [])

            # Busca a designação em português ('pt') ou pega a primeira disponível
            value = ""
            for des in designations:
                if des.get("language") == "pt":
                    value = des.get("value", "")
                    break

            if not value and designations:
                value = designations[0].get("value", "")

            # Fallback caso o JSON tenha 'display' direto no concept em vez de 'designation'
            if not value:
                value = concept.get("display", "")

            itens.append((code, value))

    # Ordena pelo código (como string mantém zeros à esquerda, ex: '010101' antes de '090601')
    itens.sort(key=lambda x: x[0])

    # Formata a saída
    return [f'* #{code} "{value}"' for code, value in itens]


if __name__ == "__main__":
    arquivo_json = "entrada.json"  # Altere para o caminho do seu arquivo

    resultado = extrair_e_ordenar_valueset(arquivo_json)

    # Exibe no terminal
    for linha in resultado:
        print(linha)

    # Opcional: salva o resultado em um arquivo .txt
    with open("saida_ordenada.txt", "w", encoding="utf-8") as out:
        out.write("\n".join(resultado))
