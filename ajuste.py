import re
from pathlib import Path


def extrair_chave_ordenacao(code: str):
    """
    Ordena numericamente se o código for composto apenas por dígitos
    (ex: '0', '1', '2', '10', '99'), ou alfabeticamente se tiver letras.
    """
    return (0, int(code), code) if code.isdigit() else (1, 0, code)


def parse_codesystem_fsh(texto: str):
    """
    Extrai metadados (Name, Id, Url) e agrupa cada conceito (#code) junto
    com suas sub-regras subsequentes (ex: * #1 ^property[0]...).
    """
    linhas = texto.splitlines()
    cs_name_match = re.search(r"^CodeSystem:\s*(\S+)", texto, re.MULTILINE)
    cs_id_match = re.search(r"^Id:\s*(\S+)", texto, re.MULTILINE)
    cs_url_match = re.search(r'^\s*[\*\-]\s*\^url\s*=\s*"([^"]+)"', texto, re.MULTILINE)

    cs_name = cs_name_match.group(1) if cs_name_match else ""
    cs_id = cs_id_match.group(1) if cs_id_match else cs_name
    cs_url = cs_url_match.group(1) if cs_url_match else ""

    cabecalho = []
    conceitos = []  # Lista de tuplas: (code, [linhas_do_conceito])
    rodape = []

    conceito_atual = None
    iniciou_conceitos = False

    # Captura definições de conceito: * #123 "Display" (aceita * ou -)
    regex_conceito = re.compile(r"^\s*[\*\-]\s+#([^\s\"']+)\s+(.*)")

    for linha in linhas:
        match = regex_conceito.match(linha)
        if match:
            iniciou_conceitos = True
            if conceito_atual:
                conceitos.append(conceito_atual)
            code = match.group(1)
            conceito_atual = (code, [linha])
        elif conceito_atual is not None:
            code_atual = conceito_atual[0]
            # Verifica se a linha é propriedade/designação do conceito atual
            if re.match(rf"^\s*[\*\-]\s+#{re.escape(code_atual)}(?:\s|$|\^)", linha):
                conceito_atual[1].append(linha)
            elif linha.strip() == "":
                pass
            else:
                conceitos.append(conceito_atual)
                conceito_atual = None
                rodape.append(linha)
        else:
            if not iniciou_conceitos:
                cabecalho.append(linha)
            else:
                rodape.append(linha)

    if conceito_atual:
        conceitos.append(conceito_atual)

    return {
        "name": cs_name,
        "id": cs_id,
        "url": cs_url,
        "cabecalho": cabecalho,
        "conceitos": conceitos,
        "rodape": rodape,
    }


def parse_valueset_fsh(texto: str, cs_identificadores: set[str]):
    """
    Extrai os códigos referenciados no ValueSet (ex: * $BRLocalAplicacao#0 "...")
    e detecta qual alias/referência foi usado para reutilizá-lo no include final.
    """
    linhas = texto.splitlines()
    vs_codes = set()
    alias_encontrado = None

    # Ex: * $BRLocalAplicacao#0 "Sem registro..."
    regex_include_code = re.compile(r"^\s*[\*\-]\s+([^\s#]+)#([^\s\"']+)")
    # Ex: * include codes from system $BRLocalAplicacao
    regex_include_all = re.compile(r"^\s*[\*\-]\s+include\s+codes\s+from\s+system\s+(\S+)")

    linhas_filtradas = []
    incluiu_sistema_alvo = False

    for linha in linhas:
        m_code = regex_include_code.match(linha)
        m_all = regex_include_all.match(linha)

        if m_code:
            sistema, code = m_code.group(1), m_code.group(2)
            # Remove '$' inicial apenas para comparar com Name/Id, mas guarda o original com '$'
            sistema_limpo = sistema.lstrip("$")
            if sistema in cs_identificadores or sistema_limpo in cs_identificadores:
                vs_codes.add(code)
                if not alias_encontrado:
                    alias_encontrado = sistema  # Guarda ex: "$BRLocalAplicacao"
                continue

        if m_all:
            sistema = m_all.group(1)
            sistema_limpo = sistema.lstrip("$")
            if sistema in cs_identificadores or sistema_limpo in cs_identificadores:
                incluiu_sistema_alvo = True
                if not alias_encontrado:
                    alias_encontrado = sistema
                continue

        linhas_filtradas.append(linha)

    return vs_codes, incluiu_sistema_alvo, alias_encontrado, linhas_filtradas


def processar_fsh(
    caminho_valueset: str,
    caminho_codesystem: str,
    saida_valueset: str | None = None,
    saida_codesystem: str | None = None,
):
    vs_path = Path(caminho_valueset)
    cs_path = Path(caminho_codesystem)

    vs_texto = vs_path.read_text(encoding="utf-8")
    cs_texto = cs_path.read_text(encoding="utf-8")

    # 1. Parsear CodeSystem
    cs_data = parse_codesystem_fsh(cs_texto)
    cs_codes = {code for code, _ in cs_data["conceitos"]}

    # Identificadores possíveis (Name, Id, URL e versão com prefixo $)
    base_ids = {x for x in [cs_data["name"], cs_data["id"], cs_data["url"]] if x}
    identificadores_cs = base_ids | {f"${x}" for x in [cs_data["name"], cs_data["id"]] if x}

    # 2. Parsear ValueSet
    vs_codes, ja_incluia_todos, alias_usado, vs_linhas_base = parse_valueset_fsh(
        vs_texto, identificadores_cs
    )

    # 3. Relatório de Validação
    faltando_no_vs = sorted(cs_codes - vs_codes, key=extrair_chave_ordenacao)
    sobrando_no_vs = sorted(vs_codes - cs_codes, key=extrair_chave_ordenacao)

    print(f"=== Validação FSH: {cs_data['name'] or cs_path.name} ===")
    print(f"Total no CodeSystem: {len(cs_codes)} | Total explícito no ValueSet: {len(vs_codes)}")

    if ja_incluia_todos and not vs_codes:
        print("INFO: O ValueSet já utilizava 'include codes from system'.")
    elif not faltando_no_vs and not sobrando_no_vs:
        print("OK: Todos os códigos do CodeSystem estão presentes no ValueSet.")
    else:
        if faltando_no_vs:
            print(f"[AVISO] Presentes no CodeSystem, mas AUSENTES no ValueSet ({len(faltando_no_vs)}):")
            print("  ", faltando_no_vs)
        if sobrando_no_vs:
            print(f"[AVISO] Presentes no ValueSet, mas INEXISTENTES no CodeSystem ({len(sobrando_no_vs)}):")
            print("  ", sobrando_no_vs)

        print("\nSugestão: Atualizar o ValueSet para incluir todos os códigos do CodeSystem e remover os códigos inválidos.")
        exit(1)

    # 4. Ordenar conceitos do CodeSystem
    conceitos_ordenados = sorted(cs_data["conceitos"], key=lambda item: extrair_chave_ordenacao(item[0]))

    while cs_data["cabecalho"] and cs_data["cabecalho"][-1].strip() == "":
        cs_data["cabecalho"].pop()

    novas_linhas_cs = list(cs_data["cabecalho"])

    for _, bloco_linhas in conceitos_ordenados:
        novas_linhas_cs.extend(bloco_linhas)

    if cs_data["rodape"]:
        novas_linhas_cs.append("")
        novas_linhas_cs.extend(cs_data["rodape"])

    # 5. Reconstruir ValueSet usando o mesmo Alias detectado (ex: $BRLocalAplicacao)
    alvo_sistema = alias_usado or (f"${cs_data['name']}" if cs_data["name"] else cs_data["url"])

    while vs_linhas_base and vs_linhas_base[-1].strip() == "":
        vs_linhas_base.pop()

    vs_linhas_base.append(f"* include codes from system {alvo_sistema.replace('$', '')}")

    # 6. Salvar resultados
    out_vs = Path(saida_valueset) if saida_valueset else vs_path
    out_cs = Path(saida_codesystem) if saida_codesystem else cs_path

    out_cs.write_text("\n".join(novas_linhas_cs) + "\n", encoding="utf-8")
    out_vs.write_text("\n".join(vs_linhas_base) + "\n", encoding="utf-8")

    print(f"\nArquivos atualizados:\n - CodeSystem: {out_cs}\n - ValueSet:   {out_vs}")

if __name__ == "__main__":
    base = '/home/raphael/Codigo/git/br.org.hl7.terminologia/input/fsh/'
    nome = 'TipoConvenio'
    processar_fsh(
        caminho_valueset=base + "/valuesets/" + nome + ".fsh",
        caminho_codesystem=base + "/codesystems/" + nome + ".fsh",
        # saida_valueset= nome + "-novo.fsh",
        # saida_codesystem=nome + "-ordenado.fsh",
        saida_valueset= base + "/valuesets/" + nome + ".fsh",
        saida_codesystem= base + "/codesystems/" + nome + ".fsh",
    )
