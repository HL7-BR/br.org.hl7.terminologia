import re

lista_entrada = """
* #82 "Glóbulo"
* #43 "mg (Miligrama)"
* #42 "mEq (Miliequivalente)"
* #41 "m (Metro)"
* #9 "Bisnaga"
* #40 "Lata"
* #80 "Tubo"
* #4 "Aplicação"
* #8 "Barra"
* #39 "L (Litro)"
* #79 "Tubete"
* #38 "kg (Quilograma)"
* #78 "Tablete"
* #37 "Implante"
* #77 "Seringa preenchida"
* #36 "Hora"
* #76 "Sachê"
* #35 "Gota"
* #75 "Pote"
* #34 "Goma"
* #74 "Drágea"
* #33 "g (Grama)"
* #71 "Cartela"
* #70 "Cartão"
* #32 "Frasco-ampola"
* #7 "Bandagem"
* #31 "Frasco"
* #69 "Capsula inalante"
* #30 "Flaconete"
* #66 "Bastão"
* #3 "Anel"
* #64 "Óvulo"
* #29 "Filme"
* #63 "UTR (Unidade Redutora da Turbidez)"
* #28 "Estojo"
* #62 "Unidade"
* #27 "Envelope"
* #61 "UIC (Unidade Inibidora de Calicreína)"
* #26 "Enema"
* #60 "UI (Unidade Internacional)"
* #25 "Endosporos"
* #6 "Atomização"
* #24 "Emplastro"
* #59 "Supositório"
* #23 "Dose"
* #58 "Strip"
* #22 "Dispositivo de injeção pré-carregado"
* #57 "Seringa"
* #21 "Dispositivo"
* #56 "Saco"
* #20 "Desconhecido"
* #55 "Pílula"
* #2 "Ampola"
* #54 "Pastilha gomosa"
* #19 "Comprimido"
* #53 "Pastilha dura"
* #18 "cm² (Centímetro Quadrado)"
* #52 "Pastilha"
* #17 "cm (Centímetro)"
* #51 "nL (Nanolitro)"
* #50 "ng (Nanograma)"
* #16 "Catéter"
* #5 "Aplicador"
* #15 "Cartucho"
* #49 "mm (Milímetro)"
* #14 "Carpule"
* #48 "mL (Mililitro)"
* #13 "Cápsula"
* #47 "MUI (Milhões de unidades internacionais)"
* #12 "Caixa"
* #46 "Milhões"
* #11 "Bolsa"
* #10 "Blíster"
* #45 "Microlitro"
* #44 "Micrograma"
* #1 "Adesivo"
"""


def ordenar_lista(texto: str) -> list[str]:
    # Quebra o texto em linhas ignorando linhas vazias
    linhas = [linha.strip() for linha in texto.strip().splitlines() if linha.strip()]

    def extrair_numero(linha: str) -> int:
        match = re.search(r"#(\d+)", linha)
        return int(match.group(1)) if match else 0

    # Ordena numericamente pelo valor capturado após o '#'
    return sorted(linhas, key=extrair_numero)


if __name__ == "__main__":
    lista_ordenada = ordenar_lista(lista_entrada)

    for item in lista_ordenada:
        print(item)
